const byId = (id) => document.getElementById(id);
const tabs = [...document.querySelectorAll("nav [data-page]")];
const labels = {research_retrieval:"Retrieval", document_summarizer:"Summary",
  csv_analytics:"CSV analytics", molecular_analysis:"Molecular analysis"};
let page = "desk";
let lastRun = null;
let token = ["localhost", "127.0.0.1", "[::1]"].includes(location.hostname) ? "dev-token" : "";

function node(tag, text, className) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (className) element.className = className;
  return element;
}
function message(id, text, error = false) {
  const item = byId(id);
  item.textContent = text;
  item.classList.toggle("error", error);
}
async function api(path, options = {}) {
  const headers = new Headers(options.headers);
  if (token) headers.set("Authorization", "Bearer " + token);
  const resp = await fetch(path, {...options, headers});
  if (!resp.ok) {
    const body = await resp.json().catch(() => ({}));
    if (resp.status === 401) throw Error("Open API access and enter the server’s bearer token.");
    throw Error(typeof body.detail === "string" ? body.detail : "Request failed (HTTP " + resp.status + ").");
  }
  return resp.json();
}
function describe(values) {
  const fragment = document.createDocumentFragment();
  for (const [label, value] of values) {
    const pair = node("div");
    pair.append(node("dt", label), node("dd", value));
    fragment.append(pair);
  }
  return fragment;
}
function table(headings, rows) {
  const wrap = node("div", undefined, "shelf");
  const element = node("table");
  const header = element.createTHead().insertRow();
  headings.forEach(value => { const th = node("th", value); th.scope = "col"; header.append(th); });
  const body = element.createTBody();
  for (const row of rows) {
    const tr = body.insertRow();
    for (const value of row) tr.insertCell().textContent = value;
  }
  wrap.append(element);
  return wrap;
}
async function health() {
  try {
    const result = await api("/healthz");
    byId("service").textContent = (result.llm === "mock" ? "Offline model" : result.llm) + " · " + result.documents + " docs";
  } catch {
    byId("service").textContent = "API unavailable";
  }
}
async function refresh() {
  if (page === "desk") return health();
  const target = byId(page === "library" ? "documents" : "metric-body");
  target.textContent = "Loading…";
  try {
    if (page === "library") {
      const docs = await api("/documents");
      target.replaceChildren(docs.length
        ? table(["Filename", "Type", "Passages"], docs.map(d => [d.filename, d.doc_type, d.n_chunks]))
        : node("p", "Your source library is empty. Add a document above or seed the sample files.", "muted"));
    } else {
      const data = await api("/metrics");
      const stats = node("dl", undefined, "meta");
      stats.append(describe([["Completed queries", data.requests], ["Median latency", data.latency_ms_p50 + " ms"],
        ["95th percentile", data.latency_ms_p95 + " ms"], ["Reported tokens", data.total_tokens]]));
      const counts = Object.entries(data.by_agent).map(([key, n]) => [labels[key] || key, n]);
      target.replaceChildren(stats, counts.length ? table(["Agent", "Queries"], counts) : node("p", "No queries recorded in this process.", "muted"));
    }
  } catch (err) { target.replaceChildren(node("p", err.message, "error")); }
}
function navigate(name) {
  page = name;
  for (const tab of tabs) {
    const selected = tab.dataset.page === page;
    byId(tab.dataset.page).hidden = !selected;
    if (selected) tab.setAttribute("aria-current", "page"); else tab.removeAttribute("aria-current");
  }
  refresh();
}
tabs.forEach(tab => tab.addEventListener("click", () => navigate(tab.dataset.page)));
document.querySelectorAll("[data-refresh]").forEach(b => b.addEventListener("click", refresh));

function sourceQuote(excerpt, answerText) {
  const quote = node("blockquote", excerpt);
  const words = answerText.trim().split(/\s+/);
  if (words.length < 4 || words.join(" ").length > excerpt.length) return quote;
  const escaped = words.map(word => word.replace(/[.*+?^$()|[\]\\{}]/g, "\\$&"));
  const match = new RegExp(escaped.join("\\s+"), "u").exec(excerpt);
  if (match) {
    quote.replaceChildren(excerpt.slice(0, match.index), node("mark", match[0]),
      excerpt.slice(match.index + match[0].length));
  }
  return quote;
}

function showAnsweredQuestion() {
  byId("ran-query").hidden = !lastRun || byId("question").value.trim() === lastRun.query;
}
byId("question").addEventListener("input", showAnsweredQuestion);

function renderRun(run) {
  lastRun = run;
  byId("export").disabled = false;
  showAnsweredQuestion();
  byId("ran-query").textContent = "Answered question: " + run.query;
  const answerText = run.answer.replace(/^Based on the retrieved sources:\s*/, "");
  byId("answer").textContent = answerText;
  byId("answer").classList.remove("muted");
  const route = run.agent_route[0];
  const meta = byId("run-meta");
  meta.hidden = false;
  meta.replaceChildren(describe([["Selected agent", labels[route] || route], ["Server latency", run.latency_ms + " ms"],
    ["Agent score", Number(run.confidence).toFixed(2)]]));
  meta.lastChild.title = "An agent-specific heuristic on a scale of 0 to 1.";
  byId("trace").hidden = !run.steps.length;
  byId("steps").replaceChildren(...run.steps.map(s => node("li", s.action + " · " + s.latency_ms + " ms" + (s.detail ? " · " + s.detail : ""))));
  const panel = byId("evidence-body");
  panel.replaceChildren();
  const link = byId("view-passage");
  link.hidden = true;
  link.removeAttribute("href");
  byId("source-count").textContent = run.citations.length + (run.dataset ? 1 : 0);
  if (run.dataset) {
    panel.append(node("p", "Dataset used for this run", "muted"), node("p", run.dataset.filename, "file"),
      node("p", "SHA-256 · " + run.dataset.sha256, "file mono"));
  }
  for (const [i, cite] of run.citations.entries()) {
    const card = node("details", undefined, "source");
    card.id = "citation-" + (i + 1);
    card.open = i === 0;
    const heading = node("summary");
    const loc = [cite.page ? "p. " + cite.page : "", cite.section, "match " + cite.score.toFixed(2)].filter(Boolean);
    heading.append(node("span", cite.filename, "file"), node("span", loc.join(" · "), "location"));
    const content = node("div", undefined, "content");
    const quote = sourceQuote(cite.excerpt || "Source text unavailable.", answerText);
    if (link.hidden && quote.querySelector("mark")) {
      link.href = "#" + card.id;
      link.hidden = false;
    }
    content.append(quote, node("code", cite.chunk_id));
    card.append(heading, content);
    panel.append(card);
  }
  if (!panel.childElementCount) panel.append(node("p", "This run returned no cited passages.", "muted"));
}
byId("view-passage").addEventListener("click", event => {
  event.preventDefault();
  const card = document.querySelector(event.currentTarget.hash);
  if (!card) return;
  card.open = true;
  card.querySelector("summary").focus({preventScroll:true});
  card.scrollIntoView({block:"center"});
});
byId("mode").addEventListener("change", () => {
  const isCsv = byId("mode").value === "csv";
  byId("csv-area").hidden = !isCsv;
  byId("csv").required = isCsv;
});
byId("example").addEventListener("click", () => {
  byId("question").value = byId("mode").value === "csv" ? "Which experiment has the lowest IC50?" : "What do the lab notes say about candidate_x solubility?";
  byId("question").focus();
  showAnsweredQuestion();
});
byId("ask").addEventListener("submit", async event => {
  event.preventDefault();
  const query = byId("question").value.trim();
  if (!query) { byId("question").focus(); return; }
  byId("submit").disabled = true;
  message("message", "Running query…");
  try {
    let result;
    if (byId("mode").value === "csv") {
      const data = new FormData();
      data.append("file", byId("csv").files[0]);
      data.append("query", query);
      result = await api("/analyze-csv", {method:"POST", body:data});
    } else {
      result = await api("/ask", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({query})});
    }
    renderRun(result);
    message("message", "Query complete.");
  } catch (err) { message("message", err.message, true); }
  finally { byId("submit").disabled = false; }
});
byId("export").addEventListener("click", () => {
  if (!lastRun) return;
  const blob = new Blob([JSON.stringify(lastRun, null, 2)], {type:"application/json"});
  const url = URL.createObjectURL(blob);
  const a = node("a"); a.href = url; a.download = "agentchem-run.json"; a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
byId("upload").addEventListener("submit", async event => {
  event.preventDefault();
  const button = event.target.querySelector("button");
  button.disabled = true;
  message("upload-msg", "Adding document…");
  try {
    const data = new FormData(); data.append("file", byId("doc").files[0]);
    const result = await api("/upload", {method:"POST", body:data});
    message("upload-msg", result.filename + (result.deduplicated ? " is already in the library." : " added."));
    byId("upload").reset();
    await refresh();
  } catch (err) { message("upload-msg", err.message, true); }
  finally { button.disabled = false; }
});
byId("access").addEventListener("click", () => {byId("token").value = token; byId("auth").showModal();});
byId("cancel").addEventListener("click", () => byId("auth").close());
byId("auth-form").addEventListener("submit", e => {
  e.preventDefault(); token = byId("token").value.trim(); byId("auth").close(); refresh();
});
health();
