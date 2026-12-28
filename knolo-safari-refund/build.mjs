// SPDX-License-Identifier: Apache-2.0
import {spawn,execFileSync} from 'node:child_process';
import {mkdirSync,writeFileSync,readFileSync,copyFileSync,mkdtempSync,rmSync} from 'node:fs';
import {createInterface} from 'node:readline';
import {resolve,join} from 'node:path';
import {tmpdir} from 'node:os';
import assert from 'node:assert/strict';
import {fileURLToPath} from 'node:url';
process.chdir(fileURLToPath(new URL('.',import.meta.url)));
const work=mkdtempSync(join(tmpdir(),'safari-refund-'));
const target=resolve('proof');
mkdirSync(target,{recursive:true});
const save=(p,v)=>writeFileSync(p,JSON.stringify(v,null,2)+'\n');
const script=(pkg,name)=>resolve('node_modules/@knolo',pkg,'bin',name+'.mjs');
const run=(bin,...args)=>execFileSync(process.execPath,[bin,...args],{encoding:'utf8',timeout:30000});
const config=join(work,'box.json');
save(config,{output:work,grokHome:join(work,'empty'),agents:['box'],scopes:{
  files:{roots:[resolve('notes')]}, skills:{roots:[]},memory:{roots:[]},transcripts:{roots:[]}}});
run(script('box','knolo-box'),'build','--config',config);
const cfg=join(work,'knolo-mcp.json');
const {mounts}=JSON.parse(readFileSync(cfg));
assert.equal(mounts.length,1);
const {id,sha256,stateRoot,path}=mounts[0];
assert.equal(id,'files');
save(join(target,'pin.json'),{sha256,stateRoot});
copyFileSync(path,join(target,'files.v5'));
copyFileSync(join(work,'policy.json'),join(target,'policy.json'));
const mcp=spawn(process.execPath,[script('mcp','knolo-mcp'),'--config',cfg],{stdio:['pipe','pipe','inherit']});
const it=createInterface({input:mcp.stdout})[Symbol.asyncIterator]();
const timeout=setTimeout(()=>mcp.kill(),30000);
let n=0;
const send=v=>mcp.stdin.write(JSON.stringify({jsonrpc:'2.0',...v})+'\n');
async function call(method,params){
  send({id:++n,method,params});
  for(;;){
    const item=await it.next();
    if(item.done) throw Error('MCP stopped before replying');
    const msg=JSON.parse(item.value);
    if(msg.id!==n) continue;
    if(msg.error || msg.result?.isError) throw Error(JSON.stringify(msg));
    return msg.result;
  }
}
try{
  await call('initialize',{protocolVersion:'2025-06-18',capabilities:{},clientInfo:{name:'refund-check',version:'1.0.0'}});
  send({method:'notifications/initialized'});
  for(const [name,query] of [['cutoff','departure cutoff'],['hold','dispute holdback'],['release','dispute resolution']]){
    const reply=await call('tools/call',{name:'knolo_search',arguments:{query,imageIds:['files'],limit:1}});
    const result=reply.structuredContent??JSON.parse(reply.content[0].text);
    const [hit]=result.hits;
    assert.equal(hit.match,'all');
    assert.equal(hit.stateRoot,stateRoot);
    assert.ok(hit.excerpt.startsWith('source: notes/'+name+'.md\n'));
    save(join(target,name+'.query.json'),{query,objectId:hit.objectId,excerpt:hit.excerpt});
    run(script('cli','knolo'),'receipt','export',hit.receiptId,'--config',cfg,
        '--out',join(target,name+'.bundle.json'),'--redact');
    console.log('MCP result and export OK',name);
  }
}finally{ clearTimeout(timeout);mcp.stdin.end();mcp.kill();rmSync(work,{recursive:true,force:true}); }
