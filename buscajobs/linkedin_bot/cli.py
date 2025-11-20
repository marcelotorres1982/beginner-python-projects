from __future__ import annotations

import argparse
import logging
import sys
from typing import Any, Dict

from .bot import LinkedInJobBot
from .config import load_config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Bot para buscar e aplicar em vagas Easy Apply do LinkedIn."
    )
    parser.add_argument("-c", "--config", help="Arquivo YAML/JSON com as configurações.")
    parser.add_argument("--email", help="Email do LinkedIn (ou use LINKEDIN_EMAIL).")
    parser.add_argument("--password", help="Senha do LinkedIn (ou use LINKEDIN_PASSWORD).")
    parser.add_argument(
        "--keyword",
        dest="keywords",
        action="append",
        help="Palavra-chave da vaga. Pode repetir a flag para combinar termos.",
    )
    parser.add_argument("--location", help="Local onde a vaga deve estar.")
    parser.add_argument("--phone", help="Telefone padrão para preencher no formulário.")
    parser.add_argument("--max-apps", type=int, help="Limite de candidaturas por execução.")
    parser.add_argument(
        "--blacklist",
        dest="blacklist_companies",
        action="append",
        help="Empresa a ser ignorada. Pode ser usada múltiplas vezes.",
    )

    parser.add_argument(
        "--headless",
        dest="headless",
        action="store_true",
        help="Executa o navegador em modo headless.",
    )
    parser.add_argument(
        "--no-headless",
        dest="headless",
        action="store_false",
        help="Sobrescreve para executar com UI visível.",
    )
    parser.set_defaults(headless=None)

    parser.add_argument(
        "--easy-apply-only",
        dest="easy_apply_only",
        action="store_true",
        help="Garante que apenas vagas com Easy Apply sejam consideradas.",
    )
    parser.add_argument(
        "--allow-non-easy",
        dest="easy_apply_only",
        action="store_false",
        help="Permite vagas que redirecionam para sites externos.",
    )
    parser.set_defaults(easy_apply_only=None)

    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Exibe logs em nível DEBUG.",
    )
    return parser


def parse_args(argv: Any = None) -> argparse.Namespace:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.config and (not args.keywords or not args.location):
        parser.error("Informe --config ou ao menos --keyword + --location.")
    return args


def main(argv: Any = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    overrides: Dict[str, Any] = {
        "email": args.email,
        "password": args.password,
        "keywords": args.keywords,
        "location": args.location,
        "phone_number": args.phone,
        "max_applications": args.max_apps,
        "headless": args.headless,
        "easy_apply_only": args.easy_apply_only,
        "blacklist_companies": args.blacklist_companies,
    }

    config = load_config(args.config, overrides)
    bot = LinkedInJobBot(config)

    try:
        bot.run()
        return 0
    except KeyboardInterrupt:
        logging.getLogger(__name__).warning("Execução interrompida pelo usuário.")
        return 130


if __name__ == "__main__":
    sys.exit(main())
