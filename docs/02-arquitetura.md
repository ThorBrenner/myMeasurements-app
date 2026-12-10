# Arquitetura

## Componentes

| Componente | Tecnologia | Pasta |
|---|---|---|
| Frontend | React 18, TypeScript, Vite, Tailwind, shadcn/ui | `Frontend/` |
| Backend / API | FastAPI, SQLAlchemy, Uvicorn | `Backend/` |
| Modelo de IA | onnxruntime (features e rembg) + ridge em NumPy | `Backend/app/services/`, `Backend/models/backbones.onnx` |
| Banco de dados | PostgreSQL 15 | serviço `postgres-db` no `docker-compose.yml` |
| Servidor web do frontend | nginx (imagem de build) | `Frontend/Dockerfile` |

## Fluxo principal: foto para medidas

```mermaid
sequenceDiagram
    participant U as Usuário
    participant F as Frontend (React)
    participant A as API (FastAPI)
    participant I as ImageService
    participant P as PredictionService
    participant D as PostgreSQL

    U->>F: foto frontal + lateral, altura, peso
    F->>A: POST /measurements/upload-photos (Bearer JWT)
    A->>I: process_image (cada foto)
    I-->>A: tensor 3x224x224 (silhueta)
    A->>P: predict(front, side, height, weight)
    P-->>A: 14 medidas (cm)
    A->>D: INSERT body_measurements
    A-->>F: measurement salva
    F->>U: navega para /dashboard
```

## Fluxo de autenticação

1. `POST /auth/register` cria o usuário com senha em bcrypt.
2. `POST /auth/login` devolve um JWT (HS256, 60 min).
3. O frontend guarda o token em `localStorage` e envia `Authorization: Bearer`.
4. `GET /auth/me` restaura a sessão ao recarregar a página.

## Implantação atual (`docker-compose.yml`)

Três serviços na rede `my-net`: `postgres-db` (porta 5432), `my-measurements-backend` (8001 no host) e `my-measurements-frontend` (80, nginx). O backend monta `Backend/models`, `uploads` e `temp` como volumes.

Observações (após a Fase 0):
- Segredos e senha do banco vêm de um `.env` na raiz (modelo em `.env.example`); o compose recusa iniciar sem `POSTGRES_PASSWORD` e `SECRET_KEY`.
- Os contextos de build usam `./Backend` e `./Frontend`. O backend só inicia depois do Postgres ficar saudável e executa `alembic upgrade head` ao subir.
- A URL da API é compilada no frontend pelo argumento `VITE_API_URL` (padrão `http://localhost:8001`, que o navegador acessa).
- O compose **não foi executado** nesta sessão (Docker indisponível); validar com `docker compose up --build`.

Ver [10-divida-tecnica.md](10-divida-tecnica.md).

## Decisões de arquitetura relevantes

Registradas em [12-progress.md](12-progress.md). Resumo: banco migrou de SQLite para PostgreSQL; autenticação por JWT próprio; inferência no próprio processo da API.
