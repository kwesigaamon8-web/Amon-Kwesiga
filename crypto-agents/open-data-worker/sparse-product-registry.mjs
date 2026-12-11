// ENIGMA sparse registry prototype; no network or worker activation.
// Stores only actual submitted evidence references; does not verify them.
// Exact normalized spec/hash duplicate detection is not semantic novelty verification.
// Persist by explicitly saving serialize() output, with an external single-writer lock.
export const ROLE_COUNT = 11255658980400n;
export function productId(roleId) {
  if (typeof roleId !== "string" || !/^VROLE-[0-9]{14}$/.test(roleId) || BigInt(roleId.slice(6)) >= ROLE_COUNT) throw new RangeError("Invalid virtual role");
  return "PROD-" + roleId.slice(6);
}
const normalize = s => s.normalize("NFKC").trim().toLowerCase().replace(/\s+/g," ");
const nonempty = s => typeof s === "string" && s.trim().length > 0;
export class ProductRegistry {
  #records = new Map();
  #specs = new Map();
  #artifacts = new Map();
  add({roleId,problem,audience,deliverable,artifactSha256,artifactRef,testRef}) {
    const id = productId(roleId);
    if (![problem,audience,deliverable,artifactRef,testRef].every(nonempty) || typeof artifactSha256 !== "string" || !/^[a-f0-9]{64}$/.test(artifactSha256)) throw new TypeError("Specification, artifact digest, artifact reference and test reference required");
    const spec = JSON.stringify([problem,audience,deliverable].map(normalize));
    if (this.#records.has(id)) throw new Error("Role already has a registered product");
    if (this.#specs.has(spec)) throw new Error("Duplicate normalized specification");
    if (this.#artifacts.has(artifactSha256)) throw new Error("Duplicate artifact digest");
    const record = Object.freeze({id,roleId,problem,audience,deliverable,artifactSha256,artifactRef,testRef,evidenceStatus:"REFERENCES_RECORDED_NOT_INDEPENDENTLY_VERIFIED"});
    this.#records.set(id,record); this.#specs.set(spec,id); this.#artifacts.set(artifactSha256,id);
    return record;
  }
  records() { return [...this.#records.values()]; }
  serialize() {return JSON.stringify({schema:"ENIGMA_PRODUCT_REGISTRY_V1",records:this.records()});}
  static deserialize(json) {
    const data=JSON.parse(json);
    if(!data||data.schema!=="ENIGMA_PRODUCT_REGISTRY_V1"||!Array.isArray(data.records)) throw new TypeError("Invalid registry");
    const result=new ProductRegistry();
    for(const record of data.records) result.add(record);
    return result;
  }
  summary() {return {virtualRoleTarget:ROLE_COUNT.toString(),registeredProductReferences:this.#records.size,independentlyVerifiedProducts:"NOT_CHECKED",activeWorkers:"NOT_CHECKED",acceptedOrders:"NOT_CHECKED",verifiedReceipts:"NOT_CHECKED"};}
}
export function selfTest(){
  const reg = new ProductRegistry();
  const fixture = {roleId:"VROLE-00000000000000",problem:"Estimate AI spend",audience:"SaaS",deliverable:"Savings tool",artifactSha256:"a".repeat(64),artifactRef:"synthetic://artifact",testRef:"synthetic://tests"};
  let n=0;
  function check(x) { if(!x)throw Error("assert "+n); n++;}
  function rejects(f){let yes=false;try{f()}catch{yes=true}check(yes);}
  check(productId(fixture.roleId)==="PROD-00000000000000");
  check(productId("VROLE-11255658980399")==="PROD-11255658980399");
  rejects(()=>productId("VROLE-11255658980400"));
  rejects(()=>productId("VROLE-1"));
  rejects(()=>productId("VROLE--0000000000001"));
  check(reg.summary().registeredProductReferences===0);
  const x=reg.add(fixture);
  check(Object.isFrozen(x));
  check(reg.summary().registeredProductReferences===1);
  rejects(()=>reg.add({...fixture,problem:"Other",artifactSha256:"b".repeat(64)}));
  rejects(()=>reg.add({...fixture,roleId:"VROLE-00000000000001",problem:" ESTIMATE  AI SPEND ",artifactSha256:"b".repeat(64)}));
  rejects(()=>reg.add({...fixture,roleId:"VROLE-00000000000001",problem:"Different"}));
  rejects(()=>reg.add({...fixture,roleId:"VROLE-00000000000001",problem:"Different",artifactSha256:"b".repeat(64),testRef:" "}));
  rejects(()=>reg.add({...fixture,roleId:"VROLE-00000000000001",problem:"Different",artifactSha256:"invalid"}));
  reg.add({...fixture,roleId:"VROLE-00000000000001",problem:"Different",artifactSha256:"b".repeat(64)});
  check(reg.records().length===2);
  check(reg.summary().verifiedReceipts==="NOT_CHECKED");
  check(reg.summary().activeWorkers==="NOT_CHECKED");
  check(reg.summary().independentlyVerifiedProducts==="NOT_CHECKED");
  check(reg.summary().virtualRoleTarget==="11255658980400");
  const loaded=ProductRegistry.deserialize(reg.serialize());
  check(loaded.serialize()===reg.serialize());
  rejects(()=>loaded.add(fixture));
  rejects(()=>ProductRegistry.deserialize('{"schema":"ENIGMA_PRODUCT_REGISTRY_V1","records":[{}]}'));
  rejects(()=>ProductRegistry.deserialize(JSON.stringify({schema:"ENIGMA_PRODUCT_REGISTRY_V1",records:[fixture,fixture]})));
  check(loaded.summary().registeredProductReferences===2);
  return n;
}
if(typeof process!=="undefined"&&process.argv.includes("--self-test")) console.log(selfTest()+" synthetic checks passed");
