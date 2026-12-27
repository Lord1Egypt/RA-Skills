import {join} from 'node:path';

export function sourcePath(name) {
  if (process.env.WPF_TEST_TEMPLATE === name) return process.env.WPF_TEST_SOURCE;
  return join(import.meta.dirname, '../templates', name);
}
