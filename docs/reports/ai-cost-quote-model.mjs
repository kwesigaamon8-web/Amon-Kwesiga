// ENIGMA: synthetic API spend estimate; no network, credentials or payment execution.
function assess(x) {
  const keys=["monthlyTokenSpend","eligibleCostFraction","batchDiscountFraction","monthlyExtraCost","oneTimeCost","assessmentFee"];
  if(!x || keys.some(k=>typeof x[k]!=="number"||!Number.isFinite(x[k])||x[k]<0)) throw new RangeError("All inputs must be finite nonnegative numbers");
  if(x.eligibleCostFraction>1||x.batchDiscountFraction>1) throw new RangeError("Fractions must be between 0 and 1");
  const gross=x.monthlyTokenSpend*x.eligibleCostFraction*x.batchDiscountFraction;
  const net=gross-x.monthlyExtraCost;
  const upfront=x.oneTimeCost+x.assessmentFee;
  const yearOne=12*net-upfront;
  if(![gross,net,upfront,yearOne].every(Number.isFinite))throw new RangeError("Calculation overflow");
  const payback=net>0?upfront/net:null;
  if(payback!==null&&!Number.isFinite(payback))throw new RangeError("Payback overflow");
  return {grossMonthlySaving:gross,netMonthlySaving:net,yearOneNetSaving:yearOne,paybackMonths:payback};
}
export { assess };

// Reproducible test cases: node docs/reports/ai-cost-quote-model.mjs --self-test
const base={"monthlyTokenSpend":400,"eligibleCostFraction":0.6,"batchDiscountFraction":0.5,"monthlyExtraCost":20,"oneTimeCost":100,"assessmentFee":50};
const cases=[["base",{},[120,100,1050,1.5]],["zero eligibility",{"eligibleCostFraction":0},[0,-20,-390,null]],["full eligibility",{"eligibleCostFraction":1},[200,180,2010,0.8333333333333334]],["zero net",{"monthlyExtraCost":120},[120,0,-150,null]],["negative net",{"monthlyExtraCost":150},[120,-30,-510,null]],["zero overhead",{"monthlyExtraCost":0,"oneTimeCost":0,"assessmentFee":0},[120,120,1440,0]],["zero discount",{"batchDiscountFraction":0},[0,-20,-390,null]],["zero spend",{"monthlyTokenSpend":0},[0,-20,-390,null]]];
if(typeof process!=="undefined"&&process.argv.includes("--self-test")){
 let count=0;
 for(const [name,patch,expected] of cases){const values=Object.values(assess({...base,...patch}));if(values.some((v,i)=>v===null||expected[i]===null?v!==expected[i]:Math.abs(v-expected[i])>1e-9))throw Error(name);count++;}
 const bad=[{eligibleCostFraction:1.1},{batchDiscountFraction:-.1},{monthlyTokenSpend:NaN},{assessmentFee:Infinity},{oneTimeCost:-1},{monthlyExtraCost:"20"},{monthlyTokenSpend:1e308,eligibleCostFraction:1,batchDiscountFraction:1}];
 for(const patch of bad){let threw=false;try{assess({...base,...patch})}catch(e){threw=e instanceof RangeError}if(!threw)throw Error("Invalid input accepted");count++;}
 console.log(count+" tests passed");
}
