# Documentação do myMeasurements-app

Índice dos documentos do projeto. Estado descrito: **2026-12-09**, base no commit `e698508` mais as mudanças da Fase 0 (branch `feature/phase-0-foundation`, ainda sem commit). Onde algo não foi verificado no código, o documento diz isso explicitamente.

| Documento | Conteúdo |
|---|---|
| [01-visao-geral.md](01-visao-geral.md) | Propósito, escopo, estado atual e glossário |
| [02-arquitetura.md](02-arquitetura.md) | Componentes, fluxo de dados, diagrama e implantação atual |
| [03-backend.md](03-backend.md) | Estrutura do backend FastAPI, serviços e configuração |
| [04-api.md](04-api.md) | Contratos dos endpoints HTTP |
| [05-frontend.md](05-frontend.md) | Estrutura do frontend React, rotas, estado e chamadas à API |
| [06-banco-de-dados.md](06-banco-de-dados.md) | Tabelas e relacionamentos do PostgreSQL |
| [07-ml-model.md](07-ml-model.md) | Modelo BMnet, pré-processamento, limitações e plano de treino |
| [08-seguranca-privacidade.md](08-seguranca-privacidade.md) | Segredos, autenticação, LGPD e riscos conhecidos |
| [09-ambiente-e-execucao.md](09-ambiente-e-execucao.md) | Como rodar localmente e com Docker |
| [10-divida-tecnica.md](10-divida-tecnica.md) | Problemas conhecidos, com arquivo e prioridade |
| [11-roadmap.md](11-roadmap.md) | Fases planejadas até a publicação como site |
| [12-progress.md](12-progress.md) | Decisões (ADRs leves) e registro de estado |
| [13-versionamento-documentacao.md](13-versionamento-documentacao.md) | Padrões de Git, commits, docstrings e documentação |
| [14-modelo-datasets-estado-da-arte.md](14-modelo-datasets-estado-da-arte.md) | Pesquisa sobre modelos, datasets e licenças; plano de experimentos |
| [15-protocolo-validacao-fotos-reais.md](15-protocolo-validacao-fotos-reais.md) | Protocolo de coleta com fotos reais e fita métrica, e como rodar a avaliação |

## Convenções

- Documentos em `docs/` em português; identificadores técnicos mantidos como no código.
- Mudou um contrato (endpoint, tabela, modelo)? Atualize o documento correspondente no mesmo commit.
- Regras completas em [13-versionamento-documentacao.md](13-versionamento-documentacao.md).
- Os documentos são numerados para serem citados pelo número ("doc 10", "doc 14"). Números novos entram no fim; não renumerar.
