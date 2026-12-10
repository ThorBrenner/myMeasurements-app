# Progresso, decisões e estado

Registro vivo. Entradas novas no topo de cada seção. Não registrar trabalho que não foi feito.

## Estado atual

- **2026-12-10 (Fase 4, branch `feature/phase-4-consent-guide`, commits locais):** consentimento antes do upload (API e tela, migration `0002`, exige 18 anos), guia de captura com ilustrações e miniaturas, e cliente de API único. Bancos existentes precisam de `alembic upgrade head` (o container faz ao iniciar). **Não testado em navegador.**
- **2026-12-10 (Fase 3, branch `feature/phase-3-inference`, commits locais):**
  - Limite de requisições em login, cadastro, upload e exclusão de conta. Corrigida uma regressão: a tela de login passara a exigir 8 caracteres e barrava contas antigas.
  - Backbones em ONNX; API sem PyTorch. Medido no computador do autor (60 análises, sem rembg): importação 3,77 s para 0,35 s; mediana por análise 35,2 ms para 5,8 ms; pico de memória 657 MB para 441 MB. Paridade nas 1.684 fotos do Test A: 9,5e-4 cm no máximo.
  - **Não verificado:** imagem Docker (Docker Desktop desligado).

- **2026-12-10 (CI):** o job de backend falhava com `No module named 'app'` ao rodar `pytest` (as verificações locais usavam `python -m pytest`, que esconde o problema). Corrigido com `pythonpath` no `pyproject.toml`; reproduzido e conferido num clone limpo (53 passaram, 1 pulado por falta do `ridge_v1.npz`). PRs #15 e #16 já estão na `main`.
- **2026-12-10 (branch `fix/privacy-and-hardening`, commits locais, sem push):** a Fase 0 e o `ridge-v1` entraram na `main` (PR #15).
  - API: erro 500 genérico; 413 acima de 10 MB por foto; 422 para arquivo que não é imagem ou acima de 64 MP; senha de 8 a 72 bytes; segmentação e inferência fora do event loop; `POST /measurements/` grava todos os campos.
  - Conta: `DELETE /auth/me` com senha e botão em `/profile`; removidos telefone, cidade e data de cadastro fictícios; visitante sem login vai para `/login`.
  - Dashboard: removidos os dados inventados; a data mostrada é a da análise.
  - "Share" (imagem) e "Export" (`.xlsx`) funcionam no dashboard; imagem e planilha conferidas gerando-as em Node com dados de exemplo, **sem teste no navegador**. O modelo 3D continua no escopo.
  - Manequim 3D no dashboard (`three` 0.187.0). Verificado: 5 testes da geometria (perímetros e comprimentos iguais aos medidos, altura, apoio no chão) e desenho conferido com um renderizador de teste. **Não testado:** a cena WebGL em navegador.
  - Privacidade: `/privacy` e os avisos de upload e da página inicial descrevem só o comportamento existente. **Falta** o e-mail de contato.
  - Verificado: 54 testes de backend; Ruff e Black; `tsc`, ESLint (0 erros) e build; teste de fumaça com os pesos e o `rembg` reais (foto em branco 422, silhueta desenhada 200, exclusão de conta 204). **Não verificado:** as telas novas no navegador e o Docker.

- **2026-12-09 (Fase 0, branch `feature/phase-0-foundation`, 8 commits locais, sem push; os arquivos Docker ainda não foram commitados):**
  - Git: `Backend/.env` e todos os `.pyc` saíram do índice (arquivos locais preservados); `.gitignore` cobre `.env`, caches Python, uploads e artefatos de ML.
  - Backend: `SECRET_KEY` obrigatória e `CORS_ORIGINS` por ambiente; endpoints `/predict`, `/predict-multi` e `/segment` removidos; `get_db` e `get_current_user` com definição única; `BMnet(pretrained=False)` ao carregar checkpoint; camada de banco desacoplada do PyTorch; Alembic com a migration `0001`; `create_all` removido do startup.
  - Frontend: `API_URL` central (`src/lib/api.ts`), logs de token removidos, `any` trocado por tipos, `require` do Tailwind trocado por `import`, proxy temporário removido.
  - Infra: `docker-compose.yml` sem segredos fixos e com contextos corretos; `Backend/.dockerignore` e `Frontend/.dockerignore`; Python 3.10 na imagem; `npm ci`.
  - Qualidade: Black, Ruff (NumPy), Prettier, ESLint + TSDoc, `.pre-commit-config.yaml`, 17 testes, `.github/workflows/ci.yml`.
  - Pesquisa de modelos e datasets: [14-modelo-datasets-estado-da-arte.md](14-modelo-datasets-estado-da-arte.md).
  - Local: `Backend/.env` ganhou `SECRET_KEY` gerada e `CORS_ORIGINS`. **Tokens emitidos antes disso deixam de valer** (faça login de novo).
- **2026-12-09**: documentação inicial criada em `docs/` a partir da leitura do código (commit `e698508`). Nenhuma alteração de código nesta data. Pendências priorizadas em [10-divida-tecnica.md](10-divida-tecnica.md); fases em [11-roadmap.md](11-roadmap.md).

## Decisões (ADRs leves)

Formato: contexto, decisão, consequências.

### ADR-001: Banco PostgreSQL (retroativa, commit `a5e5f34`)

- **Contexto**: SQLite não serve para múltiplos processos nem para publicação.
- **Decisão**: usar PostgreSQL 15 via SQLAlchemy.
- **Consequências**: `DATABASE_URL` obrigatória; ainda sem migrations.

### ADR-002: Remoção do app Mobile (retroativa, commit `e698508`)

- **Decisão**: focar no site; a pasta `Mobile` saiu do repositório.

### ADR-005: Segredos só por ambiente (2026-12-09)

- **Contexto**: `.env` versionado, chave JWT literal e senha de banco no compose.
- **Decisão**: `SECRET_KEY` e `DATABASE_URL` obrigatórias, sem valor padrão; CORS por lista; compose lê um `.env` da raiz e recusa iniciar sem os segredos.
- **Consequências**: o app não sobe sem configuração. O histórico do git ainda contém os valores antigos (rotacionar).

### ADR-006: Alembic é o dono do schema (2026-12-09)

- **Decisão**: o schema muda só por migrations; `create_all` saiu do startup. O container roda `alembic upgrade head` ao iniciar.
- **Consequências**: bancos criados antes precisam de `alembic stamp head` uma vez.

### ADR-007: Formatação do legado em commit separado (2026-12-09, aplicada)

- **Contexto**: aplicar Black, Ruff e Prettier ao código existente mudaria dezenas de arquivos e esconderia as mudanças funcionais.
- **Decisão**: não formatar o legado junto da Fase 0. Quando os commits forem autorizados: primeiro as mudanças funcionais, depois um commit `style: apply black, ruff and prettier`.
- **Consequências**: até esse commit, `black --check`, `ruff check` e `prettier --check` falham no código legado e o CI de formatação fica vermelho. Validado numa cópia: formatar mantém os 17 testes passando.

### ADR-008: Ambiente do backend em venv com PyTorch CPU (2026-12-09)

- **Contexto**: o Python global tinha `torch` e `torchvision` incompatíveis.
- **Decisão**: venv em `Backend/.venv` com torch 2.7.1 e torchvision 0.22.1 (CPU); o CI usa o mesmo par.
- **Consequências**: `requirements.txt` continua sem versões fixas (item 20 da dívida técnica); fixar versões é trabalho futuro.

### ADR-009: A API usa features congeladas + ridge, não a cabeça do BMnet (2026-12-09)

- **Contexto:** nos experimentos 1 a 3 o modelo mais robusto foi `linear(altura, peso, gênero) + ridge(features)` (1,30 e 1,50 cm). O `bmnet.pth` original ficou em 2,42 e 2,57 cm e o fine-tuning não mostrou ganho confiável.
- **Decisão:** servir o ridge (`ridge-v1`), reaproveitando os backbones do `bmnet.pth` e o recorte da silhueta; gênero opcional na API (sem gênero, usa a variante só com altura e peso); removidos o override de altura e a troca peito/cintura.
- **Consequências:** o backend precisa de `ridge_v1.npz` (fora do git); o pré-processamento fica em um módulo único copiado de `ml/` (teste de sincronia); desempenho em fotos reais ainda não medido.

### ADR-003: Inferência em CPU para publicação (proposta, 2026-12-09)

- **Contexto**: o modelo é pequeno (31 MB) e o computador do autor não tem GPU forte.
- **Decisão proposta**: treinar no Kaggle (GPU gratuita) e servir em CPU, preferencialmente via ONNX.
- **Status**: implementada em 2026-12-10 (onnxruntime; PyTorch fora de `requirements.txt`).

### ADR-004: Pesos de modelo fora do git (proposta, 2026-12-09)

- **Decisão proposta**: manter pesos no Hugging Face Hub ou Git LFS; o git guarda apenas a referência e a versão.
- **Status**: não implementada (`bmnet.pth` ainda está versionado).

## Fase 1: linha de base do modelo (2026-12-09)

- Baixei do bucket público do BodyM os CSVs e as silhuetas de Test A e B (`ml/data/`, 50 MB, fora do git). Não baixei as imagens de treino ainda (só serão necessárias para treinar).
- `ml/baseline_hw.py` e `ml/eval_bmnet.py` medem o MAE por medida. Resultados completos em [07-ml-model.md](07-ml-model.md).
- **Achado:** o `bmnet.pth` atual tem MAE médio de 2,42 cm (Test A) e 2,57 cm (Test B), pior que uma regressão linear só com altura e peso (1,62 e 1,74 cm). A altura, mesmo sendo entrada, sai com erro de 3,7 cm.
- **Consequência:** o ganho esperado na Fase 2 é alto e começa por corrigir o que impede o modelo de usar altura e peso (normalização). Qualquer modelo novo precisa bater 1,6 a 1,7 cm para valer a pena; o alvo realista é ficar bem abaixo disso.
- **Experimento 1 (normalização):** melhor variante 2,01 e 2,17 cm, ainda pior que a regressão linear (1,62 e 1,74). Detalhes em [07-ml-model.md](07-ml-model.md). Próximo: modelar o resíduo sobre a regressão linear.
- **Experimento 2 (resíduo sobre a regressão linear):** 1,35 e 1,58 cm sem gênero, 1,31 e 1,52 com gênero, contra 1,62 e 1,74 da regressão sozinha e 2,42 e 2,57 do `bmnet.pth` atual. As imagens ajudam, mas pouco. Detalhes em [07-ml-model.md](07-ml-model.md).
- **Experimento 3 (Kaggle, 4 rodadas, 1 semente):** recorte quase não muda nada (1,34 e 1,55); backbone treinado sem gênero piora (sobreajuste); a única rodada que melhora é a com gênero e augmentation (1,22 no Test A, 1,56 no Test B), sem evidência de superar o ridge com gênero (1,31 e 1,52). Detalhes em [07-ml-model.md](07-ml-model.md).
- **API com o modelo ridge (ADR-009):** `ridge-v1` no backend (gênero opcional, validação de faixas, 422 para foto sem pessoa clara). Testes: 35 no backend (inclui o artefato real); paridade API x exportação confirmada; rota exercitada no Docker com fotos **sintéticas**. **Não medido:** desempenho com fotos reais de usuários.
- **Protocolo de validação com fotos reais (doc 15) e `ml/eval_real.py`:** prontos. O script usa o mesmo código da API, compara com fita, separa viés de dispersão, compara com o modelo linear (as fotos ajudam?), estima o ruído da fita e registra a confiança da máscara para recalibrar a checagem de pessoa. Testado só com dados **sintéticos**; nenhuma coleta real foi feita.
- **Não feito:** repetir o fine-tuning com várias sementes e controles; gênero como entrada, augmentation; checagem da licença no texto do dataset; checagem de diversidade (gênero, idade, etnia) do BodyM.

## Testes e verificações executados (2026-12-09)

| Verificação | Resultado |
|---|---|
| `pytest` em `Backend` (venv com torch 2.7.1 + torchvision 0.22.1 CPU) | 17 passaram |
| `alembic upgrade head`, `alembic check`, `downgrade base`, `upgrade head` em SQLite temporário | sem erros e sem diferenças modelo x migration |
| Black e Ruff + `pytest` numa **cópia** do backend já formatada | Ruff limpo, Black limpo, 17 passaram |
| `npm run lint` | 0 erros, 8 avisos (shadcn gerado) |
| `tsc -p tsconfig.app.json --noEmit` | sem erros |
| `npm run build` com `VITE_API_URL` customizada | build ok; a URL aparece no bundle |
| `pre-commit install-hooks` e hooks `detect-private-key`, `check-yaml`, `check-json`, `check-merge-conflict` | ok |

Depois da formatação do legado (commit `style:`): Ruff e Black limpos, 17 testes, Prettier limpo, ESLint 0 erros, tsc e build ok.

**Docker validado (2026-12-09):** `docker compose up --build` sobe os 3 containers; a migration 0001 roda no PostgreSQL; `/health` retorna `model_loaded: true`; registro, login e rota autenticada funcionam (testados por dentro do container); o frontend responde 200 em `http://localhost/` (porta 80). A porta 8000 do host estava ocupada pelo VS Code, então a API foi publicada em 8001 (compose, `VITE_API_URL` e padrões do frontend).

**Não executado:** CI no GitHub (nenhum push); testes de frontend (não existem).

## Bloqueios e decisões pendentes do autor

- **Comercial ou não?** O site terá receita? Define se o BodyM (uso não comercial) e modelos de corpo como o SMPL (licença comercial paga) podem ser usados. Ver [14-modelo-datasets-estado-da-arte.md](14-modelo-datasets-estado-da-arte.md).
- **E-mail de contato** da política de privacidade (`CONTACT_EMAIL` em `Privacy.tsx`).
- **Credenciais antigas:** a senha de banco que estava em `Backend/.env` e no compose (`123456`) e a chave JWT literal ficaram no histórico do git. Trocar onde forem reais.

- Código e dados de treino do BMnet não foram encontrados no repositório (ver [07-ml-model.md](07-ml-model.md)).
