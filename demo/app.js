import {$, esc} from './kit.js';
import {Server, buildPrompt} from './model.js';

let busy = false, turn = null, id = 0;
const log = (dir, msg, label) => {
  const d = document.createElement('details');
  d.className = 'msg ' + dir; d.open = $('#log').children.length < 1 || dir === 'in' && !!msg.error;
  d.innerHTML = `<summary><b>${dir === 'out' ? 'App → server' : 'Server → app'}</b> ${esc(label)}</summary><pre>${esc(JSON.stringify(msg, null, 2))}</pre>`;
  $('#log').append(d); $('#log').scrollTop = 1e6;
};
const server = new Server();
function call(method, params) {
  const req = {jsonrpc:'2.0', id:++id, method, ...(params ? {params} : {})};
  log('out', req, method + (params?.name ? ' · ' + params.name : params?.uri ? ' · ' + params.uri : ''));
  const res = server.handle(req);
  log('in', res, res.error ? 'error' : res.result.isError ? 'the tool failed' : 'result');
  return res.result ?? res;
}
const TRY = ['What does @report.pdf say?', 'What does the plan document say?', '/summarize plan.md', '/format spec.txt'];
$('#try').innerHTML = TRY.map(t => `<button class="btn" style="text-align:left">${t}</button>`).join('');
$('#hints').innerHTML = [...Object.keys(server.docs).map(d => `@${d} `), '/summarize plan.md', '/format spec.txt'].map(v => `<option value="${v}">`).join('');
const files = hit => $('#docs').innerHTML = Object.entries(server.docs).map(([k, v]) => `<details${k === hit ? ' open' : ''} class="doc"><summary>${k}</summary><small style="white-space:pre-wrap">${esc(v)}</small></details>`).join('');

function send(q) {
  $('#log').innerHTML = '';
  let prompt;
  try { prompt = buildPrompt(q, call); } catch (e) { turn = null; $('#seen').textContent = e.message; $('#act').innerHTML = ''; $('#state').textContent = 'the app stopped here'; return; }
  const tools = call('tools/list').tools;
  turn = {q, tools, seen:[['The app sends you', prompt.trim().replace(/^ {4,8}/gm, '')]], used:0};
  show();
}
function show(done) {
  $('#seen').innerHTML = turn.seen.map(([h, t], i) => `<b style="color:${h.startsWith('You') ? 'var(--accent)' : 'var(--text)'}">${esc(h)}</b>\n${esc(t)}`).join('\n\n');
  $('#seen').scrollTop = turn.seen.length > 1 ? 1e6 : 0;
  $('#state').textContent = done ? 'answered' : 'your move';
  if (done) { $('#act').innerHTML = '<p>That is the whole loop. Pick another question on the left.</p>'; return; }
  const doc = Object.keys(server.docs).find(d => turn.q.includes(d)) ?? (/plan/i.test(turn.q) ? 'plan.md' : 'report.pdf');
  $('#act').innerHTML = `<div class="btns">${turn.tools.map(t => `<button class="btn" data-tool="${t.name}" title="${esc(t.description)}">Use ${t.name}</button>`).join('')}<button class="btn" data-tool="">Answer the user</button><button class="btn main" id="auto">Show me a good move</button></div><form id="form" hidden></form>`;
  $('#act').onclick = e => { const b = e.target.closest('[data-tool]'); if (b) form(b.dataset.tool, doc); else if (e.target.id === 'auto') auto(doc); };
}
function form(name, doc, fill = {}) {
  const f = $('#form'), t = turn.tools.find(t => t.name === name); f.hidden = false; f.style = 'display:grid;gap:8px';
  const fields = t ? Object.entries(t.inputSchema.properties) : [['answer', {description:'What the user will read'}]];
  f.innerHTML = fields.map(([k, s]) => `<label class="f" style="grid-template-columns:1fr">${k} <small>${esc(s.description)}</small>${k === 'doc_id' ? `<input type="text" name="${k}" value="${esc(fill[k] ?? doc)}">` : `<textarea name="${k}" rows="2">${esc(fill[k] ?? '')}</textarea>`}</label>`).join('') + `<button class="btn main">${t ? 'Send the request' : 'Send the answer'}</button>`;
  f.querySelector('input,textarea').focus();
  f.onsubmit = e => { e.preventDefault(); const v = Object.fromEntries(new FormData(f)); go(name, v); };
}
function go(name, v) {
  if (!name) { turn.seen.push(['You answer', v.answer || '(nothing)']); show(true); return; }
  const r = call('tools/call', {name, arguments:v}); turn.used++;
  turn.seen.push([`You call ${name}`, Object.entries(v).map(([k, x]) => `${k}: ${x}`).join('\n')], [r.isError ? 'The server reports an error' : 'The server returns', r.content.map(c => c.text).join('\n')]);
  files(v.doc_id); show();
}
function auto(doc) {
  const text = server.docs[doc], format = turn.q.startsWith('/format'), known = turn.seen.some(([, t]) => t.includes(text));
  if (!known) return go('read_doc_contents', {doc_id:doc});
  if (format && !text.startsWith('# ')) return go('edit_document', {doc_id:doc, old_str:text, new_str:`# ${doc.split('.')[0][0].toUpperCase() + doc.split('.')[0].slice(1)}\n\n- ${text}`});
  go('', {answer:format ? text : text.replace(/^# .*\n+- /, '')});
}
$('#try').onclick = e => { const b = e.target.closest('button'); if (b) send(b.textContent); };
$('#f').onsubmit = e => { e.preventDefault(); const q = $('#q').value.trim(); if (q) send(q); };
$('#wipe').onclick = () => $('#log').innerHTML = '';
files(); send(TRY[1]);
