import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import test from "node:test";
import {runInNewContext} from "node:vm";
import * as wallet from "./wallet_core.mjs";
import * as ledger from "./invoice_ledger.mjs";
import * as demo from "./fictional_demo.mjs";

const ui = readFileSync(new URL("index.html", import.meta.url), "utf8");
const publicUi = readFileSync(new URL("../../../docs/bitcoin-merchant/index.html", import.meta.url), "utf8");
const moduleBody = ui.match(/<script type="module">([\s\S]*?)<\/script>/)[1]
  .replace(/^import .*;$/gm, "");
const TX_A = "a".repeat(64);
const TX_B = "b".repeat(64);

function testPage() {
  const elements = new Map();
  const requests = [];
  function element() {
    const listeners = {};
    return {
      listeners,
      value: "",
      children: [],
      addEventListener(type, listener) { listeners[type] = listener; },
      replaceChildren() { this.children = []; this.value = ""; },
      append(child) {
        if (this.children.length === 0) this.value = child.value;
        this.children.push(child);
      },
    };
  }
  function get(id) {
    if (!elements.has(id)) elements.set(id, element());
    return elements.get(id);
  }
  get("receiver").value = "B1";
  get("sats").value = "1500";
  get("invoiceId").value = "MOCK-ORDER-1";
  runInNewContext(moduleBody, {
    ...wallet,
    ...ledger,
    ...demo,
    document: {getElementById: get, createElement: element},
    AbortController,
    setTimeout: (callback, delay) => setTimeout(callback, delay).unref(),
    clearTimeout,
    fetch: (url, {signal}) => new Promise(resolve => {
      requests.push({
        url,
        signal,
        respond(status = 200) {
          resolve({ok: status === 200, status, json: async () => ({
            status: {confirmed: false},
            vout: [{scriptpubkey_address: wallet.RECEIVERS.B1, value: 1500}],
          })});
        },
      });
    }),
  });

  function trigger(id, type) {
    const target = get(id);
    if (type === "click" && target.disabled) return;
    return target.listeners[type]?.();
  }
  const click = id => trigger(id, "click");
  click("create");
  click("saveInvoice");
  return {
    get, click, requests,
    enterTx(value) {
      get("txid").value = value;
      trigger("txid", "input");
    },
  };
}

test("both delivered wallet pages run the same receipt workflow", () => {
  assert.equal(publicUi, ui);
});

test("an edited transaction cancels an older lookup and only the new lookup can publish", async () => {
  const app = testPage();
  app.enterTx(TX_A);
  const oldLookup = app.click("verify");
  app.enterTx(TX_B);
  assert.equal(app.requests[0].signal.aborted, true);
  assert.equal(app.get("verify").disabled, false);
  const newLookup = app.click("verify");
  assert.ok(app.requests[1].url.endsWith(TX_B));

  app.requests[0].respond();
  await oldLookup;
  assert.equal(app.get("verify").disabled, true);
  assert.equal(app.get("proof").hidden, true);

  app.requests[1].respond();
  await newLookup;
  assert.equal(app.get("verify").disabled, false);
  assert.equal(JSON.parse(app.get("proof").textContent).txid, TX_B);
  app.click("linkEvidence");
  assert.equal(JSON.parse(app.get("ledgerSummary").textContent).unconfirmed_sats, 1500);
});

test("changing the transaction field clears completed proof and prevents linking it", async () => {
  const app = testPage();
  app.enterTx(TX_A);
  const lookup = app.click("verify");
  app.requests[0].respond();
  await lookup;
  assert.equal(app.get("proof").hidden, false);

  app.enterTx(TX_B);
  app.click("linkEvidence");
  assert.equal(app.get("proof").hidden, true);
  assert.match(app.get("ledgerStatus").textContent, /Evidence NOT linked/);
  assert.equal(JSON.parse(app.get("ledgerSummary").textContent).unconfirmed_sats, 0);
});

test("recreating the invoice cancels a pending explorer lookup", async () => {
  const app = testPage();
  app.enterTx(TX_A);
  const lookup = app.click("verify");
  app.click("create");
  app.requests[0].respond();
  await lookup;
  assert.equal(app.get("proof").hidden, true);
  assert.match(app.get("result").textContent, /Payment request created/);
});

test("a failed fresh lookup does not leave prior proof visible", async () => {
  const app = testPage();
  app.enterTx(TX_A);
  const first = app.click("verify");
  app.requests[0].respond();
  await first;

  const failed = app.click("verify");
  app.requests[1].respond(503);
  await failed;
  assert.equal(app.get("proof").hidden, true);
  assert.match(app.get("result").textContent, /Explorer HTTP 503/);
});
