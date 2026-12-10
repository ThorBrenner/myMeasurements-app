# Versionamento e documentação de código

**Status:** especificação de desenvolvimento, vigente a partir de 2026-12-09. **Aplica-se a:** Python/FastAPI (backend e `ml/`) e TypeScript/React (frontend). Adaptada do padrão fornecido pelo proprietário do repositório (originalmente para Python/Django e JavaScript/Vue). Vale para código manual e assistido por IA; desvios exigem justificativa registrada no PR/commit ou em [12-progress.md](12-progress.md).

## 1. Idioma

- Em **inglês**: código, nomes de variáveis, funções e classes, comentários, docstrings, logs técnicos, mensagens de exceção e mensagens de commit.
- Em **português**: documentos em `docs/` e o README principal (mantendo identificadores técnicos originais).
- Textos voltados ao usuário (UI e mensagens da API exibidas na interface) seguem i18n PT-BR/EN; não ficam soltos no código.
- Código existente com comentários ou mensagens em português é migrado de forma oportunista, quando o arquivo for alterado por outro motivo. Sem commits de tradução em massa.

## 2. Autoria no Git

- Todos os commits do desenvolvimento usam **exclusivamente a identidade Git do proprietário do repositório**. Assistentes de IA (Claude, Codex, Cursor, ChatGPT e similares) não são autores, coautores nem assinantes.
- Não inserir trailers `Co-authored-by`, `Generated-by`, `Created-by` ou equivalentes referentes à IA. Não reescrever histórico existente para removê-los sem autorização.
- Antes de commitar, verificar `git config --get user.name`, `git config --get user.email` e `git var GIT_AUTHOR_IDENT` / `git var GIT_COMMITTER_IDENT`. Se a identidade estiver ausente, conflitante ou não confirmada, não criar commits até o proprietário configurar. Não inventar nome/e-mail, não alterar configuração global e não desabilitar assinatura existente.
- Preservar autoria e avisos de licença de contribuições de terceiros.
- Antes de commitar: conferir `git status`, o diff e os arquivos staged. Depois: validar `git log -1 --format=fuller` e a mensagem.
- Nunca incluir em commits: segredos, `.env`, dados pessoais (incluindo **fotos de pessoas**), dumps de banco, caches, `__pycache__`, `node_modules`, datasets e **pesos de modelo** (ver seção 9).

## 3. Fluxo Git e GitHub

Monorepo (`Backend/`, `Frontend/`, `ml/`, `docs/`). `main` estável; branches curtas `feature/...`, `fix/...`, `docs/...`, `ml/...`. Sem branches permanentes extras sem necessidade. Commits pequenos, coesos e testados.

Conventional Commits em inglês:

```text
feat(measurements): add gender input to upload form
feat(ml): add training script with per-measurement MAE report
fix(image): apply EXIF orientation before segmentation
test(prediction): cover post-processing bounds
docs: document deployment procedure
chore: pin backend dependency versions
```

Tipos: `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `chore`, `ci`, `build`. Escopo opcional; descrição objetiva no imperativo. O corpo explica a motivação e os trade-offs quando necessário. Não misturar formatação ampla com mudança funcional.

Regras de segurança do histórico:

- Preservar alterações do usuário. Não usar `reset --hard`, `clean` destrutivo, `force push`, nem rebase de histórico compartilhado.
- Não criar remoto, fazer push, abrir PR, publicar release ou alterar configurações do GitHub sem autorização. Conferir remoto e branch antes de qualquer push autorizado.
- PR: objetivo, mudanças, testes realmente executados, capturas de tela quando houver UI, impacto em banco/migrations e pendências. Não alegar checks verdes que não rodaram.
- Quando houver remoto: proteger `main` com revisão e checks obrigatórios (sugerir; não configurar automaticamente).
- Releases com tags SemVer e `CHANGELOG.md`, quando solicitado.

## 4. Docstrings Python: NumPy

Todo módulo, classe pública e função pública tem docstring NumPy. Módulo trivial de propósito evidente pode dispensar texto redundante. Helpers privados podem ter comentário curto quando útil. Documentar parâmetros, retorno, exceções e efeitos relevantes, sem inventar comportamento.

```python
def crop_to_silhouette(mask: np.ndarray, margin: float = 0.05) -> np.ndarray:
    """Crop a binary mask to the body bounding box.

    Parameters
    ----------
    mask : numpy.ndarray
        Binary mask with shape (H, W), values 0 or 255.
    margin : float, default 0.05
        Relative padding added around the bounding box.

    Returns
    -------
    numpy.ndarray
        Cropped mask preserving the original aspect ratio.

    Raises
    ------
    ValueError
        If the mask contains no foreground pixels.
    """
```

```python
class PredictionService:
    """Run BMnet inference for body measurements.

    Parameters
    ----------
    model_path : str
        Path to the model weights file.

    Attributes
    ----------
    device : torch.device
        Device used for inference.
    """
```

```python
"""Image preprocessing shared by training and serving.

Keeps the exact same silhouette pipeline in both places to avoid
train/serve skew.
"""
```

Type hints recomendados em todas as funções; **obrigatórios** em contratos públicos, serviços e funções usadas fora do módulo. Schemas Pydantic documentam campos com `Field(description=...)` quando o significado não for óbvio (unidade, faixa).

## 5. TypeScript / React: TSDoc

O frontend é TypeScript. Usar TSDoc (`/** ... */`) em funções, hooks e componentes exportados ou reutilizáveis: parâmetros, retorno, comportamento, exceções, props e efeitos não triviais. Os tipos ficam no próprio TypeScript, não repetidos no comentário.

```ts
/**
 * Upload both photos and request body measurements.
 * @param form - Photos plus height, weight, gender and age.
 * @returns The saved measurement returned by the API.
 * @throws Error when the API rejects the request or the session expired.
 */
export async function uploadPhotos(form: UploadForm): Promise<Measurement> {
  // Implementation belongs here.
}
```

Componentes: interface de props nomeada e comentada quando algum campo não for óbvio. Não usar `any` sem comentário `NOTE:` explicando o motivo. Não documentar cada linha evidente. Componentes de `components/ui/` (shadcn) ficam isentos.

## 6. Comentários inline e emojis

Explicar o **porquê**, não o quê: decisões, workarounds, trade-offs, referências a [12-progress.md](12-progress.md). Marcadores `TODO:`, `FIXME:`, `NOTE:` com texto curto em inglês. Nenhum emoji em código-fonte, comentários, docstrings, logs, exceções, nomes ou commits. Em UI, preferir ícones Lucide.

## 7. Documentação de módulos e docs

- README curto (5 a 10 linhas) em diretórios de domínio não óbvios (por exemplo `Backend/app/services/`, `ml/`, `Frontend/src/components/`): o que faz, o que não faz e as interfaces expostas. Diretórios triviais dispensam.
- Mudou comportamento ou contrato? Atualizar **no mesmo commit** o documento correspondente:

| Mudança | Atualizar |
|---|---|
| Endpoint, payload, erro | [04-api.md](04-api.md) |
| Tabela ou coluna | [06-banco-de-dados.md](06-banco-de-dados.md) |
| Arquitetura do modelo, pré-processamento, métricas | [07-ml-model.md](07-ml-model.md) |
| Rotas, estado ou componentes do frontend | [05-frontend.md](05-frontend.md) |
| Configuração, variáveis, execução | [09-ambiente-e-execucao.md](09-ambiente-e-execucao.md) |
| Item de dívida resolvido ou novo | [10-divida-tecnica.md](10-divida-tecnica.md) |
| Decisão, estado, testes executados | [12-progress.md](12-progress.md) |

- Decisões e ADRs ficam em `docs/progress.md`, em vez de arquivos separados. Sem relatórios de sessão redundantes.
- Não duplicar documentação; apontar para a fonte de verdade. O OpenAPI do FastAPI (`/docs`) é a fonte para detalhes de endpoints.

## 8. Enforcement e CI

| Linguagem | Formatação | Lint e documentação |
|---|---|---|
| Python | Black | Ruff com convenção NumPy e regras `D` (pydocstyle) |
| TypeScript/React | Prettier | ESLint (já configurado) e `eslint-plugin-tsdoc` (valida a sintaxe TSDoc; cobertura de documentação fica por revisão) |

- Configurar na Fase 0 do [11-roadmap.md](11-roadmap.md), evitando conflito Black/Ruff e Prettier/ESLint.
- Exceções explícitas e pontuais: migrations geradas, arquivos de framework, `components/ui/`, helpers triviais.
- Pre-commit ou CI com comandos reproduzíveis. GitHub Actions: lint, checagem de formatação, testes do backend e do frontend, PostgreSQL de serviço, migrations pendentes, build do frontend, auditoria de dependências (`pip-audit`, `npm audit`) e varredura de segredos.
- Lockfiles versionados (`package-lock.json`; fixar versões no `requirements.txt` ou usar lockfile). `.env.example` sem segredos e com **todas** as variáveis necessárias (hoje falta `DATABASE_URL`). `.gitignore` apropriado.
- CI não faz deploy automático sem autorização. Não criar tokens nem workflows com credenciais inventadas.

## 9. Código de machine learning (`ml/`)

- Treino e avaliação reproduzíveis: semente fixa, versões das dependências, divisão treino/validação/teste registrada em arquivo.
- Todo experimento registra a métrica principal (erro médio absoluto em cm por medida) e o conjunto de dados usado, em `ml/` ou em [07-ml-model.md](07-ml-model.md).
- **Pré-processamento único**: um módulo importado tanto pelo treino quanto pela API. Mudar um lado exige mudar o outro e re-treinar.
- **Pesos, datasets e fotos de pessoas não vão para o git.** Pesos ficam em Git LFS ou Hugging Face Hub, com versão e hash registrados; datasets ficam fora do repositório, com a licença anotada na documentação.
- Notebooks (`.ipynb`) são commitados sem saídas pesadas e sem imagens de pessoas; o código reutilizável vira módulo Python.
- Toda medição salva deve poder ser ligada à versão do modelo que a gerou (ver [06-banco-de-dados.md](06-banco-de-dados.md)).

## 10. Definição de pronto para cada mudança

1. Código e documentação coerentes (seção 7).
2. Testes pertinentes executados, com o resultado registrado no PR ou em `progress.md`.
3. Diff revisado; segurança e privacidade consideradas (ver [08-seguranca-privacidade.md](08-seguranca-privacidade.md)).
4. Progresso atualizado.
5. Commit conforme as regras acima, quando autorizado e com a identidade configurada.

Registrar qualquer bloqueio ou teste não executado. Nunca preencher histórico ou changelog com trabalho não realizado.
