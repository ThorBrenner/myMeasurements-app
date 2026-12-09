# Roadmap

Fases ordenadas por dependência. Cada fase só é marcada concluída com evidência (testes, métricas ou revisão) registrada em [12-progress.md](12-progress.md).

## Fase 0: base de engenharia (concluída no código em 2026-12-09; falta validar Docker)

- [x] `.env` fora do git; segredos por variável de ambiente (`SECRET_KEY`, `DATABASE_URL`, `CORS_ORIGINS`, senha do Postgres).
- [x] `__pycache__`/`.pyc` fora do índice; endpoints legados quebrados removidos; `get_db`/`get_current_user` sem duplicação.
- [x] Black, Ruff, ESLint, TSDoc e Prettier configurados; `.pre-commit-config.yaml`.
- [x] 17 testes de backend (auth, CRUD e isolamento entre usuários, upload, pré-processamento, pós-processamento, contrato do modelo); CI em `.github/workflows/ci.yml`.
- [x] Alembic com a migration `0001`.
- [x] Frontend: `VITE_API_URL`, sem log de token, sem proxy temporário.
- [x] Commits locais, inclusive a formatação do legado em commit separado.
- [ ] **Pendente:** `docker compose up --build` (e o commit dos arquivos Docker), primeira execução do CI no GitHub (exige push), `alembic stamp head` no banco local, `pre-commit install`.

Detalhes e evidências em [12-progress.md](12-progress.md).

## Fase 1: medir o modelo

- Recuperar ou refazer o pipeline de treino em `ml/`.
- Decidir antes: o site será não comercial ou terá receita (afeta dataset e modelo de corpo; ver [14-modelo-datasets-estado-da-arte.md](14-modelo-datasets-estado-da-arte.md)).
- Definir dataset, divisão e métrica (erro médio absoluto em cm por medida).
- Registrar a linha de base do `bmnet.pth` atual.

## Fase 2: melhorar a precisão

- Pré-processamento único (recorte, proporção, limiar, EXIF) compartilhado entre treino e API.
- Normalização de entradas e alvos, gênero como entrada, backbone descongelado, augmentation.
- Treino no Kaggle (GPU T4); comparar arquiteturas.
- Validação com fotos reais e fita métrica (com consentimento).
- Mostrar incerteza ao usuário (±cm).

## Fase 3: serviço de inferência

- Exportar para ONNX e servir em CPU.
- Tirar a inferência do event loop; um único serviço compartilhado.
- Limites de upload, rate limit, mensagens de erro seguras.

## Fase 4: produto e publicação

- Cliente de API central com `VITE_API_URL`; i18n PT-BR/EN.
- Guia de captura das fotos na interface (pose, distância, fundo).
- LGPD: consentimento, exclusão de conta e dados, política revisada.
- Hospedagem: frontend estático, backend em container, Postgres gerenciado, pesos no Hugging Face Hub.
- HTTPS, CORS restrito, cookies seguros, monitoramento e backups.

## Fora do roadmap atual

App mobile, visualização 3D real, uso clínico.
