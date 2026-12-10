# API HTTP

Base local: `http://localhost:8001`. Documentação interativa gerada pelo FastAPI em `/docs`. Rotas protegidas exigem `Authorization: Bearer <token>`.

## Autenticação

| Método | Rota | Corpo | Resposta |
|---|---|---|---|
| POST | `/auth/register` | JSON `{email, name, password}` | `{id, email, name}`. Erro 400 se o e-mail já existe; 422 se a senha tiver menos de 8 caracteres ou mais de 72 bytes |
| POST | `/auth/login` | JSON `{email, password}` | `{access_token, token_type: "bearer"}`. Erro 401 se inválido |
| GET | `/auth/me` | | `{id, email, name, has_photo_consent}` (protegida). Token inválido ou usuário inexistente: 401 |
| POST | `/auth/me/consent` | JSON `{version}`. Registra o consentimento (versão e data). 409 se a versão não for a atual (`core/consent.py`) |
| DELETE | `/auth/me/consent` | 204. Revoga o consentimento; as medidas salvas permanecem |
| DELETE | `/auth/me` | JSON `{password}` | 204. Apaga a conta e todas as medidas do usuário (protegida). Senha errada: 403 |

### Limites de requisições

Contadores em memória (um único servidor), com janela deslizante. Ao estourar: **429** com `Retry-After`.

| Rota | Limite | Chave |
|---|---|---|
| `POST /auth/login` | 10 por minuto | endereço IP |
| `POST /auth/register` | 10 por hora | endereço IP |
| `POST /measurements/upload-photos` | 20 por hora | usuário |
| `DELETE /auth/me` | 5 por minuto | usuário |

O IP é o da conexão; `X-Forwarded-For` é ignorado porque o cliente pode forjá-lo. Atrás de um proxy (ou do NAT do Docker Desktop) todos aparecem com o mesmo IP: configurar o proxy antes de publicar. `RATE_LIMIT_ENABLED=false` desliga os limites.

## Medidas (todas protegidas)

| Método | Rota | Descrição |
|---|---|---|
| POST | `/measurements/upload-photos` | `multipart/form-data`: `height` (100 a 250 cm), `weight` (25 a 400 kg), `gender` (opcional), `front_photo`, `side_photo`. Processa as fotos, prediz e salva. Resposta: `{success, measurement, model: {name, used_gender}, message}`. Erros: 422 se altura/peso fora da faixa, arquivo que não é imagem, resolução acima de 64 MP ou sem pessoa clara na foto; 403 sem consentimento vigente; 413 se uma foto passar de `MAX_IMAGE_SIZE` (10 MB); 401 sem token |
| GET | `/measurements/` | Lista as medidas do usuário, da mais recente para a mais antiga |
| GET | `/measurements/{id}` | Uma medida (404 se não for do usuário) |
| POST | `/measurements/` | Cria medida manual com todos os campos enviados |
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

Padrão FastAPI: `{"detail": "mensagem"}`. Em falha interna, o upload devolve 500 com `Error processing photos`; a causa fica só no log do servidor.

O limite de tamanho é verificado depois que o servidor recebe o corpo; em produção, limitar também no proxy.
