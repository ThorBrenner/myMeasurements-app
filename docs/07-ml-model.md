# Modelo de IA (BMnet)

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

`BMnet(pretrained=False)` constrói a rede sem baixar pesos ImageNet; é o que a API usa ao carregar o checkpoint. O padrão (`True`) continua valendo para treinar. Há um teste (`tests/test_model_contract.py`) que carrega o `bmnet.pth` real nessa arquitetura.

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
