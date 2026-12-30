// Version-specific editorial controls. All HTML data is escaped by the caller.
const words = {
  title: '\u0412\u044b\u043f\u0443\u0441\u043a \u043b\u0435\u043a\u0446\u0438\u0439',
  topic: '\u0422\u0435\u043c\u0430', all: '\u0412\u0441\u0435 \u0442\u0435\u043c\u044b',
  open: '\u041f\u0440\u043e\u0432\u0435\u0440\u0438\u0442\u044c', reason: '\u041e\u0441\u043d\u043e\u0432\u0430\u043d\u0438\u0435 \u0440\u0435\u0448\u0435\u043d\u0438\u044f',
  sync: '\u0421\u043e\u0437\u0434\u0430\u0442\u044c \u0432\u0435\u0440\u0441\u0438\u044e \u0438\u0437 \u043a\u043e\u0434\u0430',
  submit: '\u041d\u0430 \u043f\u0440\u043e\u0432\u0435\u0440\u043a\u0443', back: '\u041d\u0430 \u0434\u043e\u0440\u0430\u0431\u043e\u0442\u043a\u0443',
  withdraw: '\u041e\u0442\u043e\u0437\u0432\u0430\u0442\u044c', publish: '\u041e\u043f\u0443\u0431\u043b\u0438\u043a\u043e\u0432\u0430\u0442\u044c',
  save: '\u0421\u043e\u0445\u0440\u0430\u043d\u0438\u0442\u044c', speech: '\u0422\u0435\u043a\u0441\u0442 \u0434\u0438\u043a\u0442\u043e\u0440\u0430',
  slide: '\u0421\u043b\u0430\u0439\u0434 \u0438 \u043f\u0440\u0438\u043c\u0435\u0440\u044b', sources: '\u0418\u0441\u0442\u043e\u0447\u043d\u0438\u043a\u0438 \u0438 \u043f\u0440\u0430\u0432\u0430',
  diff: '\u0418\u0437\u043c\u0435\u043d\u0435\u043d\u0438\u044f', history: '\u0416\u0443\u0440\u043d\u0430\u043b \u0440\u0435\u0448\u0435\u043d\u0438\u0439',
};
const states = {missing:'\u041d\u0435\u0442 \u0432\u0435\u0440\u0441\u0438\u0438', draft:'\u0427\u0435\u0440\u043d\u043e\u0432\u0438\u043a', stale:'\u0418\u0441\u0445\u043e\u0434\u043d\u0438\u043a \u0438\u0437\u043c\u0435\u043d\u0451\u043d', submitted:'\u041d\u0430 \u043f\u0440\u043e\u0432\u0435\u0440\u043a\u0435', reviewed:'\u041f\u0440\u043e\u0432\u0435\u0440\u0435\u043d\u043e', published:'\u041e\u043f\u0443\u0431\u043b\u0438\u043a\u043e\u0432\u0430\u043d\u043e', rejected:'\u041e\u0442\u043a\u043b\u043e\u043d\u0435\u043d\u043e', withdrawn:'\u041e\u0442\u043e\u0437\u0432\u0430\u043d\u043e'};
const channels = {free_practice:'\u0422\u0435\u043a\u0441\u0442',audio:'\u041e\u0437\u0432\u0443\u0447\u043a\u0430',external_ai:'\u0412\u043d\u0435\u0448\u043d\u0438\u0439 \u0418\u0418',assessment:'\u041a\u043e\u043d\u0442\u0440\u043e\u043b\u044c\u043d\u0430\u044f',exam:'\u041f\u0440\u043e\u0431\u043d\u0438\u043a',parent:'\u0420\u043e\u0434\u0438\u0442\u0435\u043b\u044c',public_demo:'\u041f\u0443\u0431\u043b\u0438\u0447\u043d\u043e\u0435 \u0434\u0435\u043c\u043e',paid_practice:'\u041f\u043b\u0430\u0442\u043d\u0430\u044f \u043f\u0440\u0430\u043a\u0442\u0438\u043a\u0430',download:'\u0421\u043a\u0430\u0447\u0438\u0432\u0430\u043d\u0438\u0435'};

export async function loadContentReview(state, api) {
  const params = new URLSearchParams({offset: String(state.contentOffset || 0), limit:'20'});
  if (state.contentTopic) params.set('topic_id', state.contentTopic);
  state.contentQueue = await api('/api/admin/lectures?' + params);
}

export function renderContentReview(state, esc, renderBoard) {
  const q = state.contentQueue, d = state.contentDetail;
  if (!q) return `<section class="card"><h2>${words.title}</h2><p>\u0417\u0430\u0433\u0440\u0443\u0437\u043a\u0430...</p></section>`;
  const pre = value => `<pre class="content-review-pre">${esc(typeof value === 'string' ? value : JSON.stringify(value, null, 2))}</pre>`;
  const reason = `<div class="field"><label>${words.reason}<textarea name="reason" minlength="3" maxlength="1000" required rows="2"></textarea></label></div>`;
  const decision = (action, label, enabled=true) => `<button class="btn btn-soft btn-sm" type="submit" name="action" value="${action}" ${enabled?'':'disabled'}>${label}</button>`;
  const editable = d && d.source_matches && d.state !== 'withdrawn';
  return `<section class="card"><h2>${words.title}</h2><p class="small muted">\u041e\u0434\u043e\u0431\u0440\u0435\u043d\u0438\u0435 \u043e\u0442\u043d\u043e\u0441\u0438\u0442\u0441\u044f \u043a \u0442\u043e\u0447\u043d\u043e\u0439 \u0432\u0435\u0440\u0441\u0438\u0438. \u041f\u0440\u0430\u0432\u0430 \u043d\u0435 \u043f\u0435\u0440\u0435\u043d\u043e\u0441\u044f\u0442\u0441\u044f \u043d\u0430 \u043d\u043e\u0432\u044b\u0439 \u0442\u0435\u043a\u0441\u0442 \u0438\u043b\u0438 \u0434\u0440\u0443\u0433\u043e\u0439 \u043a\u0430\u043d\u0430\u043b.</p>
    <form id="content-filter-form" class="content-review-flex"><label>${words.topic}<select name="topic_id"><option value="">${words.all}</option>${q.topics.map(t=>`<option value="${esc(t.id)}" ${state.contentTopic===t.id?'selected':''}>${esc(t.id)}: ${esc(t.title)}</option>`).join('')}</select></label><button class="btn btn-primary" type="submit">${words.open}</button></form>
    <p class="small muted">${q.offset+1} - ${Math.min(q.offset+q.limit,q.total)} / ${q.total}</p>
    <div class="content-review-list">${q.items.map(row=>`<article><div><b>${esc(row.topic_title)}</b><p>${esc(row.title)} <span class="chip">${esc(states[row.state]||row.state)}</span></p><small>${esc(row.segment_id)} / v${row.revision||'-'}</small></div><button class="btn btn-soft btn-sm" data-content-action="inspect" data-segment="${esc(row.segment_id)}">${words.open}</button></article>`).join('')}</div>
    <div class="content-review-flex"><button class="btn btn-soft" data-content-action="previous" ${q.offset?'':'disabled'}>\u041d\u0430\u0437\u0430\u0434</button><button class="btn btn-soft" data-content-action="next" ${q.offset+q.limit<q.total?'':'disabled'}>\u0414\u0430\u043b\u0435\u0435</button></div></section>
    ${!d?'':`<section class="card" id="content-review-detail"><h3>${esc(d.topic_title)} / ${esc(d.title)}</h3><p><b>${esc(states[d.state]||d.state)}</b> / ID ${d.version_id||'-'} / v${d.revision||'-'}</p><small class="content-review-hash">SHA-256: ${esc(d.source_sha256)}</small>
      <h4>${words.speech}</h4>${pre(d.payload.speech||d.payload.text||'')}
      <details open><summary>${words.slide}</summary>${renderBoard?renderBoard(d.payload,{id:d.topic_id,subject:d.topic_id.includes("inf")?"inf":"math"},0):""}<details><summary>JSON</summary>${pre(d.payload)}</details></details>
      <details><summary>${words.diff}</summary>${pre(d.diff||'\u0411\u0435\u0437 \u0438\u0437\u043c\u0435\u043d\u0435\u043d\u0438\u0439')}</details>
      <details><summary>${words.sources}</summary>${pre(d.rights)}</details>
      <h4>\u0414\u043e\u043f\u0443\u0441\u043a \u043f\u043e \u043a\u0430\u043d\u0430\u043b\u0430\u043c</h4>
      <div class="content-review-list">${Object.entries(d.channels).map(([k,v])=>`<article><div><b>${esc(channels[k]||k)}</b><p>${v.released?'\u041e\u043f\u0443\u0431\u043b\u0438\u043a\u043e\u0432\u0430\u043d\u043e':v.can_publish?'\u041c\u043e\u0436\u043d\u043e \u0432\u044b\u043f\u0443\u0441\u0442\u0438\u0442\u044c':esc(v.reason)}</p></div></article>`).join('')}</div>
      <form id="content-decision-form">${reason}<div class="content-review-flex">
        ${decision('sync',words.sync,!d.source_matches)}${decision('submit',words.submit,editable)}${decision('return',words.back,editable)}${decision('withdraw',words.withdraw,!!d.version_id&&d.state!=='withdrawn')}
      </div><div class="field-row"><label>\u041f\u0440\u043e\u0432\u0435\u0440\u043a\u0430<select name="domain"><option value="subject">\u041c\u0435\u0442\u043e\u0434\u0438\u0441\u0442</option><option value="editorial">\u0420\u0435\u0434\u0430\u043a\u0442\u043e\u0440</option><option value="audio">\u041e\u0437\u0432\u0443\u0447\u043a\u0430</option></select></label><label>\u0420\u0435\u0448\u0435\u043d\u0438\u0435<select name="decision"><option value="reviewed">\u041f\u0440\u043e\u0432\u0435\u0440\u0435\u043d\u043e</option><option value="rejected">\u041e\u0442\u043a\u043b\u043e\u043d\u0435\u043d\u043e</option></select></label></div>${decision('review',words.save,editable&&d.state!=='draft')}
      <div class="field"><label>\u041a\u0430\u043d\u0430\u043b<select name="channel">${Object.entries(d.channels).map(([k,v])=>`<option value="${k}" ${v.can_publish?'':'disabled'}>${esc(channels[k]||k)}</option>`).join('')}</select></label></div>${decision('publish',words.publish,editable&&Object.values(d.channels).some(v=>v.can_publish))}</form>
      ${!editable?'':`<details><summary>\u041d\u043e\u0432\u043e\u0435 \u0440\u0435\u0448\u0435\u043d\u0438\u0435 \u043f\u043e \u043f\u0440\u0430\u0432\u0430\u043c</summary><p class="small muted">\u041d\u0443\u0436\u043d\u044b \u0440\u0435\u0430\u043b\u044c\u043d\u044b\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u0438\u044f. \u0417\u0430\u043c\u0435\u043d\u0430 \u0440\u0435\u0448\u0435\u043d\u0438\u044f \u0437\u0430\u043a\u0440\u044b\u0432\u0430\u0435\u0442 \u043f\u0440\u0435\u0436\u043d\u0438\u0435 \u0432\u044b\u043f\u0443\u0441\u043a\u0438.</p><form id="content-rights-form"><label>\u0421\u0442\u0430\u0442\u0443\u0441<select name="rights_status"><option value="reviewing">reviewing</option><option value="approved">approved</option><option value="limited">limited</option><option value="rejected">rejected</option><option value="revoked">revoked</option></select></label><label>\u041e\u0441\u043d\u043e\u0432\u0430\u043d\u0438\u0435<select name="basis_type">${['self_created','ai_assisted','editorial_rework','employee_work','commissioned_work','licensed_content','unprotected_method','public_domain','statutory_exception'].map(k=>`<option>${k}</option>`).join('')}</select></label>
      ${['holder','agreement_ref','owner_declaration_ref','creation_date','source_commit','evidence_ref','human_contribution','review_date','reviewer_id','attribution_text'].map(k=>`<div class="field"><label>${k}<input name="${k}" maxlength="${k==='human_contribution'?2000:160}" ${k==='holder'?'required':''}></label></div>`).join('')}
      <label>\u0422\u0435\u0440\u0440\u0438\u0442\u043e\u0440\u0438\u044f<select name="territory"><option>RU</option><option>WORLD</option></select></label><label>\u0421\u0440\u043e\u043a<select name="term_type"><option value="unknown">unknown</option><option value="perpetual">perpetual</option><option value="fixed">fixed</option></select></label><div class="field"><label>valid_until (ISO-8601)<input name="valid_until" placeholder="2027-12-31T23:59:59Z"></label></div>
      <fieldset><legend>\u0420\u0430\u0437\u0440\u0435\u0448\u0451\u043d\u043d\u044b\u0435 \u043a\u0430\u043d\u0430\u043b\u044b</legend>${Object.entries(channels).map(([k,v])=>`<label class="content-review-check"><input type="checkbox" name="allowed_channels" value="${k}">${esc(v)}</label>`).join('')}</fieldset>
      <label class="content-review-check"><input type="checkbox" name="commercial">commercial: \u0440\u0430\u0437\u0440\u0435\u0448\u0435\u043d\u043e \u0441\u0442\u0440\u043e\u0433\u0438\u043c \u043f\u0440\u0430\u0432\u043e\u0432\u044b\u043c \u0440\u0435\u0436\u0438\u043c\u043e\u043c</label><label class="content-review-check"><input type="checkbox" name="external_ai_allowed">external_ai_allowed: \u044f\u0432\u043d\u043e\u0435 \u0440\u0430\u0437\u0440\u0435\u0448\u0435\u043d\u0438\u0435 \u043f\u0435\u0440\u0435\u0434\u0430\u0447\u0438</label>${reason}<button class="btn btn-primary" type="submit">${words.save}</button></form></details>`}
      <details><summary>${words.history}</summary>${pre(d.history)}</details></section>`}`;
}

export async function contentAction(button, state, api) {
  const action = button.dataset.contentAction;
  if (action === 'inspect') state.contentDetail = await api('/api/admin/lectures/segments/' + encodeURIComponent(button.dataset.segment));
  else {
    state.contentOffset = Math.max(0, (state.contentOffset||0) + (action === 'next' ? 20 : -20));
    await loadContentReview(state, api);
  }
}

export async function contentSubmit(form, submitter, state, api) {
  const data = new FormData(form);
  if (form.id === 'content-filter-form') {
    state.contentTopic = String(data.get('topic_id')||''); state.contentOffset = 0; state.contentDetail = null;
    await loadContentReview(state, api); return;
  }
  const d = state.contentDetail;
  if (!d) throw new Error('Reload the review queue.');
  let body, path;
  if (form.id === 'content-rights-form') {
    body = Object.fromEntries(data.entries());
    body.allowed_channels = data.getAll('allowed_channels');
    body.commercial = data.has('commercial'); body.external_ai_allowed = data.has('external_ai_allowed');
    for (const k of Object.keys(body)) if (body[k]==='') body[k] = null;
    path = `/api/admin/lectures/versions/${d.version_id}/rights`;
  } else {
    const action = submitter?.value;
    if (!action) return;
    body = {reason:String(data.get('reason')||'').trim()};
    path = `/api/admin/lectures/versions/${d.version_id}/${action}`;
    if (action === 'sync') { path = '/api/admin/lectures/segments/' + encodeURIComponent(d.segment_id) + '/sync'; body.expected_version_id = d.version_id; }
    if (action === 'review') {body.domain=data.get('domain'); body.decision=data.get('decision');}
    if (action === 'publish') body.channel=data.get('channel');
    if (['withdraw','publish','return'].includes(action) && !confirm(words[action==='return'?'back':action] + '?')) return;
  }
  await api(path,{method:'POST',body});
  state.contentDetail = await api('/api/admin/lectures/segments/' + encodeURIComponent(d.segment_id));
  await loadContentReview(state, api);
}
