# Banco de dados

PostgreSQL 15 (desde o commit `a5e5f34`, antes era SQLite). Acesso via SQLAlchemy 2 com `DATABASE_URL`. O schema é gerenciado por **Alembic** (`Backend/alembic/`). A migration `0001` cria `users` e `body_measurements` e foi verificada em SQLite (upgrade, `alembic check` sem diferenças, downgrade); **não foi testada em PostgreSQL** (Docker indisponível na sessão).

## `users`

| Coluna | Tipo | Observações |
|---|---|---|
| `id` | String (PK) | UUID4 em texto |
| `email` | String | único, indexado, obrigatório |
| `name` | String | obrigatório |
| `hashed_password` | String | bcrypt via passlib |
| `consent_version` | String | versão do consentimento aceito; `NULL` sem consentimento (migration `0002`) |
| `consented_at` | DateTime | quando aceitou (UTC) |

## `body_measurements`

| Coluna | Tipo | Observações |
|---|---|---|
| `id` | String (PK) | UUID4 em texto |
| `user_id` | String (FK `users.id`) | obrigatório |
| `timestamp` | DateTime | `datetime.utcnow` (sem fuso) |
| `height_cm`, `weight_kg` | Float | informados pelo usuário |
| `chest_cm`, `waist_cm`, `hip_cm`, `thigh_cm`, `bicep_cm` | Float | |
| `ankle_cm`, `arm_length_cm`, `calf_cm`, `forearm_cm` | Float | |
| `leg_length_cm`, `shoulder_breadth_cm`, `shoulder_to_crotch_cm`, `wrist_cm` | Float | |

Todas as colunas de medida aceitam `NULL`. Relacionamento: `BodyMeasurement.user` aponta para `User`.

### Mapeamento modelo de IA para coluna

| Saída do modelo | Coluna |
|---|---|
| `ankle` | `ankle_cm` |
| `arm-length` | `arm_length_cm` |
| `bicep` | `bicep_cm` |
| `calf` | `calf_cm` |
| `chest` | `chest_cm` |
| `forearm` | `forearm_cm` |
| `height` | não salvo; `height_cm` guarda o valor informado |
| `hip` | `hip_cm` |
| `leg-length` | `leg_length_cm` |
| `shoulder-breadth` | `shoulder_breadth_cm` |
| `shoulder-to-crotch` | `shoulder_to_crotch_cm` |
| `thigh` | `thigh_cm` |
| `waist` | `waist_cm` |
| `wrist` | `wrist_cm` |

## Migrations

```powershell
cd Backend
.venv\Scripts\Activate.ps1
alembic upgrade head                    # banco novo
alembic stamp head                      # banco que já tinha as tabelas (criadas antes do Alembic)
alembic revision --autogenerate -m "descrição"   # nova migration após mudar um modelo
```

Um banco criado antes do Alembic precisa de `alembic stamp head` **uma vez**; sem isso `upgrade head` falha com "table already exists". O container do backend executa `alembic upgrade head` ao iniciar.

## Pendências

- Considerar guardar `gender`/`age` (hoje coletados e descartados) e a versão do modelo que gerou cada medição.
- Trocar `utcnow` por datas com fuso (`timezone=True`).
- A senha do Postgres no `docker-compose.yml` é de desenvolvimento e não pode ir para produção.
