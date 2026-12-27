# apply-design.mjs facts

- Options: `--preset`, `--tokens`, `--source preset|screenshot|url|design-md|custom`, `--fix`, `--dry-run`, `--set-default`, `--keep-layout`, `--languages`, `--no-icons`, `--json`. Running it twice gives the same result.
- A look picked from a page (gallery or directions) is applied in full: they saw its menu. A draft from a screenshot, website or design file keeps the app's menu (`--keep-layout`), because its menu is a guess. The script always says when the menu changed.
- `DESIGN.md`: only the part between the `shipyard:design` marks is replaced; the app's own notes below it stay. A generated file someone changed by hand is copied to `.shipyard/design/before/` first.
- If it says the colour markers are missing, run `which-app.mjs` again. `general`: do not use this script; write the chosen look into the app's own styles, light and dark. `shipyard`: the template markers are missing, so do not hand-edit between the markers; explain it.
- Never edit between the `shipyard:tokens` markers in `globals.css` by hand. Always go through the script.
- Wanting one colour changed: copy `.shipyard/design/applied.tokens.json`, change it, apply with `--tokens ... --fix`.
- Apps made before this version lack the size and spacing block. They still get the new colours, with a note that sizes were skipped.
