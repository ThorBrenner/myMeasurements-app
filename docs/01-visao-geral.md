# Visão geral

## Propósito

Aplicação web que estima **medidas corporais** a partir de duas fotos do usuário (frontal e lateral) mais altura e peso. As fotos são convertidas em silhuetas e um modelo (`ridge-v1`, sobre características de imagem do BMnet) estima 14 medidas. O usuário guarda o histórico e acompanha a evolução.

## Estado atual (2026-12-10)

- Projeto retomado após pausa. O fluxo ponta a ponta existe: cadastro/login, upload de fotos, predição, histórico, dashboard e perfil.
- O pacote `Mobile` foi removido do repositório (commit `e698508`).
- Os pesos de origem estão em `Backend/models/bmnet.pth`; a API usa os artefatos exportados `backbones.onnx` e `ridge_v1.npz`. **O código e os dados de treino não estão no repositório** (ver [07-ml-model.md](07-ml-model.md)).
- Há testes de backend, CI e migrations Alembic; o frontend não tem testes.
- A precisão com fotos reais **ainda não foi medida** (ver [15-protocolo-validacao-fotos-reais.md](15-protocolo-validacao-fotos-reais.md)).
- Ainda não está publicado: URLs, segredos e CORS estão configurados para desenvolvimento (ver [10-divida-tecnica.md](10-divida-tecnica.md)).

## Objetivos

Também faz parte do escopo um **modelo 3D do corpo** coerente com as medidas calculadas. Hoje é um manequim paramétrico (`BodyViewer3D`), não uma réplica da pessoa.

1. Melhorar a precisão das medidas (ajuste fino do modelo, pré-processamento consistente com o treino).
2. Publicar como site seguro, respeitando a LGPD.
3. Manter o projeto documentado e versionado conforme [13-versionamento-documentacao.md](13-versionamento-documentacao.md).

Detalhes das fases em [11-roadmap.md](11-roadmap.md).

## Fora de escopo (por ora)

- Aplicativo mobile nativo.
- Uso médico ou clínico. As medidas são **estimativas**.

## Glossário

| Termo | Significado |
|---|---|
| BMnet | Rede neural do projeto: dois backbones MNASNet (frontal e lateral) mais um MLP |
| Silhueta / máscara | Imagem binária do corpo (branco sobre preto) gerada após remover o fundo |
| rembg | Biblioteca usada para remover o fundo das fotos |
| 14 medidas | `ankle`, `arm-length`, `bicep`, `calf`, `chest`, `forearm`, `height`, `hip`, `leg-length`, `shoulder-breadth`, `shoulder-to-crotch`, `thigh`, `waist`, `wrist` |
| BodyM | Dataset público de silhuetas e medidas corporais que tem exatamente essas 14 colunas. **Hipótese** sobre a origem do treino, não confirmada |
