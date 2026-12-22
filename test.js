// Run: node test.js   (after python3 build.py)
const assert = require('assert'), fs = require('fs'), {execSync} = require('child_process');
global.window = global; require('./assets/states-data.js');
const LW = require('./assets/app.js'), D = global.LW_DATA || window.LW_DATA;
let n = 0;
for (const state in D.states) for (const form in D.forms) {
  const h = LW.renderDoc({claimant_name:'<b>x</b>', amount:'1234.5'}, {state, form, unlocked:false}, D);
  assert(h.includes('DRAFT PREVIEW') && h.includes('$1,234.50') && !h.includes('<b>x</b>') && !h.includes('{{'));
  if (['mississippi','wyoming'].includes(state)) assert(h.includes('Notary Public Acknowledgment'));
  n++;
}
assert.strictEqual(n, 48);
for (const k of execSync('python3 keygen.py 20').toString().trim().split('\n')) assert(LW.isValidKey(k), k);
assert(!LW.isValidKey('LW27-AAAA'));
assert.strictEqual((fs.readFileSync('sitemap.xml','utf8').match(/<loc>/g)||[]).length, 65);
console.log('All checks passed: 48 forms, keys, 65 URLs');
