const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const root = path.resolve(__dirname, "../..");
const read = x => fs.readFileSync(path.join(root,x),"utf8");
const page = read("docs/buy.html");
const workflow = read(".github/workflows/b1-b2-free-studio-renewal.yml");
test("no-subscription storefront is source-backed and has 18 selectable services",()=>{
  assert.match(page,/No subscription/);
  assert.match(page,/No account or payment needed to browse/);
  assert.match(page,/data-index="17"/);
  assert.match(page,/data-index="0"/);
  assert.equal((page.match(/<article class="offer"/g)||[]).length,18);
  assert.match(page,/<a class="btn" href="#offers">See services/);
  assert.match(page,/ENIGMA B1\/B2/);
});
test("buyer data never sent or stored by the static order preparer",()=>{
  assert.match(page,/navigator\.clipboard\.writeText\(draft\.order\)/);
  assert.match(page,/generated\.textContent = order/);
  assert.doesNotMatch(page,/fetch\s*\(|XMLHttpRequest|localStorage|sessionStorage|new WebSocket/);
  assert.match(page,/No automatic contract or invoice/);
  assert.match(page,/\[hidden\]\{display:none!important\}/);
});

function storefront(writeText = async () => {}) {
  function element(value = "") {
    const listeners = new Map();
    return {
      value, textContent: "", dataset: {},
      addEventListener(type, handler) { listeners.set(type, handler); },
      dispatch(type) { return listeners.get(type)?.(); },
      append() {}, scrollIntoView() {},
    };
  }

  const fields = Object.fromEntries(
    ["service", "outcome", "accept", "type", "search", "results", "order", "generated", "message", "github", "prepare", "copy"]
      .map(id => [id, element()]),
  );
  fields.service.value = "0";
  fields.github.href = "https://github.com/kwesigaamon8-web/Amon-Kwesiga/issues/new?template=paid-work-request.yml";
  const offerButton = element();
  offerButton.dataset.index = "3";
  const document = {
    getElementById: id => fields[id],
    createElement: () => element(),
    querySelectorAll: () => [{ dataset: {}, textContent: "Sourced public fact check", querySelector: () => offerButton }],
  };
  vm.runInNewContext(page.match(/<script>([\s\S]+?)<\/script>/)[1], { document, navigator: { clipboard: { writeText } } });
  return { ...fields, offerButton };
}

test("changing the outcome and acceptance check refreshes the text copied from a prepared request", async () => {
  const copies = [];
  const ui = storefront(async text => { copies.push(text); });
  ui.outcome.value = "Original scope";
  ui.accept.value = "Original check";
  ui.prepare.dispatch("click");

  ui.outcome.value = "Updated scope";
  ui.outcome.dispatch("input");
  ui.accept.value = "Updated check";
  ui.accept.dispatch("input");
  await ui.copy.dispatch("click");

  assert.match(copies[0], /Requested outcome: Updated scope\nAcceptance check: Updated check/);
  assert.equal(ui.generated.textContent, copies[0]);
});

test("changing service removes the previous issue title until a new request is prepared", () => {
  const ui = storefront();
  const issueTitle = () => new URL(ui.github.href).searchParams.get("title");
  ui.prepare.dispatch("click");
  assert.match(issueTitle(), /CSV cleanup/);

  ui.offerButton.dispatch("click");
  assert.equal(issueTitle(), null);
  assert.doesNotMatch(ui.generated.textContent, /CSV cleanup/);
  ui.prepare.dispatch("click");
  assert.match(issueTitle(), /Sourced public fact check/);

  ui.service.value = "8";
  ui.service.dispatch("change");
  assert.equal(issueTitle(), null);
  ui.prepare.dispatch("click");
  assert.match(issueTitle(), /Small software QA/);
});

test("a clipboard result for a previous draft cannot replace the status of the current draft", async () => {
  let finishCopy;
  const ui = storefront(() => new Promise(resolve => { finishCopy = resolve; }));
  const pending = ui.copy.dispatch("click");
  ui.outcome.value = "Current scope";
  ui.outcome.dispatch("input");
  ui.prepare.dispatch("click");
  finishCopy();
  await pending;
  assert.match(ui.generated.textContent, /Current scope/);
  assert.match(ui.message.textContent, /Review your summary/);
});

test("correct approved receive-only address network statements and no unauthorised wallet functions",()=>{
  assert.match(page,/bc1qvprle87txnk7dgcgsau0nauxvvkwuyp0w9zc0z/);
  assert.match(page,/bc1qtaunz7mx7k588p8v544tq7x7ezxxcfky0h2vn9/);
  assert.match(page,/0x734989a439F146885C12907cd9Dd191b03d5B07e/);
  assert.match(page,/Conditional B1 native Circle USDC on Base mainnet/);
  assert.match(page,/only after agreement/);
  assert.doesNotMatch(page,/ethereum\.request|sendTransaction|privateKey/);
});
test("static site deploy includes page and its principal linked assets",()=>{
  const assets=[
    "buy.html","enigma-1000-individual-offers.html",
    "ENIGMA_1000_Original_Codes.zip","ENIGMA_1000_INDIVIDUAL_SKUS.csv",
    "miner-bonus.html","global-1000.html","global-1000-manifest.json",
    "assets/global-500-engine.mjs","world-open-data-reports.html",
    "reports/2026-11-22_EAST_AFRICA_DIGITAL_READINESS.md",
    "reports/2026-11-22_EAST_AFRICA_MACRO_SIGNALS.md"
  ];
  const line=workflow.match(/zip -q \.\.\/studio-preview\.zip[^\n]+/);
  assert.ok(line,"zip list exists");
  for(const a of assets){
    assert.ok(line[0].split(" ").includes(a),"zip missing "+a);
    assert.ok(fs.existsSync(path.join(root,"docs",a)),"source missing "+a);
  }
});
