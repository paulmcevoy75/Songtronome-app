// Puts the test-build end date into the HTML. Used by tauri/prepare.mjs and cloudflare/build.mjs.
// A test build (release.json "testBuild": true) stops working "testDays" after it is built;
// SONGTRONOME_PRODUCTION=1 (the Google Play bundle) or "testBuild": false leaves it without an end date.
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
const root = join(dirname(fileURLToPath(import.meta.url)), '..');
export function stamp(html){
  const cfg = JSON.parse(readFileSync(join(root, 'release.json'), 'utf8'));
  const test = cfg.testBuild && process.env.SONGTRONOME_PRODUCTION !== '1';
  const until = test ? Date.now() + (cfg.testDays || 14) * 86400000 : 0;
  const marker = 'const TEST_UNTIL = 0;';
  if (!html.includes(marker)) throw new Error('TEST_UNTIL marker missing from the HTML');
  console.log(test ? `Test build: works until ${new Date(until).toISOString()}` : 'Production build: no end date');
  return html.replace(marker, `const TEST_UNTIL = ${until};`);
}
