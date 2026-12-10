# Protocolo de validação com fotos reais e fita métrica

**Estado:** proposta de protocolo, 2026-12-09. Nenhuma coleta foi feita. O script de avaliação (`ml/eval_real.py`) foi testado apenas com dados **sintéticos**, só para validar a mecânica.

## 1. Para que serve

Os números do modelo (1,30 e 1,50 cm no BodyM, ver [07-ml-model.md](07-ml-model.md)) vêm de silhuetas de captura controlada com rótulos de scan 3D. **Não dizem quanto o produto erra para um usuário de verdade.** Este protocolo mede isso com fotos de celular e fita métrica, e responde quatro perguntas:

1. Qual o erro (em cm) por medida com fotos reais?
2. Esse erro é **viés** (deslocamento sistemático, que pode vir de definição diferente da medida) ou **dispersão** (ruído)?
3. **As fotos ajudam?** Ou altura, peso e gênero já explicam tanto quanto?
4. A checagem automática "tem uma pessoa na foto" rejeita fotos boas ou aceita ruins?

Também serve de dado próprio para treino futuro sem a restrição de licença do BodyM, **desde que o consentimento (seção 8) já preveja esse uso**.

## 2. Antes de coletar: decida os critérios

Defina por escrito, **antes** de ver os resultados, o que conta como suficiente. Sugestões (ajuste conforme o que você pretende prometer ao usuário):

- As fotos ajudam: o intervalo de 95% da diferença para o modelo linear (`photos change the error by`) fica **abaixo de zero**.
- Peito, cintura e quadril: pelo menos 80% das capturas com erro menor que 3 cm (coluna `<3cm`).
- Viés por medida de até 1 cm. Acima disso, investigue a definição da medida antes de culpar o modelo.
- Rejeição pela checagem de pessoa: no máximo 10% das capturas.

## 3. Amostra

- **Piloto:** 5 pessoas, só para testar o protocolo, a planilha e o script. Corrija o que der errado antes da coleta principal.
- **Meta:** pelo menos **30 pessoas**, com no mínimo 10 de cada gênero (o modelo tem uma variante por gênero), variando altura, peso, idade (18 ou mais) e tipo de corpo. Só amigos magros e jovens dá um resultado otimista.
- **Quanto mais pessoas, mais estreito o intervalo de confiança.** O script calcula o intervalo real; com poucas pessoas ele será largo e isso é informação, não defeito.
- A amostra é de pessoas, não de fotos: várias fotos da mesma pessoa não são independentes. O script já agrega por pessoa.
- **Somente maiores de 18 anos.**

Condições a registrar em `captures.csv` (coluna `clothing`): `tight` (roupa justa: bermuda ou legging e camiseta justa ou tronco nu, o que a pessoa aceitar) e `normal` (roupa do dia a dia). Faça a `tight` em todos; a `normal` em quem topar, para medir a perda de precisão no uso real.

## 4. Captura das fotos

Duas fotos por captura, **frontal** e **lateral**, com o mesmo celular e a mesma posição da câmera.

| Item | Como |
|---|---|
| Câmera | Lente principal (1x), sem zoom, sem modo retrato, sem filtros. Celular **em pé** (retrato), fixo em tripé ou apoiado |
| Altura da câmera | Na altura do quadril/umbigo da pessoa, câmera nivelada (sem inclinar) |
| Distância | 2,5 a 3 m. A pessoa inteira, da cabeça aos pés, com margem de ~10% em cima e embaixo |
| Fundo | Parede lisa e clara, sem móveis nem outras pessoas no quadro |
| Luz | Uniforme, sem contraluz e sem sombra forte |
| Pose frontal | Em pé, ereta, pés na largura do quadril, braços levemente afastados do corpo (20° a 30°), olhando para a frente, respiração normal |
| Pose lateral | Virada 90°, **lado esquerdo voltado para a câmera** (suposição: o BodyM usa a vista `mask_left`; confirmar), braços relaxados ao lado, sem curvar |
| Cabelo e acessórios | Cabelo preso se cobrir pescoço ou ombros; sem chapéu, mochila ou casaco aberto |
| Arquivos | Originais, sem edição, com orientação EXIF. Nome: `P01_front.jpg`, `P01_side.jpg` (e `P01_front_n.jpg` etc. para a condição `normal`) |

Tire 2 a 3 tentativas e fique com a melhor, **sem escolher pela estimativa do modelo**: escolha só pelo enquadramento e pela pose.

## 5. Medidas com fita

Use fita flexível e inelástica, pessoa em pé, relaxada, fita paralela ao chão e justa sem apertar, leitura ao fim de uma expiração normal. **Meça cada medida duas vezes** (colunas `_1` e `_2`), de preferência por duas pessoas ou em momentos diferentes. A diferença entre as duas leituras dá o **ruído da própria fita** (coluna `tape TEM` do relatório): erro do modelo menor que isso não é distinguível de ruído.

Altura: sem sapatos, encostado na parede, em cm. Peso: balança, roupa leve, em kg.

As definições abaixo são **propostas**. **Não confirmei como o BodyM define cada medida** (os rótulos vêm de malhas 3D); as marcadas com ⚠ são as mais ambíguas. Por isso o relatório separa viés de dispersão: um viés constante numa medida costuma indicar definição diferente, não erro do modelo. Vale ler a descrição das medidas no artigo do BodyM antes da coleta principal e ajustar esta tabela.

| Medida (coluna) | Como medir |
|---|---|
| `height` | Altura total, cabeça a pé |
| `chest` | Circunferência na parte mais larga do tórax, na altura dos mamilos, braços relaxados |
| `waist` | Circunferência na parte mais estreita do tronco, entre costelas e quadril (cintura natural) ⚠ |
| `hip` | Circunferência na parte mais larga do quadril/glúteos |
| `thigh` | Circunferência da parte mais larga da coxa, logo abaixo da dobra do glúteo ⚠ |
| `calf` | Circunferência da parte mais larga da panturrilha |
| `ankle` | Circunferência da parte mais fina, logo acima dos maléolos |
| `bicep` | Circunferência do meio do braço (entre o ombro e o cotovelo), braço relaxado |
| `forearm` | Circunferência da parte mais larga do antebraço, braço relaxado |
| `wrist` | Circunferência do punho, logo acima do osso saliente (estiloide) |
| `shoulder_breadth` | Distância em linha reta entre os dois pontos do ombro (acrômios), nas costas |
| `arm_length` | Do ponto do ombro (acrômio) ao osso do punho, braço estendido ao lado |
| `leg_length` | Parte interna da perna, do períneo ao chão, sem sapatos ⚠ |
| `shoulder_to_crotch` | Do ponto do ombro até o períneo, em linha vertical ⚠ |

## 6. Registrar os dados

Tudo em `ml/data/real/` (pasta **ignorada pelo git**; **nunca** commitar fotos ou dados de pessoas, ver [13-versionamento-documentacao.md](13-versionamento-documentacao.md)). Para criar o esqueleto:

```powershell
cd ml
..\Backend\.venv\Scripts\python.exe eval_real.py --init
```

Isso cria `participants.csv`, `captures.csv` e a pasta `photos/`.

- `participants.csv`: uma linha por pessoa. `participant_id` pseudônimo (`P01`, `P02`; **sem nome real**), `gender` (`male`, `female` ou `other`), `height_cm`, `weight_kg`, `age` (opcional) e as 28 colunas `<medida>_1` e `<medida>_2` (a `_2` pode ficar vazia). Use ponto ou vírgula decimal; o Excel em português, que salva CSV com `;`, também funciona (o script detecta o separador). Medida não tomada fica em branco.
- `captures.csv`: uma linha por par de fotos. `capture_id` único (`P01-a`), `participant_id`, `clothing` (`tight` ou `normal`), nomes dos arquivos `front` e `side` (dentro de `photos/`) e `notes` (livre).
- Copie as fotos para `ml/data/real/photos/`.

O script valida tudo antes de rodar e lista os problemas (id repetido, foto ausente, altura fora de 100 a 250 cm, etc.).

## 7. Rodar a avaliação

```powershell
cd ml
..\Backend\.venv\Scripts\python.exe eval_real.py
```

Usa o **mesmo código da API** (EXIF, remoção de fundo, máscara, recorte, backbones, ridge). Na primeira vez o `rembg` baixa seu modelo (cerca de 170 MB). Saídas em `ml/runs/`: `real_eval_predictions.csv` (por captura e medida), `real_eval_captures.csv` (confiança da máscara e status) e `real_eval_summary.json`.

Como ler o relatório:

- **MAE, bias, sd, `<2cm`, `<3cm`:** erro absoluto médio, viés (previsto menos fita; positivo = o modelo superestima), dispersão e proporção de capturas dentro de 2 e 3 cm, por medida.
- **`lin MAE`:** erro do modelo linear (altura, peso, gênero) sozinho. É o ponto de comparação: se `MAE` não for menor que `lin MAE`, as fotos não estão ajudando.
- **`tape TEM`:** ruído da fita, calculado das duas leituras.
- **`BodyM B`:** erro do mesmo modelo no Test B do BodyM, para ver a queda de desempenho no mundo real.
- **OVERALL:** erro médio **sem a altura** (a altura prevista é praticamente a que você informou) com intervalo de confiança de 95% reamostrando **pessoas**, e a diferença para o modelo linear com seu intervalo.
- **Por roupa e por gênero:** mostra onde o erro piora.

Opções úteis:

- `--flip-side`: espelha a silhueta lateral. Se piorar muito ou melhorar, o lado da pose importa (a suposição da seção 4 precisa de ajuste).
- `--min-confidence 0.4`: refaz a conta com outro limiar da checagem de pessoa, sem refazer a segmentação (as máscaras ficam guardadas em `masks/` com a confiança de cada uma). Serve para calibrar o limiar de 0,6, hoje calibrado com apenas duas imagens.
- `--redo-masks`: segmenta de novo (use se mudar o modelo de fundo).

## 8. Consentimento, privacidade e LGPD

Imagens do corpo e medidas são dados pessoais e devem ser tratados com cautela (podem se aproximar de dados sensíveis). Esta seção é um roteiro prático, **não aconselhamento jurídico**: confirme com um profissional antes de coletar de terceiros ou de usar os dados para treino.

- **Termo de consentimento por escrito** antes de qualquer foto, com os itens do modelo abaixo.
- **Só maiores de 18 anos.** Participação voluntária, sem pressão nem contrapartida que force o aceite.
- **Minimização:** nome real não vai nas planilhas (só `P01`...). A lista que liga `P01` a uma pessoa fica separada, fora do repositório e de qualquer nuvem compartilhada.
- **Rostos:** o modelo só usa a silhueta. Depois de rodar o script uma vez, `masks/` guarda as silhuetas (sem rosto). **Você decide** apagar `photos/` e reutilizar as máscaras (o script não apaga nada). Mantenha as fotos originais somente se o consentimento previr esse uso (por exemplo, treino futuro).
- **Armazenamento:** disco do seu computador, idealmente criptografado, fora do git e fora de serviços de sincronização que você não controla. Não enviar as fotos a serviços externos.
- **Direitos:** a pessoa pode retirar o consentimento e pedir exclusão a qualquer momento; guarde como localizar e apagar tudo de um `participant_id`.
- **Prazo de guarda:** defina e escreva no termo (por exemplo, apagar as fotos originais após a análise).

### Modelo de termo (adapte e revise com um profissional)

> Eu, voluntário(a) maior de 18 anos, autorizo [seu nome/projeto] a fotografar meu corpo inteiro (frontal e lateral) e a registrar minhas medidas corporais (fita métrica, altura e peso) com a finalidade de **avaliar a precisão de um sistema de estimativa de medidas a partir de fotos**.
>
> Entendo que: (1) minha identidade será substituída por um código; (2) as fotos e medidas ficarão armazenadas em [local] e serão acessadas apenas por [quem]; (3) as fotos originais serão apagadas em [prazo] e as silhuetas, que não mostram o rosto, poderão ser mantidas [sim/não]; (4) os dados [poderão / não poderão] ser usados para treinar versões futuras do sistema; (5) a participação é voluntária e posso retirar o consentimento e pedir a exclusão dos meus dados a qualquer momento, pelo contato [contato]; (6) os resultados serão divulgados apenas de forma agregada.
>
> Data, nome e assinatura.

## 9. O que fazer com o resultado

| Resultado | Leitura | Próximo passo |
|---|---|---|
| Fotos ajudam e erros dentro dos critérios | O modelo serve para uso real nas condições do protocolo | Publicar com a faixa de erro medida; mostrar incerteza (±cm) ao usuário |
| Fotos ajudam, mas há **viés** estável em algumas medidas | Provável diferença de definição ou de domínio | Conferir as definições do BodyM; considerar uma pequena calibração com os dados reais (com cautela e validação cruzada por pessoa) |
| Fotos **não** ajudam (diferença não abaixo de zero) | O ganho do BodyM não se transfere para fotos reais | Prometer só o que altura, peso e gênero entregam, ou melhorar captura/segmentação; coletar mais dados próprios |
| Muitas capturas rejeitadas, ou aceitas sem pessoa | A checagem de pessoa precisa de novo limiar ou de outro método | Usar `--min-confidence` e `real_eval_captures.csv` para recalibrar |
| Erro alto só na condição `normal` | Roupa folgada atrapalha | Orientar o usuário na interface (roupa justa) |

## 10. Limites desta validação

- Medidas de fita têm erro próprio (veja o `tape TEM`) e diferem entre medidores; com um só medidor o viés dele entra no resultado.
- A definição das medidas pode diferir da do BodyM (seção 5).
- Amostra pequena ou pouco diversa não vale para toda a população; diga isso ao divulgar o número.
- A avaliação cobre as condições do protocolo (pessoa de corpo inteiro, fundo simples, duas vistas). Outras condições não estão cobertas.
