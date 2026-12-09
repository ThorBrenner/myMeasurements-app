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
