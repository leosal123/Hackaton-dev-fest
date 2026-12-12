# Reglas del repositorio para Claude

- **Prohibida la atribución en Git:** nunca agregues `Co-Authored-By`, `Signed-off-by` ni ninguna mención a Claude, Anthropic o modelos de IA en mensajes de commit, descripciones de PR ni como autor/committer.
- Mantén `.claude/settings.json` con `"attribution": { "commit": "", "pr": "" }` y no desactives el hook `.githooks/commit-msg`.
- Usa Conventional Commits en inglés (`feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `chore:`), sin `git push` salvo instrucción explícita y sin `--force`.
- No escribas comentarios en el código salvo pedido expreso (y solo como cabecera de resumen).
