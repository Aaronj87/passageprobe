"use strict";
/* PassageProbe UI. All document and answer text is rendered through
   textContent or esc(): uploaded content is untrusted data. */
const $ = (sel) => document.querySelector(sel);
function esc(s) {
  return String(s == null ? "" : s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}
async function api(path, opts) {
  const res = await fetch(path, opts);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || ("HTTP " + res.status));
  return data;
}
function cfg() {
  return {
    chunk_size: parseInt($("#cfgChunk").value, 10),
    overlap: parseInt($("#cfgOverlap").value, 10),
    k: parseInt($("#cfgK").value, 10),
  };
}
let lastResult = null;
let dataset = null;

/* ---------- theme ---------- */
$("#themeBtn").addEventListener("click", () => {
  const html = document.documentElement;
  html.dataset.theme = html.dataset.theme === "dark" ? "light" : "dark";
});

/* ---------- tabs ---------- */
document.querySelectorAll(".tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    $("#tab-" + btn.dataset.tab).classList.add("active");
  });
});

/* ---------- library ---------- */
async function refreshDocs() {
  const data = await api("/api/documents");
  const list = $("#docList");
  list.innerHTML = "";
  const sel = $("#chunkDocSelect");
  sel.innerHTML = "";
  data.documents.forEach((d) => {
    const li = document.createElement("li");
    li.textContent = `${d.name} — ${d.source_type}, ${d.char_count} chars, ${d.word_count} words`;
    li.addEventListener("click", () => showDoc(d.id));
    list.appendChild(li);
    const opt = document.createElement("option");
    opt.value = d.id; opt.textContent = d.name;
    sel.appendChild(opt);
  });
}
async function showDoc(id) {
  const doc = await api("/api/documents/" + id);
  $("#docMeta").textContent =
    `${doc.name} · ${doc.source_type} · ${doc.char_count} characters · ${doc.word_count} words` +
    (doc.pages ? ` · ${doc.pages.length} pages` : "");
  const pages = $("#docPages");
  pages.innerHTML = "";
  if (doc.pages) {
    doc.pages.forEach((p, i) => {
      const div = document.createElement("div");
      div.innerHTML = `<h4>Page ${i + 1}</h4>`;
      const pre = document.createElement("pre");
      pre.className = "doc-text"; pre.textContent = p;
      div.appendChild(pre); pages.appendChild(div);
    });
    $("#docText").textContent = "";
  } else {
    $("#docText").textContent = doc.text;
  }
}
$("#uploadForm").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const file = $("#uploadFile").files[0];
  if (!file) return;
  const form = new FormData();
  form.append("file", file);
  try {
    await api("/api/documents", { method: "POST", body: form });
    $("#uploadMsg").textContent = "Uploaded and extracted: " + file.name;
    refreshDocs();
  } catch (err) {
    $("#uploadMsg").textContent = "Upload failed: " + err.message;
  }
});

/* ---------- demo ---------- */
$("#seedBtn").addEventListener("click", async () => {
  const data = await api("/api/demo/seed", { method: "POST" });
  dataset = data.dataset;
  const sel = $("#demoQuestionSelect");
  sel.innerHTML = '<option value="">Demo questions…</option>';
  dataset.questions.forEach((q) => {
    const opt = document.createElement("option");
    opt.value = q.id; opt.textContent = q.question;
    sel.appendChild(opt);
  });
  await refreshDocs();
  $("#seedBtn").textContent = data.added.length
    ? `Demo loaded (${data.added.length} documents added)`
    : "Demo already loaded";
});
$("#demoQuestionSelect").addEventListener("change", (ev) => {
  const q = (dataset ? dataset.questions : []).find((x) => x.id === ev.target.value);
  if (q) $("#queryInput").value = q.question;
});

/* ---------- chunk explorer ---------- */
$("#chunkLoadBtn").addEventListener("click", async () => {
  const id = $("#chunkDocSelect").value;
  if (!id) return;
  const c = cfg();
  const data = await api(`/api/documents/${id}/chunks?chunk_size=${c.chunk_size}&overlap=${c.overlap}`);
  const grid = $("#chunkGrid");
  grid.innerHTML = "";
  const retrieved = new Set(lastResult ? lastResult.results.map((r) => r.chunk_id) : []);
  data.chunks.forEach((chunk) => {
    const card = document.createElement("div");
    card.className = "chunk-card" + (retrieved.has(chunk.id) ? " retrieved" : "");
    card.innerHTML = `<div class="meta">#${chunk.idx} · chars ${chunk.start}-${chunk.end} · ${chunk.text.length} chars</div>`;
    const body = document.createElement("div");
    body.textContent = chunk.text;
    card.appendChild(body);
    card.addEventListener("click", () => {
      $("#chunkDetail").textContent =
        `Chunk ${chunk.idx} of ${chunk.document_name} (chars ${chunk.start}-${chunk.end}):\n\n${chunk.text}`;
    });
    grid.appendChild(card);
  });
});

/* ---------- query lab ---------- */
function renderStages(stages) {
  const pipe = $("#pipeline");
  pipe.innerHTML = "";
  stages.forEach((s, i) => {
    if (i > 0) {
      const arrow = document.createElement("span");
      arrow.className = "stage-arrow"; arrow.textContent = "→";
      pipe.appendChild(arrow);
    }
    const div = document.createElement("div");
    div.className = "stage";
    div.innerHTML = `<b>${esc(s.stage)}</b>${esc(s.ms)} ms · ${esc(s.detail)}`;
    pipe.appendChild(div);
  });
}
function renderResult(result) {
  lastResult = result;
  renderStages(result.stages);
  const rel = new Set(result.relevant_chunk_ids || []);
  const list = $("#resultsList");
  list.innerHTML = "";
  const maxScore = Math.max(0.0001, ...result.results.map((r) => r.score));
  result.results.forEach((r) => {
    const card = document.createElement("div");
    card.className = "result-card" + (rel.has(r.chunk_id) ? " relevant" : "");
    card.innerHTML =
      `<div class="meta">#${r.rank} · ${esc(r.document_name)} · chunk ${r.idx} · score ${r.score} (bm25 ${r.bm25}, cosine ${r.cosine})` +
      (rel.has(r.chunk_id) ? " · LABELED RELEVANT" : "") + `</div>` +
      `<div class="scorebar"><div style="width:${Math.round((r.score / maxScore) * 100)}%"></div></div>`;
    const body = document.createElement("div");
    body.textContent = r.text;
    card.appendChild(body);
    list.appendChild(card);
  });
  $("#contextBox").textContent = result.context;
  $("#answerModeLabel").textContent = result.answer_mode;
  const box = $("#answerBox");
  box.innerHTML = "";
  result.claims.forEach((claim, i) => {
    const span = document.createElement("span");
    span.className = "claim" + (claim.supported ? "" : " unsupported");
    span.textContent = claim.claim + " ";
    span.title = claim.supported ? "Supported — click to inspect source" : "Potentially unsupported — click to inspect";
    span.addEventListener("click", () => {
      const src = claim.best_chunk != null ? result.results[claim.best_chunk] : null;
      $("#claimDetail").innerHTML =
        `<div class="result-card"><div class="meta">claim ${i + 1} · support ${claim.support}` +
        (claim.supported ? "" : " · POTENTIALLY UNSUPPORTED") + `</div>` +
        (src
          ? `<div>Best matching passage: ${esc(src.document_name)}, chunk ${src.idx}</div>`
          : "<div>No passage available.</div>") + `</div>`;
      if (src) {
        const pre = document.createElement("pre");
        pre.className = "doc-text"; pre.textContent = src.text;
        $("#claimDetail").firstChild.appendChild(pre);
      }
    });
    box.appendChild(span);
  });
  const findings = $("#findingsList");
  findings.innerHTML = "";
  if (!result.findings.length) {
    findings.innerHTML = '<p class="hint">No findings. Nothing suspicious was detected in this run.</p>';
  }
  result.findings.forEach((f) => {
    const div = document.createElement("div");
    div.className = "finding " + f.level;
    div.innerHTML = `<span class="lvl">${esc(f.level)}</span>`;
    const msg = document.createElement("span");
    msg.textContent = f.message;
    div.appendChild(msg);
    findings.appendChild(div);
  });
  const m = result.metrics;
  $("#metricsBox").innerHTML = m
    ? `<table><tr><th>Precision@K</th><th>Recall@K</th><th>MRR</th><th>Citation coverage</th><th>Reference passage coverage</th><th>Latency</th></tr>` +
      `<tr><td>${fmt(m.precision_at_k)}</td><td>${fmt(m.recall_at_k)}</td><td>${fmt(m.mrr)}</td><td>${fmt(m.citation_coverage)}</td><td>${fmt(m.reference_passage_coverage)}</td><td>${fmt(m.latency_ms)} ms</td></tr></table>` +
      `<p class="hint">Reference passage coverage is the share of labeled relevant passages that reached the assembled context. It is reported under that name, not as a general answer-correctness judgment.</p>`
    : "No evaluation labels attached to this query.";
}
function fmt(v) { return v == null ? "n/a" : (typeof v === "number" ? v.toFixed(4) : v); }

$("#queryBtn").addEventListener("click", async () => {
  const qid = $("#demoQuestionSelect").value;
  const payload = Object.assign(cfg(), {
    query: $("#queryInput").value,
    strategy: $("#cfgStrategy").value,
    answer_mode: $("#cfgAnswerMode").value,
  });
  if (qid) payload.eval_question_id = qid;
  try {
    renderResult(await api("/api/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }));
  } catch (err) {
    alert("Query failed: " + err.message);
  }
});

/* ---------- arena ---------- */
$("#arenaBtn").addEventListener("click", async () => {
  const payload = Object.assign(cfg(), { query: $("#arenaInput").value });
  const qid = $("#demoQuestionSelect").value;
  if (qid && dataset && dataset.questions.find((q) => q.question === $("#arenaInput").value)) {
    payload.eval_question_id = qid;
  }
  try {
    const data = await api("/api/arena", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const cols = $("#arenaCols");
    cols.innerHTML = "";
    const sets = {};
    Object.entries(data).forEach(([strategy, result]) => {
      sets[strategy] = new Set(result.results.map((r) => r.chunk_id));
      const col = document.createElement("div");
      col.className = "arena-col";
      const m = result.metrics;
      col.innerHTML = `<h3>${esc(strategy)}</h3><p class="hint">latency ${result.latency_ms} ms` +
        (m ? ` · P@K ${fmt(m.precision_at_k)} · R@K ${fmt(m.recall_at_k)} · MRR ${fmt(m.mrr)}` : "") + `</p>`;
      result.results.forEach((r) => {
        const card = document.createElement("div");
        card.className = "result-card";
        card.innerHTML = `<div class="meta">#${r.rank} · ${esc(r.document_name)} · chunk ${r.idx} · score ${r.score}</div>`;
        const body = document.createElement("div");
        body.textContent = r.text.slice(0, 220);
        card.appendChild(body);
        col.appendChild(card);
      });
      cols.appendChild(col);
    });
    const overlap = document.createElement("p");
    overlap.className = "hint";
    overlap.textContent =
      `Top-${payload.k} overlap: BM25∩semantic ${[...sets.bm25].filter((x) => sets.semantic.has(x)).length}, ` +
      `BM25∩hybrid ${[...sets.bm25].filter((x) => sets.hybrid.has(x)).length}, ` +
      `semantic∩hybrid ${[...sets.semantic].filter((x) => sets.hybrid.has(x)).length} chunks.`;
    cols.appendChild(overlap);
  } catch (err) {
    alert("Arena failed: " + err.message);
  }
});

/* ---------- citations ---------- */
$("#citeBtn").addEventListener("click", async () => {
  if (!lastResult) { alert("Run a query in the Query Lab first."); return; }
  const data = await api("/api/citations", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ answer: $("#citeAnswer").value, chunks: lastResult.results }),
  });
  const box = $("#citeResults");
  box.innerHTML = "";
  data.claims.forEach((c) => {
    const div = document.createElement("div");
    div.className = "finding " + (c.supported ? "VERIFIED" : "SUSPECTED");
    div.innerHTML = `<span class="lvl">${c.supported ? "SUPPORTED" : "UNSUPPORTED?"}</span>`;
    const msg = document.createElement("span");
    msg.textContent = `${c.claim} (support ${c.support}` +
      (c.best_chunk != null ? `, best passage #${c.best_chunk + 1}` : "") + ")";
    div.appendChild(msg);
    box.appendChild(div);
  });
});

/* ---------- evaluation ---------- */
$("#evalRunBtn").addEventListener("click", async () => {
  $("#evalMsg").textContent = "Running evaluation…";
  const configs = [];
  [{ chunk_size: 300, overlap: 40 }, { chunk_size: 500, overlap: 80 }, { chunk_size: 900, overlap: 120 }]
    .forEach((c) => ["bm25", "semantic", "hybrid"].forEach((s) =>
      configs.push({ chunk_size: c.chunk_size, overlap: c.overlap, strategy: s, k: 5 })));
  try {
    await api("/api/eval/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ configs }),
    });
    $("#evalMsg").textContent = "Evaluation complete. Runs saved below.";
    refreshRuns();
  } catch (err) {
    $("#evalMsg").textContent = "Evaluation failed: " + err.message;
  }
});
async function refreshRuns() {
  const data = await api("/api/eval/runs");
  const box = $("#runsTable");
  if (!data.runs.length) { box.innerHTML = '<p class="hint">No runs yet.</p>'; return; }
  let html = "<table><tr><th>Run</th><th>Config</th><th>P@K</th><th>R@K</th><th>MRR</th><th>Citation cov.</th><th>Latency ms</th><th>Export</th></tr>";
  data.runs.forEach((r) => {
    html += `<tr><td>${r.id}</td><td>cs${r.config.chunk_size} ov${r.config.overlap} ${esc(r.config.strategy)} k${r.config.k}</td>` +
      `<td>${fmt(r.metrics.precision_at_k)}</td><td>${fmt(r.metrics.recall_at_k)}</td><td>${fmt(r.metrics.mrr)}</td>` +
      `<td>${fmt(r.metrics.citation_coverage)}</td><td>${fmt(r.metrics.mean_latency_ms)}</td>` +
      `<td><a href="/api/export/run/${r.id}.json">JSON</a> · <a href="/api/export/run/${r.id}.csv">CSV</a> · <a href="/api/report/run/${r.id}">Report</a></td></tr>`;
  });
  box.innerHTML = html + "</table>";
  const opt = await api("/api/optimizer");
  $("#optimizerBox").innerHTML = opt.recommendation
    ? `<p><b>Measured-best configuration:</b> chunk_size ${opt.recommendation.config.chunk_size}, overlap ${opt.recommendation.config.overlap}, strategy ${esc(opt.recommendation.config.strategy)}, K ${opt.recommendation.config.k} — Recall@K ${fmt(opt.recommendation.metrics.recall_at_k)}.</p><p class="hint">${esc(opt.note)}</p>`
    : esc(opt.note);
}
refreshDocs().catch(() => {});
refreshRuns().catch(() => {});
