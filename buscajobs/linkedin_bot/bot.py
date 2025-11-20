from __future__ import annotations

import logging
import random
import time
from dataclasses import dataclass
from typing import Dict, Iterable, Optional, Sequence, Tuple
from urllib.parse import quote_plus

from selenium import webdriver
from selenium.common.exceptions import (
    ElementClickInterceptedException,
    NoSuchElementException,
    TimeoutException,
    WebDriverException,
)
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager

from .config import BotConfig, SearchCriteria

logger = logging.getLogger(__name__)

JOB_CARD_SELECTOR = "li.jobs-search-results__list-item"

EXPERIENCE_LEVEL_CODES = {
    "internship": "1",
    "entry_level": "2",
    "associate": "3",
    "mid_senior": "4",
    "director": "5",
    "executive": "6",
    "estágio": "1",
    "júnior": "2",
    "pleno": "3",
    "sênior": "4",
}

JOB_TYPE_CODES = {
    "full_time": "F",
    "part_time": "P",
    "contract": "C",
    "temporary": "T",
    "internship": "I",
    "volunteer": "V",
    "other": "O",
}

WORKPLACE_TYPE_CODES = {
    "on_site": "1",
    "remote": "2",
    "hybrid": "3",
    "presencial": "1",
    "remoto": "2",
    "híbrido": "3",
}


def _map_filter(values: Sequence[str], mapping: Dict[str, str]) -> Sequence[str]:
    mapped = []
    for value in values:
        key = value.lower().strip()
        mapped_value = mapping.get(key)
        if mapped_value:
            mapped.append(mapped_value)
    return mapped


@dataclass
class RunStats:
    applied: int = 0
    skipped: int = 0
    errors: int = 0


class LinkedInJobBot:
    def __init__(self, config: BotConfig):
        self.config = config
        self.driver: Optional[webdriver.Chrome] = None
        self.wait: Optional[WebDriverWait] = None
        self.stats = RunStats()
        self._processed_job_ids: set[str] = set()

    def run(self) -> RunStats:
        logger.info("Inicializando BuscaJobs...")
        self._start_driver()
        try:
            self.login()
            for criteria in self.config.searches:
                if self.stats.applied >= self.config.max_applications:
                    break
                self._process_search(criteria)
        finally:
            if self.driver:
                self.driver.quit()
        logger.info(
            "Execução finalizada. Aplicadas=%s, puladas=%s, erros=%s",
            self.stats.applied,
            self.stats.skipped,
            self.stats.errors,
        )
        return self.stats

    # region Driver bootstrap -------------------------------------------------
    def _start_driver(self) -> None:
        options = ChromeOptions()
        options.add_argument("--lang=pt-BR")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--disable-infobars")
        options.add_argument("--start-maximized")
        if self.config.headless:
            options.add_argument("--headless=new")
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=options)
        self.wait = WebDriverWait(self.driver, 15)

    def _human_pause(self) -> None:
        low, high = self.config.wait_between_actions
        time.sleep(random.uniform(low, high))

    # endregion ---------------------------------------------------------------

    def _wait_for_job_cards(self):
        if not self.wait or not self.driver:
            return []
        try:
            return self.wait.until(
                EC.presence_of_all_elements_located((By.CSS_SELECTOR, JOB_CARD_SELECTOR))
            )
        except TimeoutException:
            logger.warning("Timeout ao aguardar listagem de vagas. Tentando detectar mensagens de 'sem resultados'.")
            # Verifica se há aviso explícito de zero resultados
            try:
                self.wait.until(
                    EC.presence_of_element_located(
                        (
                            By.CSS_SELECTOR,
                            ".jobs-search-two-pane__no-results,.jobs-search-no-results",
                        )
                    )
                )
                return []
            except TimeoutException:
                # Faz uma rolagem leve para forçar carregamento e tenta novamente
                try:
                    self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                    time.sleep(2)
                except WebDriverException:
                    pass
                return self.driver.find_elements(By.CSS_SELECTOR, JOB_CARD_SELECTOR)

    def login(self) -> None:
        if not self.driver or not self.wait:
            raise RuntimeError("Driver não inicializado.")
        logger.info("Autenticando no LinkedIn...")
        self.driver.get("https://www.linkedin.com/login")
        self.wait.until(EC.presence_of_element_located((By.ID, "username"))).send_keys(self.config.email)
        password_field = self.driver.find_element(By.ID, "password")
        password_field.clear()
        password_field.send_keys(self.config.password)
        password_field.submit()
        self.wait.until(EC.presence_of_element_located((By.ID, "global-nav-search")))
        logger.info("Login efetuado com sucesso.")

    def _process_search(self, criteria: SearchCriteria) -> None:
        if not self.driver or not self.wait:
            raise RuntimeError("Driver não inicializado.")
        logger.info("Iniciando busca: '%s' em '%s'", criteria.query, criteria.location)
        total_results = min(criteria.max_results, max(self.config.max_applications * 5, 50))
        page_size = 25
        for offset in range(0, total_results, page_size):
            if self.stats.applied >= self.config.max_applications:
                break
            search_url = self._build_search_url(criteria, start=offset)
            self.driver.get(search_url)
            self._human_pause()
            job_cards = self._wait_for_job_cards()
            if not job_cards:
                logger.info("Nenhum job card localizado para o offset %s.", offset)
                break
            for card in job_cards:
                if self.stats.applied >= self.config.max_applications:
                    break
                job_id = card.get_attribute("data-occludable-job-id") or card.get_attribute("data-entity-urn")
                if not job_id or job_id in self._processed_job_ids:
                    continue
                self._processed_job_ids.add(job_id)
                snapshot = self._extract_card_snapshot(card)
                if self._should_skip_company(snapshot.get("company")):
                    logger.info("Empresa na blacklist (%s). Pulando.", snapshot.get("company"))
                    self.stats.skipped += 1
                    continue
                if not self._open_job_card(card):
                    continue
                if not self._click_easy_apply():
                    self.stats.skipped += 1
                    continue
                try:
                    if self._submit_easy_apply_form():
                        logger.info("Candidatura enviada: %s - %s", snapshot.get("company"), snapshot.get("title"))
                        self.stats.applied += 1
                    else:
                        logger.info("Formulário complexo detectado. Candidatura cancelada.")
                        self.stats.skipped += 1
                except Exception as exc:  # pragma: no cover - Selenium runtime
                    logger.exception("Erro durante a candidatura: %s", exc)
                    self.stats.errors += 1
                    self._dismiss_application()
                finally:
                    self._human_pause()

    def _build_search_url(self, criteria: SearchCriteria, start: int = 0) -> str:
        params = {
            "keywords": quote_plus(criteria.query),
            "location": quote_plus(criteria.location),
            "start": str(start),
            "refresh": "true",
        }
        easy_apply = criteria.easy_apply_only
        if easy_apply is None:
            easy_apply = self.config.easy_apply_only
        if easy_apply:
            params["f_AL"] = "true"
        if criteria.distance_km:
            params["distance"] = str(criteria.distance_km)
        if criteria.posted_within_days:
            params["f_TPR"] = f"r{criteria.posted_within_days}"

        experience_codes = _map_filter(criteria.experience_levels, EXPERIENCE_LEVEL_CODES)
        if experience_codes:
            params["f_E"] = "%2C".join(experience_codes)

        job_type_codes = _map_filter(criteria.job_types, JOB_TYPE_CODES)
        if job_type_codes:
            params["f_JT"] = "%2C".join(job_type_codes)

        workplace_codes = _map_filter(criteria.workplace_types, WORKPLACE_TYPE_CODES)
        if workplace_codes:
            params["f_WT"] = "%2C".join(workplace_codes)

        query_string = "&".join(f"{key}={value}" for key, value in params.items())
        return f"https://www.linkedin.com/jobs/search/?{query_string}"

    def _extract_card_snapshot(self, card) -> Dict[str, Optional[str]]:
        def safe_text(selector: str) -> Optional[str]:
            try:
                return card.find_element(By.CSS_SELECTOR, selector).text.strip()
            except NoSuchElementException:
                return None

        return {
            "title": safe_text(".job-card-list__title") or safe_text("h3"),
            "company": safe_text(".job-card-container__company-name") or safe_text("span.job-card-container__company-name"),
            "location": safe_text(".job-card-container__metadata-item") or safe_text(".artdeco-entity-lockup__subtitle"),
        }

    def _should_skip_company(self, company_name: Optional[str]) -> bool:
        if not company_name:
            return False
        return any(company_name.lower().startswith(b.lower()) for b in self.config.blacklist_companies)

    def _open_job_card(self, card) -> bool:
        try:
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", card)
            card.click()
            self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div.jobs-search__job-details--container")))
            self._human_pause()
            return True
        except (TimeoutException, ElementClickInterceptedException, WebDriverException):
            logger.warning("Não foi possível abrir o card da vaga.")
            self.stats.errors += 1
            return False

    def _click_easy_apply(self) -> bool:
        buttons = self.driver.find_elements(By.CSS_SELECTOR, "button.jobs-apply-button")
        if not buttons:
            logger.info("Botão de candidatura não encontrado; vaga externa?")
            return False
        button = buttons[0]
        label = (button.get_attribute("aria-label") or button.text or "").lower()
        if self.config.easy_apply_only and not any(
            token in label for token in ("easy", "simplificada", "simplified")
        ):
            logger.info("Vaga não possui Easy Apply. Pulando.")
            return False
        try:
            button.click()
            self._human_pause()
            return True
        except (ElementClickInterceptedException, WebDriverException):
            logger.warning("Não foi possível clicar no botão de candidatura.")
            self.stats.errors += 1
            return False

    def _submit_easy_apply_form(self) -> bool:
        try:
            modal = self.wait.until(
                EC.visibility_of_element_located((By.CSS_SELECTOR, "div.jobs-easy-apply-modal"))
            )
        except TimeoutException:
            logger.info("Modal Easy Apply não apareceu.")
            return False

        self._fill_phone_if_needed(modal)
        if self._has_required_fields(modal):
            logger.info("Formulário com perguntas adicionais obrigatório. Cancelando.")
            self._dismiss_application()
            return False

        submit_button = self._find_modal_button(
            modal,
            ["Submit application", "Enviar candidatura", "Enviar", "Submit"],
        )
        if not submit_button:
            logger.info("Candidatura não é de um passo (sem botão Enviar visível).")
            self._dismiss_application()
            return False

        submit_button.click()
        self._human_pause()
        self._await_success_toast()
        self._close_success_modal()
        return True

    def _fill_phone_if_needed(self, modal) -> None:
        if not self.config.phone_number:
            return
        inputs = modal.find_elements(By.CSS_SELECTOR, "input[type='tel']")
        for phone_input in inputs:
            if not phone_input.get_attribute("value"):
                phone_input.send_keys(self.config.phone_number)

    def _has_required_fields(self, modal) -> bool:
        selectors = [
            "input[aria-required='true']",
            "textarea[aria-required='true']",
            "select[aria-required='true']",
            "input[required]",
            "textarea[required]",
            "select[required]",
            "input[type='file']",
        ]
        required_elements = []
        for selector in selectors:
            required_elements.extend(modal.find_elements(By.CSS_SELECTOR, selector))

        for element in required_elements:
            tag = element.tag_name.lower()
            input_type = element.get_attribute("type") or ""
            if tag == "input" and input_type in {"text", "tel", "number", "email"}:
                if not element.get_attribute("value"):
                    return True
            elif tag == "textarea" and not element.get_attribute("value"):
                return True
            elif tag == "select":
                selected = element.get_attribute("value")
                if not selected:
                    return True
            elif input_type == "file" and not element.get_attribute("value"):
                return True
        return False

    def _find_modal_button(self, modal, keywords: Iterable[str]):
        keywords = [kw.lower() for kw in keywords]
        candidates = modal.find_elements(By.CSS_SELECTOR, "button")
        for button in candidates:
            label = (button.get_attribute("aria-label") or button.text or "").lower()
            if any(keyword in label for keyword in keywords):
                return button
        return None

    def _await_success_toast(self) -> None:
        try:
            self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "div.artdeco-toast-item")))
        except TimeoutException:
            logger.debug("Toast de sucesso não apareceu; prosseguindo mesmo assim.")

    def _close_success_modal(self) -> None:
        close_buttons = self.driver.find_elements(By.CSS_SELECTOR, "button[aria-label*='Close']")
        for button in close_buttons:
            try:
                button.click()
                break
            except WebDriverException:
                continue

    def _dismiss_application(self) -> None:
        try:
            dismiss_button = self.driver.find_element(
                By.CSS_SELECTOR,
                "button[aria-label*='Fechar'],button[aria-label*='Dismiss'],button[aria-label*='Close']",
            )
            dismiss_button.click()
            self._human_pause()
            discard_button = self.wait.until(
                EC.element_to_be_clickable(
                    (
                        By.CSS_SELECTOR,
                        "button[aria-label*='Descartar'],button[aria-label*='Discard'],button[data-control-name='discard_application_confirm_btn']",
                    )
                )
            )
            discard_button.click()
            self._human_pause()
        except (NoSuchElementException, TimeoutException):
            logger.debug("Nenhum modal para descartar.")


__all__ = ["LinkedInJobBot"]
