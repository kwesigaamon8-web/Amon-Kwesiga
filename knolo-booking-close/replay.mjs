// Offline demo. Build and audit only the four fictional lessons in this directory.
import {readFileSync, writeFileSync, mkdtempSync, mkdirSync, copyFileSync, rmSync, existsSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import {spawn,execFileSync} from 'node:child_process';
import {createInterface} from 'node:readline';
import {once} from 'node:events';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {showCases} from './demo.mjs';
const base=fileURLToPath(new URL('.', import.meta.url));
const scratch=mkdtempSync(join(tmpdir(),'booking-close-'));
const env={HOME:scratch,USERPROFILE:scratch,PATH:process.env.PATH,LANG:'C.UTF-8',TZ:'UTC'};
const programs={box:'box/bin/knolo-box.mjs',cli:'cli/bin/knolo.mjs',mcp:'mcp/bin/knolo-mcp.mjs'};
const bin=k=>join(base,'node_modules','@knolo',programs[k]);
const run=(name,...args)=>execFileSync(process.execPath,[bin(name),...args],{env,cwd:scratch,timeout:20000,encoding:'utf8',stdio:['ignore','pipe','pipe']});
const read=p=>JSON.parse(readFileSync(p,'utf8'));
const save=(p,o)=>writeFileSync(p,JSON.stringify(o,null,2)+'\n');
const checks=[['duplicate-check','duplicate references'],['refund-policy','price reductions'],['partial-settlement','pending deposit'],['conflict-review','conflicting records']];
const replay=process.argv[2]==='--verify';
const out=replay?join(base,'evidence'):resolve(process.argv[2]||'local-replay');
const sha=p=>createHash('sha256').update(readFileSync(p)).digest('hex');
const image=join(out,'skills.v5'), policy=join(out,'policy.json'), pinFile=join(out,'pin.json');
function verify(bundle,pin) {
  const record=read(bundle);
  assert.equal(record.pack.byteSha256,pin.sha256);
  assert.equal(record.pack.stateRoot,pin.stateRoot);
  assert.equal(record.redacted?.caller,true);
  const report=run('cli','receipt','verify',bundle,'--pack',image);
  assert.equal(JSON.parse(report).ok,true);
  const cite=JSON.parse(run('cli','receipt','cite',bundle,'--pack',image));
  assert.equal(cite.version,'knolo-verified-answer-v1');
  return {report,cite};
}
async function live() {
  assert.ok(!existsSync(out),'Choose a new output directory instead of replacing evidence.');
  const box=join(scratch,'box.config.json'), mount=join(scratch,'mount.json'), audit=join(scratch,'audit');
  const source=join(scratch,'skills'),empty=join(scratch,'managed');
  for (const p of [audit,source,empty]) mkdirSync(p);
  for(const [lesson] of checks) {
    mkdirSync(join(source,lesson));
    copyFileSync(join(base,'skills',lesson,'SKILL.md'),join(source,lesson,'SKILL.md'));
  }
  run('box','init','--config',box,'--skills',source,'--managed-skills',empty,'--agent','publisher');
  run('box','build','--config',box);
  const built=join(scratch,'.knolo','box'),ex=join(scratch,'export');
  mkdirSync(ex);
  run('box','export','--config',box,'--out',ex,'--license','Apache-2.0');
  const pin=read(join(built,'pins.json')).scopes.skills;
  assert.equal(sha(join(ex,'skills.v5')),pin.sha256);
  mkdirSync(out,{recursive:true});
  copyFileSync(join(ex,'skills.v5'),image);
  copyFileSync(join(built,'policy.json'),policy);
  save(pinFile,pin);
  run('cli','verify',image);
  run('cli','mount','add','sha256:'+pin.sha256,'--path',image,'--policy',policy,'--config',mount,'--id','skills','--agent','receiver','--audit-dir',audit);
  const proc=spawn(process.execPath,[bin('mcp'),'--config',mount],{env,cwd:scratch,stdio:['pipe','pipe','inherit']});
  const quit=once(proc,'exit');
  const lines=createInterface({input:proc.stdout})[Symbol.asyncIterator]();
  const timeout=setTimeout(()=>proc.kill(),45000);
  let id=0;
  function send(m){proc.stdin.write(JSON.stringify({jsonrpc:'2.0',...m})+'\n');}
  async function request(method,params){
    send({id:++id,method,params});
    for(;;){
      const {value,done}=await lines.next();
      if(done) throw Error('Server stopped before responding');
      const msg=JSON.parse(value);
      if(msg.id!==id)continue;
      if(msg.error||msg.result?.isError)throw Error(JSON.stringify(msg));
      return msg.result;
    }
  }
  try {
    await request('initialize',{protocolVersion:'2025-11-25',capabilities:{},clientInfo:{name:'booking-close',version:'1.0.0'}});
    send({method:'notifications/initialized'});
    const tools=(await request('tools/list',{})).tools;
    assert.ok(tools.some(t=>t.name==='knolo_search'));
    for(const [lesson,query] of checks){
      const result=(await request('tools/call',{name:'knolo_search',arguments:{query,imageIds:['skills']}})).structuredContent;
      const hit=result.hits[0], receipt=result.receipts[0];
      assert.equal(hit.imageId,'skills');
      assert.ok(hit.excerpt.includes(readFileSync(join(base,'skills',lesson,'SKILL.md'),'utf8').split('\n')[0].slice(2)), 'Unexpected first result for '+query);
      assert.match(receipt.receiptId,/^qr_[a-z0-9]+$/);
      const bundle=join(out,lesson+'.json');
      run('cli','receipt','export',receipt.receiptId,'--config',mount,'--out',bundle,'--redact');
      const {report,cite}=verify(bundle,pin);
      writeFileSync(join(out,lesson+'.verify.txt'),report);
      save(join(out,lesson+'.cite.json'),cite);
      console.log('Verified',lesson,receipt.receiptId);
    }
  } finally {
    proc.stdin.end(); await quit; clearTimeout(timeout);
  }
}
try {
  if(!replay) await live();
  const pin=read(pinFile);
  assert.equal(sha(image),pin.sha256);
  run('cli','verify',image);
  const citations=new Map();
  for(const [lesson,query] of checks){
    const file=join(out,lesson+'.json');
    const {cite,report}=verify(file,pin);
    assert.deepEqual(cite,read(join(out,lesson+'.cite.json')));
    assert.equal(read(file).receipt.query,query);
    assert.deepEqual(JSON.parse(report),read(join(out,lesson+'.verify.txt')));
    const {receipt}=read(file);
    assert.equal(receipt.hitCount,1);
    citations.set(lesson,{query,receiptId:receipt.receiptId,bundleSha256:cite.bundleSha256});
  }
  showCases(citations);
  console.log('All four receipt bundles replayed and citations matched.');
} catch(e) { console.error(e.stderr||e);process.exitCode=1; }
finally {rmSync(scratch,{recursive:true,force:true});}
