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
| 7 | **Parcial.** Há exclusão de conta e dados e a política descreve o comportamento real. Há consentimento registrado antes do upload. Faltam retenção definida, contato e revisão jurídica | produto |

## P1: precisão do modelo

| # | Problema | Onde |
|---|---|---|
| 8 | **Resolvido (Fase 2).** Sem recorte pela silhueta; `Resize` distorcia a proporção | `services/silhouette.py` |
| 9 | **Resolvido (Fase 2).** Máscara com `alpha > 0` | `services/image_service.py` |
| 10 | **Resolvido (Fase 2).** Sem correção da orientação EXIF | `services/image_service.py` |
| 11 | **Parcial.** O `ridge-v1` usa altura, peso e gênero; idade segue sem uso, embora o formulário a exija | `services/ridge_model.py`, `PhotoUploadForm.tsx` |
| 12 | Backbones congelados | `models/bmnet.py:18` |
| 13 | **Resolvido.** Troca peito/cintura e override de altura mascaravam erros | removidos de `services/prediction_service.py` |
| 14 | Código e dados de treino ausentes; sem métricas | repositório |
| 15 | **Resolvido (Fase 0).** `MNASNet1_0_Weights.DEFAULT` baixa pesos da internet a cada carga, mesmo com checkpoint próprio | `models/bmnet.py:13` |

## P1: confiabilidade

| # | Problema | Onde |
|---|---|---|
| 16 | **Resolvido (Fase 0).** `/predict` e `/predict-multi` quebrados (assinatura antiga de `predict`) e sem autenticação | `main.py:80`, `:121` |
| 17 | **Resolvido.** Inferência e rembg bloqueavam o event loop | `run_in_threadpool` nos serviços |
| 18 | **Resolvido (Fase 0).** `get_current_user` duplicado (em `core/auth.py` e `routers/auth.py`), com `get_db` repetido em 3 arquivos | backend |
| 19 | **Resolvido.** Há uma única instância de cada serviço | `routers/measurements.py` |
| 20 | Sem migrations, sem testes, sem CI | repositório |
| 21 | **Parcial.** `MAX_IMAGE_SIZE`, limite de pixels e checagem de imagem aplicados; `utils/validators.py` segue sem uso | backend |
| 22 | **Resolvido.** Erro 500 devolvia `str(e)` ao cliente | `routers/measurements.py:183` |
| 23 | **Resolvido.** `POST /measurements/` ignorava 8 campos de medida | `routers/measurements.py:26` |

## Parcialmente tratados na Fase 0

- **20 (migrations, testes, CI):** Alembic, 17 testes de backend e `.github/workflows/ci.yml` existem. O workflow **ainda não foi executado no GitHub**; o frontend continua sem testes.
- **21:** `validators.py` segue sem uso (remover ou integrar).

## Novos itens (encontrados na Fase 0)

| # | Problema | Onde / ação |
|---|---|---|
| 24 | Python global com `torch` 2.7.1 e `torchvision` 0.21.0 incompatíveis: o backend nem importa (`operator torchvision::nms does not exist`) | Usar o venv do projeto (`Backend/.venv`, par 2.7.1 + 0.22.1). Documentado em [09-ambiente-e-execucao.md](09-ambiente-e-execucao.md) |
| 25 | **Resolvido (Fase 0).** Código legado fora do Black/Ruff e do Prettier | Commit `style:` aplicado |
| 26 | `.env` e senha antiga continuam no **histórico** do git | Rotacionar credenciais; avaliar limpar histórico antes de tornar o repositório público |
| 27 | Migration `0001` e `docker-compose.yml` não testados em PostgreSQL/Docker | Rodar `docker compose up --build` e `alembic stamp head` no banco existente |
| 28 | `Backend/Dockerfile` usava Python 3.9, mas o código foi desenvolvido em 3.10 | Atualizado para 3.10 |
| 29 | Sem `.dockerignore` em `Backend/` e `Frontend/` (o da raiz não vale para esses contextos): `.env` ia para a imagem | **Resolvido (Fase 0)** |
| 30 | **Parcial.** Há um manequim 3D coerente com as medidas, ainda não testado em navegador. Não é uma réplica do corpo; as proporções não medidas são fixas. Textos sem i18n | `lib/mannequin.ts`, Fase 4 |
| 31 | **Resolvido.** O dashboard mostrava tempo, "acurácia", versão de modelo e tamanho de roupa inventados. Os botões "Share" e "Export" passaram a funcionar | `Frontend/src/pages/Dashboard.tsx` |
| 32 | **Resolvido** para um servidor. Limite em memória; várias instâncias ou proxy exigem armazenamento compartilhado e o IP real | `core/rate_limit.py` |
| 33 | A landing page promete medidas precisas, sem validação com fotos reais | `Frontend/src/pages/Index.tsx` |
| 34 | Sem `.gitattributes`: com `core.autocrlf=true` no Windows, `prettier --check` local acusa arquivos não alterados | raiz do repositório |

## P2: limpeza

- ~~Arquivos `.pyc` e `__pycache__` versionados.~~ Resolvido: removidos do índice e ignorados.
- `bmnet.pth` (31 MB) no git; mover para Git LFS ou Hugging Face Hub. Os artefatos servidos (`backbones.onnx`, `ridge_v1.npz`) ficam fora do git.
- ~~`docker-compose.yml`: contextos e `healthcheck` com `curl`.~~ Resolvido (healthcheck em Python; contextos corrigidos). Não executado.
- ~~`Frontend/Dockerfile`: `npm install --frozen-lockfile`.~~ Resolvido (`npm ci`).
- ~~`Frontend/vite.config.ts`: proxy para `manusvm.computer`.~~ Resolvido.
- `Backend/config.json` (`{"template": "node"}`) sem uso aparente.
- `orm_mode` e `.dict()` do Pydantic v1 com Pydantic 2 (avisos de depreciação); `declarative_base` e `datetime.utcnow` depreciados.
- README principal desatualizado (cita Mobile e "React (provável)").
- `requirements.txt` sem versões fixas.
- Comentários e mensagens em português dentro do código (ver convenção de idioma em [13-versionamento-documentacao.md](13-versionamento-documentacao.md)).
