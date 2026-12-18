let current = "acme-retail";
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));

async function api(path, opts) { const r = await fetch(path, opts); if (!r.ok) throw new Error(await r.text()); return r.json(); }
const post = (path, body) => api(path, {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(body)});

async function loadDeals() {
  const deals = await api('/api/deals');
  $('deals').innerHTML = deals.map(d =>
    `<button class="deal ${d.id===current?'sel':''}" data-id="${d.id}"><b>${esc(d.company)}</b>
     <span>${esc(d.contact)} · $${Number(d.value).toLocaleString()} · ${esc(d.stage)}</span><br>
     <span>${d.interactions_count} interactions · ${d.memories} memories</span></button>`).join('');
  document.querySelectorAll('.deal').forEach(el => el.onclick = () => { current = el.dataset.id; loadDeals(); loadDetail(); });
}
async function loadDetail() {
  const d = await api(`/api/deals/${current}`);
  $('dealHead').innerHTML = `<h2>${esc(d.company)}</h2>
    <span class="chip">${esc(d.contact)} — ${esc(d.role)}</span><span class="chip">$${Number(d.value).toLocaleString()}</span>
    <span class="chip">${esc(d.stage)}</span><span class="chip">Close: ${esc(d.close||'—')}</span>
    <span class="chip">bank_id: ${esc(d.id)}</span>`;
  $('timeline').innerHTML = d.interactions.map(i => `<div class="tl"><b>${esc(i.when_label)}</b> (${esc(i.kind)})<br>${esc(i.text)}</div>`).join('');
  $('memories').innerHTML = d.memories.map(f => `<div class="fact">${esc(f.text)}<br><small>${esc(f.when_label||f.context)}</small></div>`).join('') || '<p class="hint">No memories yet.</p>';
  $('events').innerHTML = [...d.events].reverse().map(e => `<div class="event"><code>${e.type}</code> ${esc(e.query.slice(0,60))} → ${e.hits} hit(s)</div>`).join('');
}
$('compareBtn').onclick = async () => {
  const q = $('compareQ').value; $('withMem').textContent = '…'; $('withoutMem').textContent = '…';
  const r = await post(`/api/deals/${current}/compare`, {question: q});
  $('withMem').textContent = r.with_memory.answer; $('withoutMem').textContent = r.without_memory.answer; loadDetail();
};
$('askBtn').onclick = async () => {
  const r = await post(`/api/deals/${current}/ask`, {question: $('askQ').value, use_memory: $('askMem').value === 'true'});
  $('askOut').textContent = r.answer;
  $('recalled').innerHTML = r.recalled.map(h => `<div>↩ recall: ${esc(h.text)}</div>`).join(''); loadDetail();
};
$('briefBtn').onclick = async () => { $('genOut').textContent = (await post(`/api/deals/${current}/brief`, {})).brief; };
$('followBtn').onclick = async () => { $('genOut').textContent = (await post(`/api/deals/${current}/followup`, {})).draft; };
$('addIx').onsubmit = async e => { e.preventDefault();
  const f = new FormData(e.target);
  await post(`/api/deals/${current}/interactions`, {kind: f.get('kind'), when_label: f.get('when_label'), text: f.get('text')});
  e.target.reset(); e.target.kind.value='Call notes'; e.target.when_label.value='Today'; loadDeals(); loadDetail(); };
$('newDeal').onsubmit = async e => { e.preventDefault(); const f = new FormData(e.target);
  const d = await post('/api/deals', {company: f.get('company'), contact: f.get('contact'), role: f.get('role'), value: Number(f.get('value')||0)});
  current = d.id; e.target.reset(); loadDeals(); loadDetail(); };

(async () => {
  const h = await api('/api/health');
  $('modeBadge').textContent = `memory: ${h.memory_mode} · llm: ${h.llm.includes('groq') ? 'Groq' : 'extractive'}`;
  await loadDeals(); await loadDetail();
  $('compareBtn').click();
})();
