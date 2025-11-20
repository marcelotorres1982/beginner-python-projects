# BuscaJobs – Bot de candidaturas no LinkedIn

Ferramenta em Python que automatiza a busca de vagas no LinkedIn (modo Easy Apply) e envia candidaturas simples de forma segura, priorizando formulários de um único passo.  
> ⚠️ O uso de automação no LinkedIn pode violar os termos de uso da plataforma. Execute por sua conta e risco e prefira utilizar uma conta de testes.

## Requisitos

- Python 3.10+ instalado.
- Google Chrome (ou Chromium) instalado – o `webdriver-manager` baixa o driver automaticamente.
- Dependências listadas em `requirements.txt`.

## Instalação

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

## Configuração

1. Duplique `config.example.yml` para `config.yml`.
2. Preencha credenciais ou use variáveis de ambiente (`LINKEDIN_EMAIL`, `LINKEDIN_PASSWORD`, `LINKEDIN_PHONE`).
3. Ajuste filtros no bloco `searches` (palavras-chave, local, níveis etc.).

Exemplo resumido:

```yaml
email: ${LINKEDIN_EMAIL}
password: ${LINKEDIN_PASSWORD}
phone_number: "+55 11 99999-9999"
max_applications: 20
easy_apply_only: true
blacklist_companies:
  - Minha Empresa Atual
searches:
  - keywords: ["python developer"]
    location: "São Paulo, Brazil"
    experience_levels: ["entry_level", "associate"]
    job_types: ["full_time"]
    workplace_types: ["remote", "hybrid"]
```

Valores aceitos:

- `experience_levels`: `internship`, `entry_level`, `associate`, `mid_senior`, `director`, `executive`.
- `job_types`: `full_time`, `part_time`, `contract`, `temporary`, `internship`, `volunteer`, `other`.
- `workplace_types`: `on_site`, `remote`, `hybrid`.

Você pode definir múltiplos blocos dentro de `searches`, cada um com filtros próprios.  
O intervalo `wait_between_actions` determina o tempo (segundos) mínimo/máximo entre interações.

## Execução

```bash
python -m linkedin_bot.cli --config config.yml
```

Flags úteis:

- `--keyword "data scientist" --location "Lisboa"`: executa busca ad-hoc (dispensa config).
- `--headless` / `--no-headless`: força modo sem / com interface.
- `--max-apps 10`: limita a quantidade de candidaturas nesta execução.
- `--blacklist "Empresa X"`: ignora empresas específicas (pode repetir).
- `--verbose`: logs detalhados no console.

Quando utilizado sem arquivo de configuração, é obrigatório informar `--keyword` (pode repetir para combinar termos) e `--location`.

## Comportamento

- Faz login e mantém sessão autenticada até o final da execução.
- Constrói URLs de busca com filtros e varre os cards de vagas por página.
- Só tenta candidatar quando o botão de `Easy Apply` está disponível (a menos que `--allow-non-easy` seja usado, mas ainda assim o fluxo só conhece formulários nativos).
- Preenche telefone automaticamente se estiver vazio.
- Aborta candidaturas com etapas extras (inputs obrigatórios não preenchidos, uploads, etc.) para evitar envio incorreto.
- Registra estatísticas básicas (aplicadas, puladas, erros) no log.

## Limitações

- O HTML do LinkedIn muda com frequência; seletores podem precisar de ajustes.
- Não suporta formulários com múltiplas etapas ou perguntas abertas.
- Não há persistência de vagas aplicadas entre execuções (evite rodar continuamente).
- Contas com autenticação em dois fatores exigem confirmação manual após o login.

## Estrutura

- `linkedin_bot/` – pacote principal (`config`, `bot`, `cli`).
- `docs/architecture.md` – visão geral da arquitetura do bot.
- `config.example.yml` – modelo de configuração.

## Próximos passos sugeridos

1. Criar mecanismo de persistência (SQLite/CSV) para lembrar vagas aplicadas.
2. Melhorar o preenchimento automático de formulários com múltiplas etapas controladas.
3. Adicionar suporte a proxies/rotação de user-agent para reduzir bloqueios.
