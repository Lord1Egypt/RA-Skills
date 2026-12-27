import fs from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';

// Temporary projects sit outside the checkout and resolve their own SDK.
const config = fs.readFileSync(join(import.meta.dirname, '../templates/global.json'), 'utf8');
export const {sdk} = JSON.parse(config);

export function dotnetProject(prefix) {
  const root = fs.mkdtempSync(join(tmpdir(), prefix));
  fs.writeFileSync(join(root, 'global.json'), config);
  return root;
}
