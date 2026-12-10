# Backend

FastAPI em `Backend/`. Ponto de entrada: `app.main:app` (iniciado por `run_server.py`, porta 8000 dentro do container, publicada no host como 8001, `reload=True`).

## Estrutura

```text
Backend/
  run_server.py              # inicia o uvicorn
  config.json                # {"template": "node"}, sem uso aparente
  requirements.txt
  models/bmnet.pth           # pesos de origem (31 MB, versionados no git)
  models/backbones.onnx      # backbones exportados (24 MB, fora do git)
  alembic/, alembic.ini      # migrations (versions/0001 cria users e body_measurements)
  tests/                     # pytest (SQLite em memória, sem rede nem PostgreSQL)
  pyproject.toml             # Black, Ruff (NumPy docstrings) e pytest
  requirements-dev.txt       # testes, lint e migrations
  app/
    main.py                  # app, CORS, startup do modelo, / e /health
    core/config.py           # Settings (pydantic-settings, lê .env)
    core/auth.py             # JWT, bcrypt, get_db e get_current_user (única definição)
    models/database.py       # engine, SessionLocal, Base
    models/user.py           # tabela users
    models/measurements.py   # tabela body_measurements
    models/schemas.py        # schemas Pydantic
    routers/auth.py          # /auth/register, /auth/login, /auth/me (consulta e exclusão)
    routers/measurements.py  # CRUD e /measurements/upload-photos
    services/image_service.py       # remoção de fundo e silhueta
    services/prediction_service.py  # carga do modelo e predição
    utils/validators.py      # validações de imagem e altura/peso (não usadas pelas rotas)
```

## Serviços

- **PredictionService** (`services/prediction_service.py`): extrai as features com `onnxruntime` (`models/backbones.onnx`, gerado por `ml/export_onnx.py`), aplica o modelo `ridge-v1` (`services/ridge_model.py`, `models/ridge_v1.npz`), prediz as 14 medidas e só garante mínimo 0.1 e arredondamento para 1 casa.
- **ImageService** (`services/image_service.py`): EXIF, remoção de fundo (rembg), máscara binária (`alpha > 127`), checagem de confiança da máscara, recorte e tensor (`services/silhouette.py`, cópia exata de `ml/preprocess.py`). Roda em thread, uma segmentação por vez.

Existe uma única instância de cada serviço, criada em `routers/measurements.py`. `main.py` a importa e carrega o modelo no startup. A API não importa PyTorch.

## Configuração

`app/core/config.py` (`Settings`). Variáveis lidas do `.env`:

| Variável | Padrão | Observação |
|---|---|---|
| `DATABASE_URL` | obrigatória | `postgresql://usuario:senha@host:porta/banco` |
| `SECRET_KEY` | obrigatória | chave de assinatura do JWT; sem valor padrão de propósito |
| `ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES` | `HS256`, `60` | |
| `CORS_ORIGINS` | `http://localhost:8080,http://localhost` | origens permitidas, separadas por vírgula |
| `FEATURES_MODEL_PATH` | `models/backbones.onnx` | gerado por `ml/export_onnx.py` |
| `RIDGE_MODEL_PATH` | `models/ridge_v1.npz` | gerado por `ml/export_ridge.py` |
| `RATE_LIMIT_ENABLED` | `true` | limites em [04-api.md](04-api.md) |
| `IMAGE_SIZE`, `MAX_IMAGE_SIZE` | `(224,224)`, 10 MB | `MAX_IMAGE_SIZE` limita cada foto do upload (413) |
| `UPLOAD_DIR`, `TEMP_DIR` | `uploads`, `temp` | criados na inicialização |

`core/auth.py` lê `SECRET_KEY`, `ALGORITHM` e a expiração de `settings`.

## Banco

O schema é gerenciado por **Alembic** (`alembic upgrade head`); o startup não cria mais tabelas. Ver [06-banco-de-dados.md](06-banco-de-dados.md).

## Dependências

Listadas em `requirements.txt`, sem versões fixas (apenas mínimos), e sem PyTorch. `requirements-dev.txt` acrescenta `torch`, `torchvision` e `onnx` para exportar o modelo e testar a paridade (par validado: 2.7.1 com 0.22.1, CPU). Imagem Docker usa Python 3.10.

Contratos HTTP em [04-api.md](04-api.md). Problemas conhecidos em [10-divida-tecnica.md](10-divida-tecnica.md).
