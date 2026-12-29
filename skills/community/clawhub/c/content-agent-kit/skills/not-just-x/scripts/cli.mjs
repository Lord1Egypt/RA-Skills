// Entry-point check that works when a script is reached through a symlinked folder.
// Node resolves import.meta.url to the real file, while process.argv[1] keeps the path the user typed.
import { realpathSync } from "node:fs";
import { fileURLToPath } from "node:url";

export function isMain(metaUrl, argv1 = process.argv[1]) {
  if (!argv1) return false;
  try {
    return realpathSync(fileURLToPath(metaUrl)) === realpathSync(argv1);
  } catch {
    return false;
  }
}
