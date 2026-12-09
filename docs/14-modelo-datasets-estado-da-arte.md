# Modelo, datasets e estado da arte

Pesquisa de 2026-12-09 para decidir como melhorar o BMnet (ver [07-ml-model.md](07-ml-model.md)). Fatos vêm das fontes no fim. O que é opinião ou inferência está marcado como tal. Não é aconselhamento jurídico.

## Resumo das respostas

| Pergunta | Resposta curta |
|---|---|
| Trocar de modelo? | **Não como primeiro passo.** O formato atual (duas silhuetas + altura + peso para 14 medidas) é o mesmo do dataset BodyM. O ganho provável está no pré-processamento, no treino e em dados sintéticos, não na troca de arquitetura. |
| Qual o estado da arte? | Não existe benchmark público padrão para "duas fotos de celular para medidas". A pesquisa recente (2025) usa **modelos de corpo 3D (SMPL/SMPL-X)** e extrai as medidas da malha. É mais pesada e tem restrição de licença. |
| O dataset é bom? | É um bom ponto de partida, com ressalvas (captura controlada, rótulos vindos de scan 3D, licença não comercial). |
| Existe melhor? | Não encontrei um dataset público melhor para este formato. As alternativas são menores, ou pagas, ou de outro tipo (scans, profundidade). |

## O dataset atual (hipótese: BodyM)

O BodyM, da Amazon, tem as mesmas 14 colunas do BMnet, na mesma ordem (confirmado ao baixar os CSVs). Que o BMnet tenha sido treinado nele **continua sendo hipótese** (o código de treino não está no repositório). O nome do projeto, "Body Sim Learner", lembra o artigo que acompanha o dataset (inferência minha).

Fatos:
- 8.978 silhuetas frontais e laterais de 2.505 pessoas reais, com altura, peso e 14 medidas.
- Divisões oficiais: treino, Test Set A e Test Set B.
- As medidas vêm de **scans 3D** (scanner fotogramétrico), registrados em malha SMPL e colocados em pose A. Ou seja, o rótulo é medido sobre a malha, não com fita métrica.
- Acesso público no S3, sem conta AWS: `aws s3 ls --no-sign-request s3://amazon-bodym/`.
- **Licença:** as páginas citam CC BY-NC 4.0 (uso não comercial), mas o link legal de uma delas aponta para o texto da CC BY 4.0. Conferir o texto antes de depender dele.

Pontos fortes: dados reais, duas vistas, divisões de teste padronizadas, formato igual ao do modelo.

Ressalvas (inferência minha, a confirmar olhando os dados):
- Captura controlada em pose A; fotos de usuários variam muito mais.
- Só silhuetas: não serve para um modelo que olhe a foto colorida.
- Diversidade de corpos, idades e etnias precisa ser checada antes de prometer precisão para todos.
- Erro do rótulo (medida sobre malha) limita o erro mínimo atingível.

## Estado da arte (o que encontrei)

- **CVPR 2025, "A Focused Human Body Model for Accurate Anthropometric Measurements Extraction":** reconstrói a malha SMPL com um backbone SMPLer-X congelado e depois estima as medidas na malha. Publica também um benchmark multimodal (profundidade, nuvem de pontos, malha e medidas).
- **ICCV 2025, MeasureXpert:** extrai medidas de dois scans parciais (frente e costas). Usa scans 3D, não fotos comuns.
- **Revisão de 2025 (MDPI Journal of Imaging):** mapeia o campo e inclui, como linha de base, uma regressão linear que prevê medidas só com altura e peso.
- Trabalhos anteriores com duas vistas relatam melhora em relação a uma só.
- Não encontrei resultados de 2026 nem benchmark público específico para fotos de consumidor. Uma busca mais específica pode achar algo mais novo.

Leitura (opinião): para este projeto, o que vale copiar da literatura é (1) a linha de base altura+peso, (2) uso de **dados sintéticos de corpos paramétricos** e (3) avaliação por medida. Reconstrução de malha a partir de foto colorida é um projeto à parte.

## Caminhos possíveis

| Caminho | O que é | Prós | Contras |
|---|---|---|---|
| **A. Regressão direta melhorada (recomendado)** | Mesmo desenho, com recorte da silhueta, normalização, gênero, backbone descongelado e augmentation | Poucas mudanças, treina na T4 do Kaggle, serve em CPU | Teto limitado pelo dataset |
| **B. Backbone mais forte** | EfficientNet, ResNet ou ConvNeXt no lugar do MNASNet | Fácil de testar depois do A | Ganho incerto com silhuetas |
| **C. Pré-treino sintético** | Gerar silhuetas e medidas a partir de um modelo de corpo paramétrico e ajustar fino no BodyM | Dados ilimitados; é a ideia central do artigo do BodyM | Exige gerar e renderizar corpos; cuidado com licença |
| **D. Duas etapas via malha** | Foto para parâmetros de corpo (SMPL-X) para medidas | Mais próximo da pesquisa recente | Pesado, licença restritiva, projeto grande |

## Licenças que afetam a publicação

- **BodyM:** não comercial. Para um site gratuito, pessoal ou de portfólio isso tende a ser compatível. Para monetizar, o modelo treinado no BodyM pode ser problema.
- **SMPL / SMPL-X:** licença não comercial por padrão. Uso comercial exige licença paga da Meshcapade, e a licença de pesquisa proíbe treinar métodos para fins comerciais.
- **Anny (NAVER LABS Europe):** modelo paramétrico sob Apache 2.0, "livre para usar", construído a partir de conhecimento antropométrico e calibrado com estatísticas da OMS. Atenção: a topologia "smplx" que ele oferece é só não comercial; usar as partes Apache. Candidato para gerar dados sintéticos sem a restrição do SMPL (a confirmar tecnicamente).
- **NOMO3D (BODY-fit/BODY-rgb):** poucos sujeitos (centenas), uso científico, sem redistribuição; comercial exige contato com a NOMO. **CAESAR:** licenciado.

Decisão pendente do autor: o site será **gratuito/não comercial** ou terá **receita**? Isso define quais dados e modelos de corpo podem entrar. Registrar a resposta em [12-progress.md](12-progress.md).

## Plano de experimentos (Fase 1 e 2 do [11-roadmap.md](11-roadmap.md))

1. Baixar o BodyM (S3, sem conta) e conferir tamanho, distribuição de altura/peso/gênero e a licença.
2. **Linha de base 1:** regressão linear só com altura e peso. Se o modelo com imagens não superar isso por boa margem, as imagens não estão ajudando.
3. **Linha de base 2:** o `bmnet.pth` atual medido nos Test Sets A e B (erro médio absoluto em cm por medida).
4. Experimentos do caminho A, um de cada vez: recorte e proporção, normalização, gênero, descongelar, augmentation, perda L1/Huber.
5. Só então testar B e C, se houver margem a ganhar.
6. Validar com fotos reais e fita métrica (com consentimento), porque o teste do dataset não mede o domínio de produção.

## Fontes

- [BodyM Dataset (AWS Open Data)](https://registry.opendata.aws/bodym/)
- [Human Body Measurement Estimation with Adversarial Augmentation (arXiv 2210.05667)](https://arxiv.org/pdf/2210.05667)
- [A Focused Human Body Model for Accurate Anthropometric Measurements Extraction (CVPR 2025)](https://openaccess.thecvf.com/content/CVPR2025/papers/Chen_A_Focused_Human_Body_Model_for_Accurate_Anthropometric_Measurements_Extraction_CVPR_2025_paper.pdf)
- [MeasureXpert (ICCV 2025)](https://openaccess.thecvf.com/content/ICCV2025/papers/Zhao_MeasureXpert_Automatic_Anthropometric_Measurement_Extraction_from_Two_Unregistered_Partial_Posed_ICCV_2025_paper.pdf)
- [Inferring Body Measurements from 2D Images: A Comprehensive Review (MDPI J. Imaging, 2025)](https://www.mdpi.com/2313-433X/11/6/205)
- [Anny body model (NAVER LABS Europe)](https://europe.naverlabs.com/blog/anny-a-free-to-use-3d-human-parametric-model-for-all-ages/) e [pacote `anny` no PyPI](https://pypi.org/project/anny/)
- [Licença do SMPL](https://smpl.is.tue.mpg.de/license.html) e [modelos de corpo Meshcapade](https://meshcapade.com/assets/body-models)
- [Silhouette Body Measurement Benchmarks (ICPR 2020)](https://www.micc.unifi.it/icpr2020/wp-content/uploads/demos/s3.4-paper.pdf) e [NOMO3D BODY-fit/BODY-rgb](https://researchportal.tuni.fi/fi/datasets/body-fit-and-body-rgb-nomo-3d-4k-scans/)
