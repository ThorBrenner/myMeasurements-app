# Modelo de IA

## Modelo em produção: `ridge-v1` (2026-12-09)

Em produção os backbones rodam em **ONNX** (`ml/export_onnx.py`, onnxruntime, CPU; a definição da rede está em `ml/bmnet.py`). Paridade com o PyTorch nas 1.684 fotos do Test A: diferença máxima de 4,5e-4 nas features e de 9,5e-4 cm nas medidas antes do arredondamento.

A API **não usa mais a cabeça do BMnet**. Ela usa os backbones congelados do `bmnet.pth` apenas para extrair 2.560 features (frontal + lateral) e aplica `linear(altura, peso[, gênero]) + resíduo ridge(features)` (`Backend/app/services/ridge_model.py`, artefato `Backend/models/ridge_v1.npz`, gerado por `ml/export_ridge.py`). Motivo: nos experimentos 1 a 3 foi o modelo mais robusto (ver abaixo), roda em CPU e é determinístico.

Pipeline: EXIF -> rembg -> máscara binária (`alpha > 127`) -> **recorte pela caixa da silhueta com preenchimento quadrado** -> 224x224 -> normalização ImageNet -> backbones -> ridge. O recorte e o tensor ficam em `Backend/app/services/silhouette.py`, que é cópia byte a byte de `ml/preprocess.py` (um teste falha se divergirem).

Variantes no mesmo artefato: com gênero (`male`/`female`) e só altura e peso (qualquer outro valor, como o `other` do formulário). Erro médio absoluto em cm, por foto, medido com a própria classe de inferência da API; modelo reajustado em todo o treino (alpha 1e4, escolhido por validação por pessoa):

| Variante | Test A | Test B |
|---|---|---|
| Com gênero | **1,30** | **1,50** |
| Só altura e peso | 1,34 | 1,56 |
| *`bmnet.pth` original* | *2,42* | *2,57* |

Verificação: as previsões da API coincidem com as do script de exportação (diferença 0,0 cm em 7 fotos x 14 medidas), e a rota `upload-photos` foi exercitada de ponta a ponta no Docker (login, upload, `rembg`, gravação).

**O que NÃO está validado (importante):**
- Os números acima são com **silhuetas do BodyM** (captura controlada, rótulos de scan 3D). **Nenhuma foto real de usuário foi testada**, nem com fita métrica. O erro real tende a ser maior.
- Na verificação ponta a ponta usei **fotos sintéticas** (corpo colorido gerado a partir de máscara do BodyM), só para exercitar a rota. Não medem precisão.
- A checagem de confiança da máscara (`MIN_MASK_CONFIDENCE = 0.6` em `image_service.py`) é uma heurística calibrada com apenas duas imagens (uma foto em branco, 0,34; uma figura sintética, 0,94). Pode rejeitar fotos reais boas ou aceitar fotos ruins.
- Depende de uma pessoa, em pé, de corpo inteiro, fundo simples, e das duas vistas (frontal e lateral). Roupas largas, poses diferentes e vários corpos não foram avaliados.
- O artefato deriva do BodyM (uso **não comercial**) e não está no git.

Para regerar o artefato: `python ml/export_ridge.py` a partir de `ml/` (usa `ml/data/` e `Backend/models/bmnet.pth`).

Para medir com fotos reais e fita métrica: [15-protocolo-validacao-fotos-reais.md](15-protocolo-validacao-fotos-reais.md) e `ml/eval_real.py`.

---

# BMnet original (referência histórico-técnica)

O texto abaixo descreve o BMnet como foi recebido; a API deixou de usar a sua cabeça e o pipeline de pré-processamento descrito aqui (substituídos como acima).

## Arquitetura (`Backend/app/models/bmnet.py`)

- Dois backbones **MNASNet 1.0** inicializados com pesos ImageNet (`MNASNet1_0_Weights.DEFAULT`): um para a imagem frontal, outro para a lateral. **Ambos congelados** (`requires_grad=False`), com o classificador original removido (saída de 1280 features cada).
- Entrada: `(front [B,3,224,224], side [B,3,224,224], height_weight [B,2])`.
- Cabeça: concatena 1280 + 1280 + 2 = 2562 valores e passa por `Linear(2562,512)`, ReLU, Dropout 0.5, `Linear(512,256)`, ReLU, Dropout 0.5, `Linear(256,14)`.
- Saída: 14 medidas em centímetros, na ordem:
  `ankle, arm-length, bicep, calf, chest, forearm, height, hip, leg-length, shoulder-breadth, shoulder-to-crotch, thigh, waist, wrist`.
- Checkpoint `Backend/models/bmnet.pth`: `state_dict` com 630 tensores, 31 MB. Treinado fora deste repositório.

Como só a cabeça aprende, o "ajuste fino" atual equivale a treinar um regressor sobre features ImageNet de silhuetas.

## Pipeline de inferência

1. `Image.open` e conversão para RGB.
2. `rembg.remove` (remoção de fundo).
3. Silhueta: pixel com `alpha > 0` vira branco, o resto preto.
4. `Resize((224,224))`, `ToTensor`, normalização ImageNet.
5. `BMnet` em modo `eval`, CPU ou CUDA.
6. Pós-processamento (ver [03-backend.md](03-backend.md)).

## Limitações conhecidas

Detalhadas em [10-divida-tecnica.md](10-divida-tecnica.md). As que mais afetam a precisão:

- Redimensionamento direto para 224x224 distorce a proporção; falta recorte pela caixa da silhueta.
- Limiar `alpha > 0` engorda a silhueta com pixels semitransparentes; `_enhance_mask` existe mas nunca é chamada.
- Sem `exif_transpose`: fotos de celular podem entrar giradas.
- Altura e peso entram sem normalização; gênero e idade não entram.
- A troca peito/cintura no pós-processamento esconde erros do modelo.
- Distância entre o domínio do treino (captura controlada) e fotos reais de usuários.

## O que falta para reproduzir o treino

Não há no repositório: notebook ou script de treino, dataset, divisão treino/validação/teste, métricas (erro médio absoluto por medida) nem hiperparâmetros. **Precisa ser recuperado ou refeito** antes de qualquer melhoria ser medida.

Hipótese sobre a origem: o conjunto de 14 medidas coincide com o dataset público BodyM (silhuetas frontal e lateral). Confirmar a origem e a **licença** (uso comercial) antes de publicar.

Pesquisa sobre alternativas de modelo, datasets e licenças: [14-modelo-datasets-estado-da-arte.md](14-modelo-datasets-estado-da-arte.md).

`BMnet(pretrained=False)` constrói a rede sem baixar pesos ImageNet; é o que a exportação ONNX usa ao carregar o checkpoint. O padrão (`True`) continua valendo para treinar. Há um teste (`tests/test_model_contract.py`) que carrega o `bmnet.pth` real nessa arquitetura.

## Linha de base da Fase 1 (2026-12-09)

Dados: BodyM, divisões oficiais (treino 2.018 pessoas; Test A 87 pessoas e 1.684 fotos; Test B 400 pessoas e 1.160 fotos). As 14 colunas do dataset coincidem, na mesma ordem, com as saídas do BMnet. Métrica: erro absoluto médio (MAE) em cm, **por foto**. A "Média do treino" prevê sempre a média do treino (calculada por pessoa). A "Reg. alt+peso" é uma regressão linear ajustada no treino, só com altura e peso, sem imagens. O "BMnet" é o `bmnet.pth` atual, com o mesmo pré-processamento e pós-processamento da API.

| Medida | Média do treino A | Reg. alt+peso A | BMnet A | Média do treino B | Reg. alt+peso B | BMnet B |
|---|---|---|---|---|---|---|
| ankle | 1.43 | 0.87 | 0.95 | 1.54 | 0.87 | 0.91 |
| arm-length | 2.49 | 1.10 | 1.53 | 2.58 | 1.16 | 1.55 |
| bicep | 3.10 | 1.18 | 1.65 | 3.72 | 1.32 | 1.81 |
| calf | 2.45 | 1.46 | 1.83 | 2.89 | 1.54 | 1.83 |
| chest | 8.07 | 3.08 | 4.89 | 10.77 | 3.42 | 5.13 |
| forearm | 2.05 | 0.97 | 1.18 | 2.53 | 0.96 | 1.18 |
| height | 6.85 | 0.98 | 3.68 | 7.73 | 1.53 | 3.80 |
| hip | 7.01 | 2.52 | 4.01 | 8.35 | 2.77 | 5.17 |
| leg-length | 3.82 | 1.91 | 2.65 | 4.01 | 1.75 | 2.49 |
| shoulder-breadth | 2.11 | 1.17 | 1.23 | 2.66 | 1.22 | 1.27 |
| shoulder-to-crotch | 3.74 | 1.42 | 2.11 | 4.29 | 1.52 | 1.97 |
| thigh | 4.05 | 2.01 | 2.74 | 4.94 | 2.03 | 2.98 |
| waist | 9.63 | 3.38 | 4.64 | 12.00 | 3.61 | 5.07 |
| wrist | 1.02 | 0.60 | 0.82 | 1.30 | 0.61 | 0.88 |
| **média** | 4.13 | 1.62 | 2.42 | 4.95 | 1.74 | 2.57 |

Leitura:
- **O modelo atual perde para a regressão linear sem imagens** (média 2,42 contra 1,62 cm no Test A; 2,57 contra 1,74 cm no Test B). Ele só ganha da média do treino.
- A altura, que é entrada, sai com erro de 3,7 a 3,8 cm; a regressão acerta com 1,0 a 1,5 cm. Isso é compatível com a falta de normalização das entradas (ver Problemas conhecidos), mas ainda é uma hipótese.
- O pós-processamento da API quase não muda o erro (o override de altura e a troca peito/cintura raramente disparam).
- Trocar as vistas (frontal por lateral) piora a média (2,72 e 2,76 cm), o que sustenta a suposição de que `mask` é a vista frontal e `mask_left` a lateral.
- Adicionar gênero à regressão linear melhora para 1,46 cm (Test A) e 1,64 cm (Test B), por pessoa. O BMnet atual não recebe gênero.

Limites desta medição: o treino original do `bmnet.pth` é desconhecido, então não sabemos se ele viu o BodyM; o rótulo vem de malha 3D, não de fita métrica; fotos reais de usuários podem ter erro maior; as fotos de uma mesma pessoa não são independentes. Os números do BMnet e da regressão por foto são comparáveis entre si, mas não com a coluna "Média do treino", que é por pessoa.

Reproduzir (dados em `ml/data/`, fora do git; baixados do bucket público `s3://amazon-bodym`, via HTTPS):

```
python ml/baseline_hw.py      # regressão linear e média do treino
python ml/eval_bmnet.py       # bmnet.pth + regressão por foto
```

## Experimento 1: normalização (2026-12-09)

`ml/train_head.py`. O backbone é congelado, então calculei as features uma vez (com os pesos do `bmnet.pth`) e treinei só a cabeça, a mesma do BMnet (MSE, Adam 1e-3, até 80 épocas). Validação por pessoa (10% do treino) para escolher a época; testes A e B só para relatar. Média de 3 sementes, MAE médio em cm por foto:

| Variante | Test A | Test B | Altura (A / B) |
|---|---|---|---|
| Nada normalizado (como o modelo atual) | 2,10 ± 0,04 | 2,30 ± 0,04 | 3,07 / 3,49 |
| Altura e peso padronizados | 2,46 ± 0,03 | 2,72 ± 0,01 | 4,55 / 5,08 |
| Entradas e alvos padronizados | **2,01 ± 0,07** | **2,17 ± 0,06** | 2,58 / 3,03 |
| *Referência: regressão linear só com altura e peso* | *1,62* | *1,74* | *0,98 / 1,53* |

Leitura:
- Retreinar a cabeça sem mudar nada dá 2,10 e 2,30 cm, ligeiramente melhor que o `bmnet.pth` (2,42 e 2,57), então o pipeline reproduz o nível do modelo atual.
- Padronizar só as entradas **piora** (2,46 e 2,72). Padronizar entradas e alvos melhora pouco (2,01 e 2,17).
- **A hipótese de que a falta de normalização explica o erro de altura estava incompleta:** mesmo normalizado, o erro de altura fica em 2,6 a 3,0 cm, contra 1,0 a 1,5 da regressão linear.
- Com alvos padronizados o melhor ponto de validação ocorre nas épocas 4 a 14, e o erro de validação sobe depois: a cabeça sobreajusta rápido nas 2.560 features de imagem (2.018 pessoas).
- Nenhuma variante chega perto da regressão linear (1,62 e 1,74). As features de imagem congeladas do ImageNet, com esta cabeça, parecem prejudicar mais do que ajudar.

Próximo experimento sugerido: modelar o **resíduo** sobre a regressão linear de altura, peso (e gênero), de modo que as imagens só corrijam o que altura e peso não explicam, com regularização forte nas features de imagem.

## Experimento 2: resíduo sobre a regressão linear (2026-12-09)

`ml/train_residual.py`. O alvo passa a ser `y - linear(altura, peso[, gênero])`; as features de imagem (backbone congelado) só precisam explicar o que altura e peso não explicam. Dois corretores: ridge (forma fechada) e uma cabeça MLP com a última camada zerada (começa exatamente na linha de base). Alpha do ridge e época do MLP escolhidos na validação por pessoa; testes A e B só relatam. MAE médio em cm por foto, 3 sementes:

| Modelo | Test A | Test B |
|---|---|---|
| Regressão linear (altura, peso) | 1,62 | 1,74 |
| + resíduo por imagem, ridge | **1,35** | **1,58** |
| + resíduo por imagem, MLP | 1,36 | 1,58 |
| Regressão linear (altura, peso, gênero) | 1,46 | 1,62 |
| + resíduo por imagem, ridge | **1,31** | **1,52** |
| + resíduo por imagem, MLP | 1,31 | 1,53 |
| *`bmnet.pth` atual* | *2,42* | *2,57* |

Por medida (ridge, sem gênero, Test A / Test B): cintura 3,25→2,52 / 3,57→3,19; quadril 2,53→1,99 / 2,75→2,46; peito 3,18→2,76 / 3,47→3,09; largura dos ombros 1,17→0,82 / 1,23→1,00. Melhora em todas as 14 medidas.

Leitura:
- **Pela primeira vez as imagens ajudam:** ganho de 0,27 cm (Test A) e 0,16 cm (Test B) sobre altura e peso. O ganho é real, mas **modesto**: a maior parte do desempenho vem de altura e peso.
- Ridge e MLP empatam, e o MLP escolhe épocas baixas (12 a 22): com estas features congeladas, a informação extra é pouca e linear.
- Gênero ajuda cerca de 0,05 a 0,15 cm. O modelo atual não recebe gênero; a API e o formulário precisariam pedir.
- Os erros que mais pesam continuam sendo cintura, quadril e peito (2,5 a 3,2 cm), exatamente as medidas que mais interessam ao usuário.
- A comparação com o `bmnet.pth` atual é ~1,0 cm a favor do residual no Test A, mas lembre que o BMnet nunca foi treinado com este protocolo.

Próximos passos candidatos: backbone descongelado com recorte e proporção corretos (as features do ImageNet foram feitas para fotos, não silhuetas), augmentation, perda L1.

## Experimento 3: fine-tuning no Kaggle (executado em 2026-12-09)

Notebook: `ml/kaggle/bodym_finetune.ipynb`, **gerado** por `ml/kaggle/build_notebook.py` a partir de `ml/baseline_hw.py`, `ml/preprocess.py` e `ml/train_finetune.py` (rode o gerador de novo depois de editar esses scripts). Precisa de acelerador GPU e Internet ligada na sessão; baixa o BodyM do bucket público e os pesos ImageNet.

O que muda em relação ao experimento 2: recorte da silhueta pela caixa com preenchimento quadrado (`ml/preprocess.py`, que a API deverá reutilizar), backbones ImageNet treinados em vez de congelados (lr 1e-4; cabeça 1e-3, OneCycle, AdamW, perda L1), augmentation na GPU (rotação ±5°, escala ±8%, deslocamento ±4%, erosão/dilatação de ~1 px para imitar defeitos do rembg), resíduo sobre a regressão linear mantido. Quatro rodadas (25 épocas cada), mesma divisão por pessoa:

| Rodada | Backbone | Augmentation | Gênero |
|---|---|---|---|
| `A_frozen_crop` | congelado | não | não |
| `B_unfrozen` | treinado | não | não |
| `C_unfrozen_aug` | treinado | sim | não |
| `D_unfrozen_aug_gender` | treinado | sim | sim |

`A` é conferência: deve ficar perto do experimento 2 (1,35 e 1,58 cm).

Resultados (uma semente, 25 épocas, MAE médio em cm por foto; época e validação escolhidas por pessoa no treino):

| Rodada | Melhor época | Validação | Test A | Test B |
|---|---|---|---|---|
| `A_frozen_crop` | 22 | 1,365 | 1,344 | 1,551 |
| `B_unfrozen` | 3 | 1,589 | 1,529 | 1,723 |
| `C_unfrozen_aug` | 1 | 1,594 | 1,609 | 1,726 |
| `D_unfrozen_aug_gender` | 25 | 1,317 | **1,223** | 1,561 |
| *Exp. 2, ridge, altura+peso* | | | *1,35* | *1,58* |
| *Exp. 2, ridge, +gênero* | | | *1,31* | *1,52* |
| *Regressão linear (altura, peso)* | | | *1,62* | *1,74* |

Leitura:
- **A conferência passou:** `A` ficou em 1,34 e 1,55, igual ao experimento 2. O recorte da silhueta, sozinho, quase não muda o erro (ganho de 0,03 no Test B).
- **Treinar o backbone sem gênero piora (`B`, `C`).** A validação começa em 1,59 (cabeça ainda zerada, ou seja, a regressão linear) e **sobe** para 2,2 a 2,3 em `B` enquanto a perda de treino cai de 0,77 para 0,41: sobreajuste claro com 2.018 pessoas. A augmentation (`C`) atrasa o problema, mas a melhor época continua sendo a 1 (nada aprendido). O melhor de `B` e `C` é, na prática, a regressão linear.
- **`D` (gênero + augmentation + backbone treinado) é o único que melhora:** 1,22 no Test A (melhor número até agora; exp. 2 com gênero: 1,31), principalmente em peito (2,31 contra 2,75) e cintura (1,98 contra 2,50). **Mas no Test B fica em 1,56, pior que o ridge com gênero (1,52)**, com ankle, calf e leg-length piores.
- **Ressalvas importantes sobre `D`:** é uma única semente; a curva de validação é irregular (1,45 → 1,81 na época 8 → 1,32 na 25) e a melhor época é a última (a taxa de aprendizado só decai no fim do ciclo, então o ganho final pode ser efeito do agendador e não de aprendizado estável). `C` e `D` diferem só no gênero, mas se comportam de forma muito diferente, o que sugere alta variância. **Não há evidência suficiente de que `D` supere o ridge sobre features congeladas.**
- Conclusão provisória: o modelo mais robusto até aqui continua sendo **features congeladas + resíduo ridge + gênero** (1,31 e 1,52 cm; determinístico, treina em segundos na CPU). Fine-tuning ainda não se pagou.

Rodadas sugeridas se quiser insistir no fine-tuning: `D` com 3 sementes e 40 épocas; controles "congelado + gênero" e "treinado + gênero sem augmentation" (para saber o que causa o ganho do `D`); taxa do backbone menor (3e-5).

## Plano de treino (Kaggle)

O modelo é pequeno e treina em uma GPU T4 gratuita. Plano:

1. Criar `ml/` com script de treino e avaliação reproduzíveis e salvar métricas por medida.
2. Extrair o pré-processamento para um módulo único, importado pelo treino e pela API.
3. Normalizar alvos e entradas; incluir gênero.
4. Descongelar o backbone gradualmente com learning rate baixo; augmentation que simule defeitos do rembg.
5. Comparar backbones (ex.: EfficientNet-B0, ResNet) e perdas (L1/Huber).
6. Validar com fotos reais, com medidas de fita métrica e consentimento.
7. Exportar para ONNX para servir em CPU.

Pesos e dados de treino **não** vão para o git (ver [13-versionamento-documentacao.md](13-versionamento-documentacao.md)).
