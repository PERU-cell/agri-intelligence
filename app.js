const $ = (s) => document.querySelector(s);
let token = sessionStorage.getItem("token") || "";

// Build elements with textContent so server data is never parsed as HTML.
function item(title, lines, link, tag) {
  const d = document.createElement("div");
  d.className = "item";
  const h = d.appendChild(document.createElement("h3"));
  h.textContent = title + " ";
  if (tag) { const t = h.appendChild(document.createElement("span")); t.className = "tag"; t.textContent = tag; }
  lines.forEach((l) => (d.appendChild(document.createElement("p")).textContent = l));
  if (link) { const a = d.appendChild(document.createElement("a")); a.href = link; a.target = "_blank"; a.rel = "noopener"; a.textContent = "Official source"; }
  return d;
}

async function api(path, options = {}) {
  const res = await fetch("/api/" + path, { ...options, headers: { Authorization: "Bearer " + token, ...options.headers } });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof body.detail === "string" ? body.detail : "Check your inputs and try again");
  return body;
}
const json = (data) => ({ method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });

function handle(id, fn) {
  $(id).addEventListener("submit", async (e) => {
    e.preventDefault();
    const button = e.submitter;
    button.disabled = true;
    $("#msg").textContent = "Working…";
    try { await fn(e.target, button); $("#msg").textContent = id === "#auth" ? "Logged in." : ""; }
    catch (err) { $("#msg").textContent = err.message; }
    button.disabled = false;
  });
}

handle("#auth", async (form, button) => {
  token = (await api(button.value, json(Object.fromEntries(new FormData(form))))).token;
  sessionStorage.setItem("token", token);
});

$("#leaf input").addEventListener("change", (e) => {
  const file = e.target.files[0];
  $("#preview").hidden = !file;
  if (file) $("#preview").src = URL.createObjectURL(file);
  $("#disease .out").replaceChildren();
});

handle("#leaf", async (form) => {
  const r = await api("disease", { method: "POST", body: new FormData(form) });
  $("#disease .out").replaceChildren(
    ...r.predictions.map((p) => item(`${p.plant}: ${p.condition}`, [`Confidence ${(p.confidence * 100).toFixed(1)}%`])),
    item(r.confident ? "Next step" : "Low confidence", [r.advice]));
});

handle("#farm", async (form) => {
  const data = Object.fromEntries(new FormData(form));
  for (const k in data) if (!["water", "land"].includes(k)) data[k] = Number(data[k]);
  const r = await api("crop", json(data));
  $("#crop .out").replaceChildren(...r.recommendations.map((c) =>
    item(c.crop, [`Model match ${(c.model_probability * 100).toFixed(0)}%, suggested area ${c.suggested_hectares} ha`, ...c.notes])));
});

handle("#find", async (form) => {
  const q = new URLSearchParams({ situation: form.situation.value, woman: form.woman.checked });
  const list = await api("schemes?" + q);
  $("#schemes .out").replaceChildren(...list.map((s) =>
    item(s.name, [s.benefit, "Who: " + s.eligibility], s.source, s.women_focus ? "Women" : "")));
});

document.querySelectorAll("nav button").forEach((b) => b.addEventListener("click", async () => {
  document.querySelectorAll("nav button").forEach((x) => x.classList.toggle("on", x === b));
  document.querySelectorAll("section").forEach((s) => (s.hidden = s.id !== b.dataset.tab));
  $("#msg").textContent = "";
  if (b.dataset.tab !== "history") return;
  try {
    const rows = await api("history");
    $("#history .out").replaceChildren(...rows.map((h) => item(
      h.kind === "crop" ? "Crop: " + h.result.recommendations.map((c) => c.crop).join(", ")
        : `Leaf: ${h.result.predictions[0].plant}, ${h.result.predictions[0].condition}`,
      [new Date(h.created).toLocaleString()])));
    if (!rows.length) $("#history .out").textContent = "No checks yet.";
  } catch (err) { $("#msg").textContent = err.message; }
}));
