import { readFileSync } from 'node:fs';
import { createPublishHelpers } from './upload.js';

const [file] = process.argv.slice(2);
if (process.argv.length !== 3) {
  console.error('Usage: node check-markdown.mjs document.md');
  process.exitCode = 2;
} else {
  try {
    const { checkedMarkdown } = createPublishHelpers('.');
    checkedMarkdown(readFileSync(file), file);
  } catch (error) {
    console.error(file, error.message);
    process.exitCode = 1;
  }
}
