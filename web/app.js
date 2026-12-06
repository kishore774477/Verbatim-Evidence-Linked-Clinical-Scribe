document.querySelectorAll('.tab-btn').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.tab-btn').forEach((b) => b.classList.remove('active'));
    document.querySelectorAll('.tab-panel').forEach((p) => p.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById(`tab-${btn.dataset.tab}`).classList.add('active');
    if (btn.dataset.tab === 'accuracy') loadSweep();
  });
});

const thresholdSlider = document.getElementById('thresholdSlider');
const thresholdVal = document.getElementById('thresholdVal');
thresholdSlider.addEventListener('input', () => { thresholdVal.textContent = thresholdSlider.value; });

async function loadMeta() {
  const r = await fetch('/api/meta');
  const meta = await r.json();
  const sel = document.getElementById('caseSelect');
  sel.innerHTML = meta.cases.map((c) => `<option value="${c.case_id}">${c.title}</option>`).join('');
  thresholdSlider.value = meta.default_threshold;
  thresholdVal.textContent = meta.default_threshold;
}

async function loadCase() {
  const caseId = document.getElementById('caseSelect').value;
  const nHall = document.getElementById('hallSelect').value;
  const threshold = thresholdSlider.value;
  const r = await fetch(`/api/case/${caseId}?n_hallucinations=${nHall}&threshold=${threshold}`);
  const data = await r.json();
  renderTranscript(data.utterances);
  renderNote(data.note);
}

function renderTranscript(utterances) {
  const el = document.getElementById('transcript');
  el.innerHTML = utterances.map((u) => `
    <div class="utt ${u.speaker.toLowerCase()}" data-idx="${u.idx}">
      <span class="speaker">${u.speaker} <span class="time">${u.start}s - ${u.end}s</span></span>
      ${u.text}
    </div>`).join('');
}

function renderNote(sentences) {
  const el = document.getElementById('note');
  el.innerHTML = sentences.map((s, i) => {
    const cls = s.supported ? '' : 'unsupported';
    const tag = s.supported
      ? `[${s.section}] linked to utterance #${s.best_utterance_idx}`
      : `[${s.section}] NOT SUPPORTED by transcript`;
    return `<div class="sentence ${cls}" data-link="${s.best_utterance_idx}">
      <span class="tag">${tag}<span class="score">score ${s.score}</span></span>
      ${s.text}
    </div>`;
  }).join('');
  el.querySelectorAll('.sentence').forEach((node) => {
    node.addEventListener('click', () => {
      document.querySelectorAll('.utt').forEach((u) => u.classList.remove('highlight'));
      const idx = node.dataset.link;
      if (idx !== '-1') {
        const target = document.querySelector(`.utt[data-idx="${idx}"]`);
        if (target) {
          target.classList.add('highlight');
          target.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
      }
    });
  });
}

async function loadSweep() {
  const out = document.getElementById('sweepOut');
  const r = await fetch('/api/sweep');
  const data = await r.json();
  const rows = data.thresholds.map((row) => `
    <tr class="${row.threshold === data.best_threshold ? 'best-row' : ''}">
      <td>${row.threshold}</td><td>${row.tp}</td><td>${row.fp}</td><td>${row.fn}</td><td>${row.tn}</td>
      <td>${row.precision}</td><td>${row.recall}</td><td>${row.f1}</td><td>${(row.faithful_false_positive_rate * 100).toFixed(1)}%</td>
    </tr>`).join('');
  out.innerHTML = `
    <div class="metric-row">
      <div class="metric good"><div class="v">${data.best_threshold}</div><div class="k">best threshold (by F1)</div></div>
      <div class="metric"><div class="v">${data.faithful_sentences_checked}</div><div class="k">faithful sentences checked</div></div>
    </div>
    <table>
      <thead><tr><th>Threshold</th><th>TP</th><th>FP</th><th>FN</th><th>TN</th><th>Precision</th><th>Recall</th><th>F1</th><th>FP rate on faithful notes</th></tr></thead>
      <tbody>${rows}</tbody>
    </table>
    <p class="hint">A higher threshold looks "stricter" but the FP-rate-on-faithful-notes column shows it actually flags more real, faithful sentences as unsupported.</p>
  `;
}

document.getElementById('btnLoad').addEventListener('click', loadCase);
loadMeta().then(loadCase);
