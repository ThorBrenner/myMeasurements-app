# Dívida técnica e riscos

Levantamento em 2026-12-09, atualizado ao fim da Fase 0 (mesma data). Itens "Resolvido" estão commitados na branch `feature/phase-0-foundation` (sem push), exceto os de Docker, ainda sem commit. Prioridade: **P0** bloqueia a publicação, **P1** afeta qualidade ou confiabilidade, **P2** limpeza.

## P0: segurança e publicação

| # | Problema | Onde |
|---|---|---|
| 1 | **Resolvido (Fase 0).** `.env` rastreado pelo git | `Backend/.env` |
| 2 | **Resolvido (Fase 0).** Chave JWT literal `"super-secret-key"` | `Backend/app/core/auth.py:13` |
| 3 | **Resolvido (Fase 0).** Senha do Postgres `123456` | `docker-compose.yml` |
| 4 | **Resolvido (Fase 0).** CORS aberto com credenciais | `Backend/app/main.py:37` |
| 5 | **Resolvido (Fase 0).** `http://localhost:8000` fixo no frontend | `AuthContext.tsx`, `PhotoUploadForm.tsx`, `MeasurementDisplay.tsx`, `MeasurementHistory.tsx`, `Profile.tsx` |
| 6 | **Resolvido (Fase 0).** `console.log` do token JWT | `Frontend/src/components/AuthContext.tsx` |
| 7 | Sem consentimento, retenção e exclusão de dados (LGPD) | produto |

## P1: precisão do modelo

| # | Problema | Onde |
|---|---|---|
| 8 | Sem recorte pela silhueta; `Resize` distorce a proporção | `services/image_service.py:17` |
| 9 | Máscara com `alpha > 0`; `_enhance_mask` nunca chamada | `services/image_service.py:88`, `:103` |
| 10 | Sem `ImageOps.exif_transpose` | `services/image_service.py:35` |
| 11 | Altura e peso sem normalização; gênero e idade ignorados | `models/bmnet.py`, `routers/measurements.py` |
| 12 | Backbones congelados | `models/bmnet.py:18` |
| 13 | **Resolvido.** Troca peito/cintura e override de altura mascaravam erros | removidos de `services/prediction_service.py` |
| 14 | Código e dados de treino ausentes; sem métricas | repositório |
| 15 | **Resolvido (Fase 0).** `MNASNet1_0_Weights.DEFAULT` baixa pesos da internet a cada carga, mesmo com checkpoint próprio | `models/bmnet.py:13` |

## P1: confiabilidade

| # | Problema | Onde |
|---|---|---|
| 16 | **Resolvido (Fase 0).** `/predict` e `/predict-multi` quebrados (assinatura antiga de `predict`) e sem autenticação | `main.py:80`, `:121` |
| 17 | Inferência e rembg bloqueiam o event loop em rota `async` | `routers/measurements.py:126` |
| 18 | **Resolvido (Fase 0).** `get_current_user` duplicado (em `core/auth.py` e `routers/auth.py`), com `get_db` repetido em 3 arquivos | backend |
| 19 | Dois `PredictionService`/`ImageService` independentes | `main.py`, `routers/measurements.py` |
| 20 | Sem migrations, sem testes, sem CI | repositório |
| 21 | `MAX_IMAGE_SIZE` e `validators.py` não aplicados | backend |
| 22 | Erro 500 devolve `str(e)` ao cliente | `routers/measurements.py:183` |
| 23 | `POST /measurements/` ignora 8 dos 13 campos de medida | `routers/measurements.py:26` |

## Parcialmente tratados na Fase 0

- **20 (migrations, testes, CI):** Alembic, 17 testes de backend e `.github/workflows/ci.yml` existem. O workflow **ainda não foi executado no GitHub**; o frontend continua sem testes.
- **21:** `MAX_IMAGE_SIZE` e `validators.py` seguem sem uso nas rotas (Fase 3).

## Novos itens (encontrados na Fase 0)

| # | Problema | Onde / ação |
|---|---|---|
| 24 | Python global com `torch` 2.7.1 e `torchvision` 0.21.0 incompatíveis: o backend nem importa (`operator torchvision::nms does not exist`) | Usar o venv do projeto (`Backend/.venv`, par 2.7.1 + 0.22.1). Documentado em [09-ambiente-e-execucao.md](09-ambiente-e-execucao.md) |
| 25 | **Resolvido (Fase 0).** Código legado fora do Black/Ruff e do Prettier | Commit `style:` aplicado |
| 26 | `.env` e senha antiga continuam no **histórico** do git | Rotacionar credenciais; avaliar limpar histórico antes de tornar o repositório público |
| 27 | Migration `0001` e `docker-compose.yml` não testados em PostgreSQL/Docker | Rodar `docker compose up --build` e `alembic stamp head` no banco existente |
| 28 | `Backend/Dockerfile` usava Python 3.9, mas o código foi desenvolvido em 3.10 | Atualizado para 3.10 |
| 29 | Sem `.dockerignore` em `Backend/` e `Frontend/` (o da raiz não vale para esses contextos): `.env` ia para a imagem | **Resolvido (Fase 0)** |
| 30 | `BodyViewer3D`, textos e LGPD seguem como estavam | Fase 4 |

## P2: limpeza

- ~~Arquivos `.pyc` e `__pycache__` versionados.~~ Resolvido: removidos do índice e ignorados.
- `bmnet.pth` (31 MB) no git; mover para Git LFS ou Hugging Face Hub.
- ~~`docker-compose.yml`: contextos e `healthcheck` com `curl`.~~ Resolvido (healthcheck em Python; contextos corrigidos). Não executado.
- ~~`Frontend/Dockerfile`: `npm install --frozen-lockfile`.~~ Resolvido (`npm ci`).
- ~~`Frontend/vite.config.ts`: proxy para `manusvm.computer`.~~ Resolvido.
- `Backend/config.json` (`{"template": "node"}`) sem uso aparente.
- `orm_mode` e `.dict()` do Pydantic v1 com Pydantic 2 (avisos de depreciação); `declarative_base` e `datetime.utcnow` depreciados.
- README principal desatualizado (cita Mobile e "React (provável)").
- `requirements.txt` sem versões fixas.
- Comentários e mensagens em português dentro do código (ver convenção de idioma em [13-versionamento-documentacao.md](13-versionamento-documentacao.md)).
