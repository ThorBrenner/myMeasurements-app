# Frontend

`Frontend/`: React 18 + TypeScript + Vite (plugin SWC), Tailwind CSS, componentes shadcn/ui (Radix), `react-router-dom`, `sonner` para toasts. O projeto nasceu de um template Lovable (`lovable-tagger` no Vite).

## Rotas (`src/App.tsx`)

| Rota | Página | Função |
|---|---|---|
| `/` | `Index` | Landing page |
| `/login`, `/register` | `Login`, `Register` | Autenticação |
| `/upload` | `Upload` | Formulário de fotos (`PhotoUploadForm`) |
| `/dashboard` | `Dashboard` | Resultado da última análise (recebe `measurement` via `location.state`) |
| `/history` | `History` | Histórico (`MeasurementHistory`) |
| `/profile` | `Profile` | Dados e resumo do usuário |
| `/privacy` | `Privacy` | Política de privacidade |
| `*` | `NotFound` | 404 |

## Estado e autenticação

- `AuthContext` (`src/components/AuthContext.tsx`) expõe `user`, `isAuthenticated`, `login`, `register`, `logout`, `deleteAccount`, `grantPhotoConsent`, `withdrawPhotoConsent`, `isLoading`.
- Token e usuário ficam em `localStorage` (`token`, `user`).
- `@tanstack/react-query` está configurado, mas as chamadas usam `fetch` direto em `useEffect`.

## Chamadas à API

Todas passam por `apiRequest` em `src/lib/api.ts`: base `VITE_API_URL` (padrão `http://localhost:8001`), token, erros (`ApiError`, com a mensagem da API) e encerramento da sessão quando o token deixa de ser aceito (401). Modelo de variáveis em `Frontend/.env.example`.

O proxy `/api` e o host de HMR que apontavam para uma VM temporária (`manusvm.computer`) foram removidos do `vite.config.ts`.

## Componentes principais

- `PhotoUploadForm`: coleta gênero, idade, altura, peso e as duas fotos; valida no cliente; envia para `/measurements/upload-photos`.
- `/dashboard`: "Share" gera um PNG (`lib/shareImage.ts`) e abre o compartilhamento do sistema, ou baixa o arquivo; "Export" baixa um `.xlsx` (`lib/spreadsheet.ts`, biblioteca `write-excel-file`, carregada sob demanda). Os dois ficam desabilitados sem dados e rodam só no navegador. A lista de medidas e rótulos fica em `lib/measurements.ts`.
- `PhotoGuide` e `PhotoPreview`: orientação de captura (baseada na seção 4 do [doc 15](15-protocolo-validacao-fotos-reais.md)) e miniatura das fotos. O consentimento (`lib/consent.ts`) aparece no formulário até ser aceito.
- `DeleteAccountDialog`: em `/profile`; pede a senha e chama `DELETE /auth/me`.
- `MeasurementDisplay`: mostra as medidas de uma análise.
- `MeasurementHistory`: lista e compara medições ao longo do tempo.
- `BodyViewer3D`: em `/dashboard`, manequim 3D da análise (three.js, carregado sob demanda), com rotação, zoom, vistas fixas e destaque de cada medida (pela lista ou clicando no corpo). A geometria fica em `lib/mannequin.ts`, sem dependência de renderização:
  - cada circunferência vira uma seção elíptica com exatamente aquele perímetro; os comprimentos definem as distâncias;
  - **aproximações fixas** (não medidas): cabeça, pescoço, mãos, pés, profundidade de cada seção, altura de peito, cintura, quadril, joelho e articulações, e a abertura dos braços;
  - se perna + ombro-virilha não deixarem espaço para a cabeça, o tronco é desenhado mais curto e a tela avisa.
- `components/ui/*`: componentes shadcn/ui gerados; não editar à mão sem necessidade.

## Desenvolvimento

Porta de dev: **8080** (`strictPort`). Scripts: `dev`, `build`, `lint`, `preview`, `test` (executor do Node sobre `tests/`, hoje só a geometria do manequim), `format`, `format:check` (Prettier; ignora `src/components/ui`). O ESLint inclui `eslint-plugin-tsdoc` (aviso de sintaxe TSDoc). O README fala em Bun (`bun.lockb`), mas o `Dockerfile` usa npm e `package-lock.json`.

## Pontos de atenção

- Os `console.log` de depuração de `AuthContext` (que imprimiam o token JWT e dados do usuário) foram removidos.
- Lint: 0 erros e 8 avisos `react-refresh` em componentes gerados do shadcn. `npm ci` mostra aviso de engine com Node 18; usar Node 20, como o Dockerfile e o CI.
- O Prettier ainda não foi aplicado ao código existente (32 arquivos fora do padrão): ver [12-progress.md](12-progress.md).
- Textos da interface misturam inglês (formulário) e português. Definir i18n (PT-BR/EN) ao publicar.
