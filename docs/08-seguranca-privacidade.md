# Segurança e privacidade

## Dados sensíveis

O sistema processa **fotos do corpo inteiro** e medidas corporais. Para a LGPD, isso exige tratamento cuidadoso: finalidade clara, consentimento, minimização e direito de exclusão.

Estado atual:
- `upload-photos` não grava as fotos em disco nem no banco (a leitura é só em memória). Manter assim, ou documentar e proteger qualquer mudança.
- A coleta de fotos reais para validação (doc 15) tem consentimento, pseudônimos e armazenamento local próprios, fora do git (`ml/data/` é ignorado).
- A página `/privacy` existe; seu texto precisa ser revisado contra o comportamento real antes de publicar.
- Não há rota para excluir a conta ou todos os dados do usuário.

Requisitos para publicar: consentimento explícito antes do upload, política de retenção, exclusão de conta e dados, aviso de que as medidas são estimativas e não têm uso médico.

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
- Não há limite de tentativas de login nem validação de força de senha.

## Upload de imagens

- O `MAX_IMAGE_SIZE` existe na configuração, mas não é aplicado.
- Falta validar tipo real do arquivo (`utils/validators.py` existe e não é usado) e dimensões máximas.
- `rembg` e PyTorch rodando na API fazem o endpoint caro: aplicar rate limit por usuário.

## Operação

Antes de ir para produção: HTTPS, logs sem dados pessoais, backup do Postgres, dependências com versões fixas e auditoria (`pip-audit`, `npm audit`), varredura de segredos no CI.
