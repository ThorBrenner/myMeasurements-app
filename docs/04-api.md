# API HTTP

Base local: `http://localhost:8001`. Documentação interativa gerada pelo FastAPI em `/docs`. Rotas protegidas exigem `Authorization: Bearer <token>`.

## Autenticação

| Método | Rota | Corpo | Resposta |
|---|---|---|---|
| POST | `/auth/register` | JSON `{email, name, password}` | `{id, email, name}`. Erro 400 se o e-mail já existe |
| POST | `/auth/login` | JSON `{email, password}` | `{access_token, token_type: "bearer"}`. Erro 401 se inválido |
| GET | `/auth/me` | | `{id, email, name}` (protegida). Token inválido ou usuário inexistente: 401 |

## Medidas (todas protegidas)

| Método | Rota | Descrição |
|---|---|---|
| POST | `/measurements/upload-photos` | `multipart/form-data`: `height` (100 a 250 cm), `weight` (25 a 400 kg), `gender` (opcional), `front_photo`, `side_photo`. Processa as fotos, prediz e salva. Resposta: `{success, measurement, model: {name, used_gender}, message}`. Erros: 422 se altura/peso fora da faixa ou se não houver pessoa clara na foto; 401 sem token |
| GET | `/measurements/` | Lista as medidas do usuário, da mais recente para a mais antiga |
| GET | `/measurements/{id}` | Uma medida (404 se não for do usuário) |
| POST | `/measurements/` | Cria medida manual. Só persiste `height_cm`, `weight_kg`, `chest_cm`, `waist_cm`, `hip_cm`, `thigh_cm`, `bicep_cm` |
| PUT | `/measurements/{id}` | Atualiza campos enviados |
| DELETE | `/measurements/{id}` | Remove |

`gender`: `male` ou `female` usa o modelo com gênero (mais preciso); qualquer outro valor (inclusive o `other` do formulário e vazio) usa o modelo só com altura e peso, e `used_gender` volta `false`. O frontend também envia `age`, que o backend ignora (o modelo não usa idade).

## Utilitárias

| Método | Rota | Observação |
|---|---|---|
| GET | `/` e `/health` | Health check (`/health` informa `model_loaded` e o nome do modelo, hoje `ridge-v1`) |

Os endpoints legados `/predict`, `/predict-multi` e `/segment` foram **removidos** na Fase 0 (estavam quebrados e sem autenticação).

## Formato da medida

`BodyMeasurementResponse`: `id`, `user_id`, `timestamp` (UTC) e os campos `*_cm` / `weight_kg` listados em [06-banco-de-dados.md](06-banco-de-dados.md). Campos ausentes vêm como `null`.

## Erros

Padrão FastAPI: `{"detail": "mensagem"}`. O upload devolve 500 com `Error processing photos: ...` para qualquer falha interna.
