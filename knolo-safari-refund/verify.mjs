// SPDX-License-Identifier: Apache-2.0
import {readFileSync,writeFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
process.chdir(fileURLToPath(new URL('.',import.meta.url)));
const read = f => JSON.parse(readFileSync(f,'utf8'));
const hash = f => createHash('sha256').update(readFileSync(f)).digest('hex');
const image = 'proof/files.v5';
const pin = read('proof/pin.json');
assert.equal(hash(image),pin.sha256);
for (const name of ['cutoff','hold','release']) {
  const prefix = 'proof/'+name;
  const file = prefix+'.bundle.json';
  const query = read(prefix+'.query.json');
  const {receipt} = read(file);
  assert.equal(receipt.query,query.query);
  assert.equal(receipt.match,'all');
  assert.equal(receipt.returned[0].objectId,query.objectId);
  const source = 'notes/'+name+'.md';
  assert.equal(query.excerpt, 'source: '+source+'\nlocator: lines 1-3\n\n'+readFileSync(source,'utf8').trimEnd());
  for (const op of ['verify','cite']) {
    const json = execFileSync(process.execPath, ['node_modules/@knolo/cli/bin/knolo.mjs','receipt',op,
      file,'--pack',image],{encoding:'utf8',timeout:30000});
    const v = JSON.parse(json);
    if (op==='verify') {
      assert.equal(v.ok,true);
      assert.equal(v.decision,'allow');
      assert.equal(v.redactedCaller,true);
      assert.equal(v.byteSha256,pin.sha256);
      assert.equal(v.stateRoot,pin.stateRoot);
    } else {
      assert.equal(v.bundleSha256,'sha256-'+hash(file));
      assert.equal(v.pack.byteSha256,pin.sha256);
      assert.equal(v.pack.stateRoot,pin.stateRoot);
    }
    const report=prefix+'.'+op+'.json';
    if (process.argv.includes('--record')) writeFileSync(report,json);
    else assert.deepEqual(v,read(report));
    console.log(name,op,'PASS');
  }
}
