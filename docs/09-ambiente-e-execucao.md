# Ambiente e execução

## Requisitos

- Python 3.10 (versão usada no desenvolvimento e agora na imagem Docker).
- Node.js **20** e npm (o `Dockerfile` e o CI usam Node 20; com Node 18 o `npm ci` mostra aviso de engine).
- PostgreSQL 15 (ou Docker).
- GPU é **opcional**: a inferência roda em CPU. O treino é que precisa de GPU (ver [07-ml-model.md](07-ml-model.md) e [14-modelo-datasets-estado-da-arte.md](14-modelo-datasets-estado-da-arte.md)).

## Backend local

Use um venv do projeto. O Python global desta máquina tem `torch` e `torchvision` incompatíveis entre si e **não** serve para exportar o modelo (item 24 de [10-divida-tecnica.md](10-divida-tecnica.md)).

```powershell
cd Backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

Edite `Backend/.env` e preencha, no mínimo:

| Variável | Como obter |
|---|---|
| `DATABASE_URL` | `postgresql://usuario:senha@localhost:5432/my_measurements_db` |
| `SECRET_KEY` | `python -c "import secrets; print(secrets.token_urlsafe(48))"` |

Banco e servidor:

```powershell
alembic upgrade head      # banco novo
alembic stamp head        # OU, se o banco já tinha as tabelas criadas antes do Alembic
python run_server.py
```

- API em `http://localhost:8000` (8001 no Docker), documentação em `/docs`.
- A API precisa de `Backend/models/backbones.onnx` e `Backend/models/ridge_v1.npz`, que **não vêm no git**. Gere o primeiro com `python ml/export_onnx.py` (usa `bmnet.pth`, precisa das dependências de desenvolvimento) e o segundo com `python ml/export_ridge.py` (precisa de `ml/data/`; licença do BodyM, ADR-004).
- O backend **não inicia** sem `DATABASE_URL` e `SECRET_KEY`.

## Frontend local

```powershell
cd Frontend
npm ci
npm run dev
```

Abre em `http://localhost:8080`. A API vem de `VITE_API_URL` (padrão `http://localhost:8001`); para mudar, copie `Frontend/.env.example` para `Frontend/.env.local`.

## Docker Compose

```powershell
Copy-Item .env.example .env      # na raiz; preencha POSTGRES_PASSWORD e SECRET_KEY
docker compose up --build
```

Sobe Postgres (porta 5432, só em localhost), backend (8001 no host) e frontend (80). O compose recusa iniciar sem `POSTGRES_PASSWORD` e `SECRET_KEY`. Se o volume do Postgres já tem tabelas de antes do Alembic, rode `alembic stamp head` dentro do container do backend uma vez. Este fluxo foi validado em 2026-12-09.

## Verificações

| O que | Comando (a partir da pasta indicada) |
|---|---|
| Testes do backend | `Backend`: `pytest` (usa SQLite em memória; não precisa de PostgreSQL, rede nem GPU) |
| Lint do backend | `Backend`: `ruff check .` e `black --check .` |
| Migrations | `Backend`: `alembic check` (modelos e migrations em dia) |
| Lint do frontend | `Frontend`: `npm run lint` |
| Tipos do frontend | `Frontend`: `npx tsc -p tsconfig.app.json --noEmit` |
| Build do frontend | `Frontend`: `npm run build` |
| Formatação do frontend | `Frontend`: `npm run format:check` |
| API no ar | `GET http://localhost:8001/health` retorna `model_loaded: true` |

## Hooks de pre-commit (opcional, recomendado)

```powershell
pip install pre-commit
pre-commit install
```

Roda Black, Ruff, Prettier (só `Frontend/src`, fora de `components/ui`) e verificações de segredo e arquivos grandes a cada commit. As regras estão em [13-versionamento-documentacao.md](13-versionamento-documentacao.md).

## CI

`.github/workflows/ci.yml` roda em PR e em push para `main`: backend (Ruff, Black, migrations, testes), frontend (ESLint, tipos, Prettier, build) e segurança (gitleaks, `pip-audit` e `npm audit` apenas informativos). Os checks de Black e Prettier só ficam verdes depois do commit de formatação do código legado (ver [12-progress.md](12-progress.md)).
