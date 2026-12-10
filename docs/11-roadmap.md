# Roadmap

Fases ordenadas por dependência. Cada fase só é marcada concluída com evidência (testes, métricas ou revisão) registrada em [12-progress.md](12-progress.md).

## Fase 0: base de engenharia (concluída; Docker validado em 2026-12-09)

- [x] `.env` fora do git; segredos por variável de ambiente (`SECRET_KEY`, `DATABASE_URL`, `CORS_ORIGINS`, senha do Postgres).
- [x] `__pycache__`/`.pyc` fora do índice; endpoints legados quebrados removidos; `get_db`/`get_current_user` sem duplicação.
- [x] Black, Ruff, ESLint, TSDoc e Prettier configurados; `.pre-commit-config.yaml`.
- [x] 17 testes de backend (auth, CRUD e isolamento entre usuários, upload, pré-processamento, pós-processamento, contrato do modelo); CI em `.github/workflows/ci.yml`.
- [x] Alembic com a migration `0001`.
- [x] Frontend: `VITE_API_URL`, sem log de token, sem proxy temporário.
- [x] Commits locais, inclusive a formatação do legado em commit separado.
- [x] `docker compose up --build` validado e branch integrada à `main` (PR #15, 2026-12-10).
- [ ] **Pendente:** conferir o resultado do CI no GitHub, `alembic stamp head` em banco local anterior ao Alembic, `pre-commit install`.

Detalhes e evidências em [12-progress.md](12-progress.md).

## Fase 1: medir o modelo

- [x] Scripts de avaliação em `ml/` (`baseline_hw.py`, `eval_bmnet.py`) e dados do BodyM baixados em `ml/data/` (fora do git).
- [x] Experimentos 1 a 3: melhor modelo robusto = features congeladas + resíduo ridge + gênero (1,31 e 1,52 cm); fine-tuning sem evidência de ganho (ver 07-ml-model.md).
- [ ] Recuperar ou refazer o pipeline de **treino** em `ml/` (próximo passo; o código de treino original não existe).
- Decidir antes: o site será não comercial ou terá receita (afeta dataset e modelo de corpo; ver [14-modelo-datasets-estado-da-arte.md](14-modelo-datasets-estado-da-arte.md)).
- [x] Dataset, divisão e métrica definidos: BodyM, Test A e B oficiais, MAE em cm por medida.
- [x] Linha de base registrada em [07-ml-model.md](07-ml-model.md): o `bmnet.pth` atual (2,42 e 2,57 cm) é pior que a regressão linear só com altura e peso (1,62 e 1,74 cm).

## Fase 2: melhorar a precisão

- [x] Pré-processamento único (recorte, proporção, limiar, EXIF) compartilhado entre treino e API (`silhouette.py` = `ml/preprocess.py`).
- [x] Modelo `ridge-v1` na API, com gênero opcional (ver 07-ml-model.md).
- [x] Protocolo e script de avaliação com fotos reais ([15-protocolo-validacao-fotos-reais.md](15-protocolo-validacao-fotos-reais.md), `ml/eval_real.py`).
- [ ] **Executar** a coleta (piloto de 5 pessoas, depois 30 ou mais) e registrar os resultados em 07-ml-model.md.
- [x] Normalização, gênero, backbone descongelado e augmentation testados (experimentos 1 a 3, ver 07-ml-model.md).
- Mostrar incerteza ao usuário (±cm).

## Fase 3: serviço de inferência

- [x] Exportar para ONNX e servir em CPU, sem PyTorch na API.
- [ ] Reconstruir e medir a imagem Docker sem PyTorch.
- [x] Inferência fora do event loop; um único serviço compartilhado.
- [x] Limites de upload e mensagens de erro seguras.
- [x] Rate limit (em memória, um servidor).

## Fase 4: produto e publicação

- [x] Dashboard: compartilhar como imagem e exportar planilha `.xlsx` das medidas.
- [x] Manequim 3D paramétrico a partir das medidas da análise (dívida 30).
- [ ] Testar o 3D em navegador e celular; avaliar um modelo mais realista (SMPL exige licença comercial).
- [x] Cliente de API central com `VITE_API_URL`.
- [ ] i18n PT-BR/EN.
- [x] Guia de captura das fotos na interface (pose, distância, fundo).
- [x] LGPD: exclusão de conta e dados; política reescrita conforme o comportamento real.
- [x] LGPD: consentimento antes do upload, registrado e revogável.
- [ ] LGPD: contato, retenção e revisão jurídica.
- [x] Dados fictícios removidos do dashboard (dívida 31).
- Hospedagem: frontend estático, backend em container, Postgres gerenciado, pesos no Hugging Face Hub.
- HTTPS, CORS restrito, cookies seguros, monitoramento e backups.

## Fora do roadmap atual

App mobile e uso clínico.
