# BuscaJobs – Arquitetura da Ferramenta

## Visão Geral

A ferramenta é um bot de linha de comando escrito em Python que utiliza Selenium para automatizar a navegação no LinkedIn. Ela autentica o usuário, executa buscas de vagas com filtros (palavra‑chave, local, modalidade, nível de experiência) e tenta se candidatar automaticamente a vagas com `Easy Apply` simples.  
Fluxo macro:

1. Carregamento de configurações (arquivo YAML/JSON + variáveis de ambiente).
2. Inicialização do Selenium WebDriver (Chrome/Edge, com ou sem modo headless).
3. Login no LinkedIn.
4. Loop por cada combinação de parâmetro de busca → varredura dos cards de vagas na listagem.
5. Aplicação em vagas elegíveis, abandonando formulários complexos.
6. Registro do progresso (quantidade de candidaturas, erros, vagas ignoradas).

## Componentes

| Componente | Função |
|------------|--------|
| `BotConfig` (`linkedin_bot/config.py`) | Normaliza configurações (credenciais, filtros, limites, opções do WebDriver). |
| `LinkedInJobBot` (`linkedin_bot/bot.py`) | Núcleo da automação: login, busca, varredura, aplicação e relatórios. |
| `cli.py` | Interface de linha de comando: recebe caminho de config/flags, inicializa o bot e trata sinais. |
| `docs/` | Documentação e exemplos de configuração. |

## Fluxo de Aplicação

```text
main()
 └─ load BotConfig
    └─ LinkedInJobBot(config)
       ├─ login()
       ├─ for each SearchCriteria
       │    ├─ open search URL com filtros
       │    └─ _process_result_page()
       │         ├─ obter cards visíveis
       │         ├─ ignorar empresas/IDs já vistos
       │         └─ apply_to_job()
       │              ├─ verificar botão "Easy Apply"
       │              ├─ clicar e validar se o formulário é simples
       │              └─ preencher telefone/documentos básicos e enviar
       └─ gerar relatório final (aplicadas, puladas, erros)
```

## Limitações Principais

- LinkedIn pode alterar HTML/fluxos a qualquer momento; seletor e lógica precisam de manutenção frequente.
- Contas com 2FA precisam de intervenção manual.
- Formulários complexos (perguntas abertas, upload de arquivos extras, etc.) são descartados para evitar submissões incompletas.
- Automação de candidaturas viola os termos de uso de algumas plataformas; use por conta e risco.

## Próximos Incrementos

- Persistir histórico de candidaturas para evitar duplicidades entre execuções.
- Exportar relatórios (CSV/Notion).
- Suporte a proxies e rotação de user-agent.
- Estratégia de retries e melhor telemetria de erros.
