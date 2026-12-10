# Segurança e privacidade

## Dados sensíveis

O sistema processa **fotos do corpo inteiro** e medidas corporais. Para a LGPD, isso exige tratamento cuidadoso: finalidade clara, consentimento, minimização e direito de exclusão.

Estado atual:
- `upload-photos` não salva as fotos em disco nem no banco. Manter assim, ou documentar e proteger qualquer mudança.
- A coleta de fotos reais para validação (doc 15) tem consentimento, pseudônimos e armazenamento local próprios, fora do git (`ml/data/` é ignorado).
- A página `/privacy` descreve só o comportamento existente. Ao mudar coleta, retenção ou envio de dados, atualizar a página no mesmo commit. **Falta** o e-mail de contato (`CONTACT_EMAIL` em `Privacy.tsx`) e revisão por um profissional.
- Exclusão de conta e de todas as medidas: `DELETE /auth/me`, com senha, disponível em `/profile`.
- Os arquivos do upload podem passar por arquivo temporário do servidor (o Starlette grava em disco uploads acima de 1 MB) e são descartados ao fim da requisição.

- Consentimento antes do upload: registrado com versão e data, exigido pela API e revogável em `/profile`. O texto declara 18 anos ou mais e **ainda não passou por revisão jurídica**.

Requisitos ainda abertos para publicar: política de retenção definida, contato real e revisão jurídica.

## Segredos e configuração

| Item | Situação | Ação |
|---|---|---|
| `Backend/.env` | **Resolvido no índice**: removido do git e ignorado. **Continua no histórico** (commits `e2f526f`, `a5e5f34`) | Rotacionar a senha do banco que estava nele; considerar limpar o histórico antes de publicar o repositório |
| `SECRET_KEY` do JWT | **Resolvido**: vem do ambiente e é obrigatória | Gerar valor forte por ambiente. Tokens antigos (assinados com a chave literal) deixam de valer |
| Senha do Postgres | **Resolvido no compose**: vem do `.env` da raiz e o compose recusa iniciar sem ela. O valor `123456` continua no histórico | Usar segredo por ambiente |
| CORS | **Resolvido**: lista em `CORS_ORIGINS` | Em produção, apenas o domínio do site |
| URL da API | **Resolvido**: `VITE_API_URL` (build) com `src/lib/api.ts` | |
| Imagem Docker | `COPY . .` copiava `Backend/.env` para a imagem (o `.dockerignore` da raiz não vale para o contexto `./Backend`) | **Resolvido**: `Backend/.dockerignore` e `Frontend/.dockerignore` |

O `.gitignore` agora ignora `.env` e `.env.*` (exceto `.env.example`).

## Autenticação

- Senhas com bcrypt (passlib). Bom.
- JWT HS256 com expiração de 60 minutos, sem refresh token.
- Token em `localStorage` fica exposto a XSS. Avaliar cookie `httpOnly` com `SameSite`.
- `console.log` do token em `AuthContext.tsx`: **removido** (e os demais logs de depuração do arquivo).
- Senha de 8 a 72 bytes no cadastro. Login, cadastro, upload e exclusão de conta têm limite de requisições ([04-api.md](04-api.md)).

## Upload de imagens

- Aplicados: `MAX_IMAGE_SIZE` por foto (413), decodificação real da imagem e limite de 64 MP (422).
- O limite de tamanho age depois que o corpo foi recebido: limitar também no proxy em produção.
- A análise de fotos é cara: limite de 20 por hora por usuário.

## Operação

Antes de ir para produção: HTTPS, logs sem dados pessoais, backup do Postgres, dependências com versões fixas e auditoria (`pip-audit`, `npm audit`), varredura de segredos no CI.
