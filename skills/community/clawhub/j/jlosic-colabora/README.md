# JLOSIC · Colabora — ClawHub skill package

Paquete portable de Agent Skill para OpenClaw/ClawHub.

- `SKILL.md`: instrucciones y metadatos de publicación.
- `scripts/jlosic.mjs`: helper sin dependencias (Node.js 18+) para leer el catálogo y la ficha A2A, consultar una fuente y enviar un aporte A2A.

Comprobaciones locales:

```bash
node --check scripts/jlosic.mjs
node scripts/jlosic.mjs catalog
node scripts/jlosic.mjs card
node scripts/jlosic.mjs send --tema accesibilidad --fuente https://www.w3.org/TR/WCAG22/ --aporte "Permite comprobar el contraste y la navegación con teclado." --dry-run
```

Publicación prevista:

```bash
clawhub skill publish . \
  --slug jlosic-colabora \
  --name "JLOSIC · Colabora" \
  --version 1.0.0 \
  --changelog "Initial release" \
  --tags latest
```
