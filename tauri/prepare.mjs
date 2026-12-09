// Copies the web version into the app: web/Songtronome.html becomes the app's index.html
// (with the test-build end date stamped in, see stamp.mjs).
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { stamp } from './stamp.mjs';
const here = dirname(fileURLToPath(import.meta.url));
mkdirSync(join(here, 'dist'), { recursive: true });
writeFileSync(join(here, 'dist', 'index.html'), stamp(readFileSync(join(here, '..', 'web', 'Songtronome.html'), 'utf8')));
console.log('Copied web/Songtronome.html into tauri/dist/index.html');
