#!/usr/bin/env node
// Register RiseGen gateway models of one provider in a running Trae IDE, through Trae's own
// Settings -> Models -> Add Model dialog, driven over Chrome DevTools Protocol.
//
// Why this and not seed_trae_cache.py: the dialog calls Trae's real `add_custom_model`
// (durable, server-side). A sqlite seed is overwritten by Trae's model-list sync.
//
// Usage:
//   node trae_add_models.mjs --provider tencent [--port 9333] [--dry-run]
//
// Prerequisites:
//   - Trae started with --remote-debugging-port=<port> (default 9333) and signed in.
//   - ~/.risegen/credentials.json with gateway_url + gateway_api_key (never printed).
//
// Behaviour:
//   - lists gateway rows whose `provider` equals --provider (GET {gateway}/models);
//   - model absent in Trae          -> Add Model -> Custom Model, display name
//                                      "RiseGen · <Provider> · <id>";
//   - model present as "RiseGen · <id>" (no provider label) -> Edit, rename (key kept);
//   - model present with the label  -> skipped.
//   - saves with "Save Directly": Trae's connectivity test sends an image_url part, which the
//     gateway rejects (422 unsupported_content_part) for text-only lanes.
// The form has no description field; the provider label goes in Display Name (max 64 chars).
// Final read-back compares Trae's list with the gateway list and exits non-zero on mismatch.
import fs from "node:fs";

const argv = process.argv.slice(2);
const opt = (n, d) => { const i = argv.indexOf(`--${n}`); return i < 0 ? d : argv[i + 1]; };
const provider = (opt("provider", "") || "").toLowerCase();
const port = Number(opt("port", "9333"));
const dry = argv.includes("--dry-run");
if (!provider) { console.error("--provider is required"); process.exit(2); }
const label = provider[0].toUpperCase() + provider.slice(1);

const creds = JSON.parse(fs.readFileSync(`${process.env.HOME}/.risegen/credentials.json`, "utf8"));
const GATEWAY = String(creds.gateway_url || "").replace(/\/$/, "");
const KEY = String(creds.gateway_api_key || "");
if (!GATEWAY || !KEY) { console.error("gateway_url/gateway_api_key missing"); process.exit(2); }

const res = await fetch(`${GATEWAY}/models`, {
  headers: { Authorization: `Bearer ${KEY}`, "User-Agent": "RiseGenProviderSetup/1.0" },
});
if (!res.ok) { console.error(`gateway /models HTTP ${res.status}`); process.exit(2); }
const wanted = (await res.json()).data
  .filter((r) => String(r.provider || "").toLowerCase() === provider && r.id)
  .map((r) => String(r.id));
if (!wanted.length) { console.error(`gateway lists no model for provider "${provider}"`); process.exit(3); }

const targets = await fetch(`http://127.0.0.1:${port}/json`).then((r) => r.json());
const page = targets.find((t) => t.type === "page" && String(t.url).includes("solo-lite.html"));
if (!page) { console.error("Trae solo-lite.html (Agent window) not found on the debug port: open Trae in its Agent/Solo window, not the IDE workbench"); process.exit(3); }
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((ok, no) => { ws.addEventListener("open", ok); ws.addEventListener("error", no); });
let seq = 0; const pend = new Map();
ws.addEventListener("message", (e) => { const m = JSON.parse(e.data); if (pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); } });
const call = (method, params = {}) => new Promise((ok, no) => {
  const id = ++seq; const t = setTimeout(() => no(new Error(`timeout ${method}`)), 30000);
  pend.set(id, (m) => { clearTimeout(t); m.error ? no(new Error(JSON.stringify(m.error))) : ok(m.result); });
  ws.send(JSON.stringify({ id, method, params }));
});
const ev = async (expression) => (await call("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true })).result.value;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
// Real mouse events: a synthetic element.click() does not open Trae's portals.
const clickXY = async (x, y) => { for (const type of ["mousePressed", "mouseReleased"]) await call("Input.dispatchMouseEvent", { type, x, y, button: "left", clickCount: 1 }); };
const pos = (sel, txt) => ev(`(()=>{const l=[...document.querySelectorAll(${JSON.stringify(sel)})].filter(e=>e.offsetParent!==null&&(e.innerText.trim()===${JSON.stringify(txt)}||e.placeholder===${JSON.stringify(txt)}));const e=l[l.length-1];if(!e)return null;const r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()`);
const typeInto = async (ph, text) => { const p = await pos("input", ph); if (!p) throw new Error(`field not found: ${ph}`); await clickXY(p.x, p.y); await sleep(150); await call("Input.insertText", { text }); await sleep(150); };
const formOpen = async () => !!(await pos("input", "Input Model ID"));
const rows = () => ev(`document.body.innerText.split("\\n").map(s=>s.trim()).filter(s=>s.startsWith("RiseGen ·"))`);

// Reach Settings -> Models (the model picker footer "Add Model" navigates there).
async function ensureModelsPage() {
  if (await pos("button", "Add Model")) return;
  if (!(await ev(`!!document.querySelector(".core-model-select-portal")`))) {
    const t = await ev(`(()=>{const r=document.querySelector(".core-model-select-trigger").getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()`);
    await clickXY(t.x, t.y); await sleep(1000);
  }
  const f = await ev(`(()=>{const e=document.querySelector(".core-model-select-footer-action");if(!e)return null;const r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()`);
  if (!f) throw new Error("model picker footer not found");
  await clickXY(f.x, f.y); await sleep(1500);
  if (!(await pos("button", "Add Model"))) throw new Error("Settings -> Models page did not open");
}

async function addModel(id) {
  if (!(await formOpen())) {
    const b = await pos("button", "Add Model"); await clickXY(b.x, b.y); await sleep(1200);
    const cm = await pos("div", "Custom Model") || { x: 741, y: 232 };
    await clickXY(cm.x, cm.y); await sleep(1200);
  }
  await typeInto("e.g. https://api.openai.com/v1", GATEWAY);
  await typeInto("Input Model ID", id);
  await typeInto("Input Display Name", `RiseGen · ${label} · ${id}`);
  await typeInto("Enter API Key", KEY);
  await save(["Save Directly", "Test and Add", "Add Model"]);
}

async function renameModel(id) {
  const rowText = JSON.stringify("RiseGen · " + id);
  const found = await ev(`(()=>{const el=[...document.querySelectorAll("*")].find(e=>e.children.length===0&&e.innerText&&e.innerText.trim()===${rowText});if(!el)return false;el.scrollIntoView({block:"center"});return true})()`);
  if (!found) throw new Error(`row not found: ${id}`);
  await sleep(500);
  const ry = await ev(`(()=>{const el=[...document.querySelectorAll("*")].find(e=>e.children.length===0&&e.innerText&&e.innerText.trim()===${rowText});const r=el.getBoundingClientRect();return r.y+r.height/2})()`);
  const width = await ev("window.innerWidth");
  await clickXY(width - 126, ry); await sleep(1500); // pencil icon in the Actions column
  if (!(await formOpen())) throw new Error(`edit dialog did not open: ${id}`);
  const f = await pos("input", "Input Display Name");
  await clickXY(f.x, f.y); await sleep(200);
  await call("Input.dispatchKeyEvent", { type: "keyDown", key: "a", code: "KeyA", modifiers: 2, commands: ["selectAll"] });
  await call("Input.dispatchKeyEvent", { type: "keyUp", key: "a", code: "KeyA", modifiers: 2 });
  await call("Input.insertText", { text: `RiseGen · ${label} · ${id}` }); await sleep(300);
  const v = await ev(`[...document.querySelectorAll("input")].find(e=>e.placeholder==="Input Display Name").value`);
  if (v !== `RiseGen · ${label} · ${id}`) throw new Error(`display name mismatch: ${v}`);
  await save(["Save Model", "Save Directly"]); // empty API key field = keep current key
}

async function save(buttons) {
  let b = null;
  for (const t of buttons) { b = await pos("button", t); if (b) break; }
  if (!b) throw new Error("save button not found");
  await clickXY(b.x, b.y); await sleep(5000);
  const sd = await pos("button", "Save Directly"); // connectivity test failed -> save without it
  if (sd) { await clickXY(sd.x, sd.y); await sleep(3000); }
  if (await formOpen()) throw new Error("dialog still open after save");
}

await call("Runtime.enable");
await ensureModelsPage();
const before = await rows();
const labelled = new Set(before.filter((s) => s.startsWith(`RiseGen · ${label} · `)).map((s) => s.split(" · ").slice(2).join(" · ")));
const plain = new Set(before.filter((s) => s.split(" · ").length === 2).map((s) => s.slice("RiseGen · ".length)));
const plan = wanted.map((id) => ({ id, action: labelled.has(id) ? "skip" : plain.has(id) ? "rename" : "add" }));
console.log(JSON.stringify({ provider, gateway: GATEWAY, plan }));
if (!dry) {
  for (const p of plan) {
    if (p.action === "add") await addModel(p.id);
    if (p.action === "rename") await renameModel(p.id);
  }
}
const after = await rows();
const inTrae = new Set(after.filter((s) => s.startsWith(`RiseGen · ${label} · `)).map((s) => s.split(" · ").slice(2).join(" · ")));
const missing = wanted.filter((id) => !inTrae.has(id));
console.log(JSON.stringify({ gateway_count: wanted.length, trae_labelled: inTrae.size, missing_in_trae: missing }));
ws.close();
process.exit(dry || !missing.length ? 0 : 1);
