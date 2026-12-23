"use strict";
const el = id => document.getElementById(id);
const value = id => el(id).value;
const separator = () => value("separator") === "tab" ? "\t" : value("separator");
const screens = ["files", "mapping", "rules", "confirm"];
const labels = ["Match fields", "Set rules", "Review plan", "Save friday.json"];
const prompts = [
  "The files stay on this device.",
  "Only the mapped columns enter the review.",
  "All cut times are in UTC.",
  "Save the plan beside the two private exports.",
];
const requiredKeys = ["scope", "edition", "source", "owner", "revision"];
const hints = {
  id: ["Deal ID", "Record ID", "Id", "deal_id", "Opportunity ID", "OpportunityId"],
  status: ["Stage", "Deal stage", "StageName", "Opportunity Stage", "Pipeline Stage"],
  amount: ["Amount", "Deal amount", "amount_minor", "Opportunity amount"],
  currency: ["Currency", "CurrencyIsoCode", "Deal Currency", "Currency code"],
  close: ["Close date", "CloseDate", "close_date", "Expected close date"],
  assignee: ["Owner ID", "OwnerId", "owner_id", "Deal Owner ID", "Opportunity Owner ID"],
};
let step = 0, loaded = {}, prior = null, profile, examined, saved, stageRows = [], previousShape;
let epoch = 0;
const rail = [...document.querySelectorAll("#rail button")];
const create = (tag, text, kind) => {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (kind) node.className = kind;
  return node;
};
const stable = v => v && typeof v === "object"
  ? (Array.isArray(v) ? v.map(stable) : Object.fromEntries(Object.keys(v).sort().map(k => [k, stable(v[k])])))
  : v;
const same = (a, b) => JSON.stringify(stable(a)) === JSON.stringify(stable(b));
function notice(text, ok = false) {
  const box = el("notice");
  box.textContent = text;
  box.hidden = !text;
  box.className = ok ? "ok" : "";
  if (text) box.focus();
}
function show(target) {
  step = target;
  notice("");
  el("approved").checked = false;
  rail.forEach((button, i) => {
    button.disabled = i > step;
    if (i === step) button.setAttribute("aria-current", "step");
    else button.removeAttribute("aria-current");
    el(screens[i]).hidden = i !== step;
  });
  el("back").hidden = !step;
  el("footnote").textContent = prompts[step];
  el("next").replaceChildren(labels[step], create("span", step === 3 ? "↓" : "→"));
  el("next").lastChild.setAttribute("aria-hidden", "true");
  window.scrollTo(0, 0);
  el(screens[step]).querySelector("h1").focus({preventScroll: true});
}
function appendReadout(container, items) {
  container.classList.add("compare");
  container.replaceChildren(...items.map(([title, ...lines]) => {
    const block = create("div");
    block.append(create("b", title));
    for (const line of lines) if (line) block.append(create("p", line));
    return block;
  }));
}
function reset() {
  ++epoch;
  step = 0;
  saved = null;
  previousShape = null;
  prior = null;
  el("reuse").hidden = value("kind") === "first";
  notice("");
}
async function choose(side) {
  const file = el(side).files[0], sep = separator(), node = el(side + "-state");
  delete loaded[side];
  node.className = "file-state";
  node.textContent = file ? "Reading locally…" : "";
  if (!file) return;
  try {
    const book = await readExport(file, sep);
    if (file !== el(side).files[0] || sep !== separator()) return;
    loaded[side] = book;
    node.textContent = book.rows.length.toLocaleString("en") + " records · " + book.header.length + " columns";
  } catch (err) {
    if (file !== el(side).files[0] || sep !== separator()) return;
    node.classList.add("error");
    node.textContent = err.message;
  }
}
async function lastPlan() {
  if (value("kind") === "first") return null;
  const file = el("prior").files[0];
  check(file && file.size <= 1048576, "Choose the previous private friday.json for this type of review.");
  let result;
  try {
    result = JSON.parse(asText(await file.arrayBuffer()));
    const {schema, policy, profile: p} = result;
    if (schema !== "friday-plan/1" || p.map.schema !== "pipeline-map/1" || !p.map.confirmed
        || policy.schema !== "weekly-cut/2" || !Array.isArray(policy.old) || !Array.isArray(policy.new)
        || !keys.test(policy.edition) || typeof policy.synthetic !== "boolean" || !p.map.aliases
        || !p.headers.previous || !p.headers.current || !p.map.stages || !p.map.columns) throw Error();
  } catch {
    throw new Error("Choose the original confirmed plan from the previous private review.");
  }
  check(Object.keys(result.profile.map.aliases).length === 0,
        "This plan contains ID aliases. Have an engineer review them in the command-line workflow.");
  return result;
}
function makeSelect(name, options, selected) {
  const control = create("select");
  control.id = name;
  for (const [label, val] of options) control.add(new Option(label, val));
  if (options.some(([, v]) => v === selected)) control.value = selected;
  return control;
}
function columns() {
  const both = loaded.previous.header.filter(h => loaded.current.header.includes(h));
  check(both.length >= 4, "The exports need at least four matching headings. Check the headers and separator.");
  const map = prior?.profile.map, p = prior?.profile;
  const changed = p && cuts.some(c => !same(p.headers[c], loaded[c].header));
  if (p && !changed) check(p.separator === separator(), "Use the previous separator, or choose a fresh mapping.");
  const group = el("columns");
  group.replaceChildren();
  for (const [field, names] of Object.entries(hints)) {
    const who = field === "assignee";
    const matches = both.filter(h => names.some(n => h.toLowerCase() === n.toLowerCase()));
    const suggestion = matches.length === 1 ? matches[0] : "";
    const expected = p ? (who ? p.owner : map.columns[field]) : null;
    const options = [[who ? "Use the default owner" : "Choose a heading", ""], ...both.map(h => [h, h])];
    if (field === "currency") options.push(["One fixed currency", "\u0000fixed"]);
    const chosen = p ? (field === "currency" && p.fixed_currency ? "\u0000fixed" : expected || "") : suggestion;
    const input = makeSelect("field-" + field, options, chosen);
    if (!who) input.required = true;
    const label = create("label", names[0] + (who ? " · optional" : ""));
    label.append(input);
    group.append(label);
  }
  el("fixed").value = p?.fixed_currency || "";
  el("scale").value = p?.scale || "";
  for (const k of ["grouping", "decimal", "time"]) el(k).value = map?.[k] ?? (k === "decimal" ? "." : "");
  el("map-revision").value = map?.revision || "map-1";
  appendReadout(el("headers"), cuts.map(s => [friendly[s] + " headings",
    loaded[s].header.join(" · "), changed ? "Headers changed. Check the fields and use a new revision." : ""]));
  preview();
}
function newProfile() {
  const fields = Object.fromEntries(Object.keys(hints).map(k => [k, value("field-" + k)]));
  const owner = fields.assignee || null;
  delete fields.assignee;
  if (fields.currency === "\u0000fixed") fields.currency = null;
  const heads = Object.fromEntries(cuts.map(s => [s, loaded[s].header]));
  const map = {schema: "pipeline-map/1", columns: fields, stages: {}, time: value("time"),
    aliases: prior?.profile.map.aliases || {}, revision: value("map-revision"), confirmed: true,
    grouping: value("grouping"), decimal: value("decimal")};
  return {map, headers: heads, separator: separator(), scale: value("scale"), owner,
    fixed_currency: fields.currency == null ? value("fixed") : null};
}
function validateProfile(p) {
  const m = p.map, names = [...Object.values(m.columns), p.owner].filter(x => x != null);
  check(names.every(Boolean), "Choose all required fields.");
  check(names.length === new Set(names).size, "Use a different source column for each field.");
  check(m.columns.currency || p.fixed_currency, "Confirm a single currency or choose a currency field.");
  check(keys.test(m.revision), "Give the map a short revision key.");
  check(m.grouping !== m.decimal, "Use different thousands and decimal marks.");
}
function preview() {
  el("one-currency").hidden = value("field-currency") !== "\u0000fixed";
  el("fixed").required = !el("one-currency").hidden;
  const p = newProfile();
  try { validateProfile(p); }
  catch (e) { el("quality").textContent = e.message; return; }
  examined = Object.fromEntries(cuts.map(s => [s, inspectRows(loaded[s], p)]));
  const label = p.scale && p.map.time ? " field check" : " · choose a scale and date format to finish";
  appendReadout(el("quality"), cuts.map(s => [friendly[s] + label, examined[s].stats, examined[s].problems]));
}
function utc(id, date) {
  el(id).value = date ? date.slice(0, 19) : "";
}
function resetDates() {
  const old = prior?.policy, kind = value("kind"), again = kind === "correction", next = kind === "next";
  const linked = again || next;
  el("why").hidden = !again;
  el("reason").required = again;
  el("reason").value = "";
  for (const k of ["scope", "source", "owner", "start", "end"]) {
    el(k).value = old?.[k] || ({owner:"sales-ops", source:"pipeline"}[k] || "");
    el(k).readOnly = linked && k !== "owner";
  }
  el("edition").value = "";
  el("revision").value = "";
  utc("before", again ? old.previous : next ? old.current : "");
  utc("after", again ? old.current : "");
  utc("due", again ? old.due : "");
  el("before").readOnly = linked;
  el("after").readOnly = again;
  el("use").value = linked ? old.synthetic ? "sample" : "real" : "";
  el("use").disabled = linked;
}
function initialCode(label, index) {
  const seed = label.trim().toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "");
  return /^[a-z]/.test(seed) && !["won", "lost"].includes(seed) ? seed.slice(0, 64) : "stage_" + (index + 1);
}
function stages() {
  const before = examined.previous.labels, now = examined.current.labels;
  const known = prior?.profile.map.stages || {};
  const vocab = [...new Set([...before.keys(), ...now.keys(), ...Object.keys(known)])].sort();
  check(vocab.length && vocab.length <= 256, "Choose a valid stage column. The map needs 1 to 256 labels.");
  const shape = JSON.stringify([vocab, value("field-status")]);
  if (shape === previousShape) return;
  previousShape = shape;
  const table = el("stage-list");
  const head = create("div", "", "stagehead");
  for (const title of ["Source label", "First / last", "Stage code", "Included under"]) head.append(create("span", title));
  table.replaceChildren(head);
  stageRows = vocab.map((label, i) => {
    const old = Object.hasOwn(known, label) ? known[label] : "";
    const row = create("div", "", "stage");
    const first = value("kind") === "next" ? prior.policy.new : prior?.policy.old;
    const last = prior?.policy.new;
    const included = !old ? "" : ["won", "lost"].includes(old) ? old :
      first.includes(old) ? (last.includes(old) ? "both" : "old") : (last.includes(old) ? "new" : "neither");
    const code = create("input");
    code.value = old || initialCode(label, i);
    code.required = true;
    code.maxLength = 64;
    code.setAttribute("aria-label", label + " · stage code");
    const choice = makeSelect("choice-" + i, [["Choose a rule", ""], ["Both rules", "both"], ["Opening only", "old"],
      ["Closing only", "new"], ["Neither rule", "neither"], ["Closed won", "won"], ["Closed lost", "lost"]], included);
    choice.required = true;
    choice.setAttribute("aria-label", label + " · included under");
    let lastOpen = ["won", "lost"].includes(code.value) ? initialCode(label, i) : code.value;
    function terminal() {
      const fixed = ["won", "lost"].includes(choice.value);
      if (!code.readOnly && !["won", "lost"].includes(code.value)) lastOpen = code.value;
      code.readOnly = fixed;
      code.value = fixed ? choice.value : lastOpen;
    }
    choice.addEventListener("change", terminal);
    terminal();
    const c = create("label"), rule = create("label");
    c.append(create("span", "Stage code"), code);
    rule.append(create("span", "Included under"), choice);
    row.append(create("span", label), create("span", (before.get(label) || 0) + " / " + (now.get(label) || 0),
      "stage-count"), c, rule);
    table.append(row);
    return {label, code, choice};
  });
}
function instant(id) {
  const raw = value(id);
  check(/^\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d)?$/.test(raw), "Use UTC times to the second with a four-digit year.");
  return raw + (raw.length === 16 ? ":00Z" : "Z");
}
function assemble() {
  const map = new Map(), inclusion = new Map();
  for (const {label, code, choice} of stageRows) {
    const id = code.value, rule = choice.value;
    check(stageCode.test(id), "Stage codes must start with a lowercase letter. Use letters, digits, hyphens and underscores.");
    check(rule && (!["won", "lost"].includes(id) || rule === id), "Use the terminal rule for won and lost.");
    check(!inclusion.has(id) || inclusion.get(id) === rule, "Give equivalent stages the same rule or choose distinct codes.");
    map.set(label, id);
    inclusion.set(id, rule);
  }
  const policy = {schema: "weekly-cut/2", synthetic: value("use") === "sample"};
  profile.map.stages = Object.fromEntries(map);
  policy.stages = [...inclusion.keys()].sort();
  for (const side of ["old", "new"]) {
    policy[side] = policy.stages.filter(k => [side, "both"].includes(inclusion.get(k)));
    check(policy[side].length, "Each rule needs at least one included open stage.");
  }
  const changed = prior && !same(profile, prior.profile);
  check(!changed || profile.map.revision !== prior.profile.map.revision,
        "The mapping changed. Go back to Fields and give it a new revision.");
  const again = value("kind") === "correction", next = value("kind") === "next";
  Object.assign(policy, {previous: instant("before"), current: instant("after"), due: instant("due"),
    start: value("start"), end: value("end"), follows: (again || next) ? prior.policy.edition : null,
    restates: again ? prior.policy.edition : null, reason: again ? value("reason") : null});
  for (const id of requiredKeys) {
    check(keys.test(value(id)), "Use a short, opaque key for " + id + ".");
    policy[id] = value(id);
  }
  check(policy.previous < policy.current && policy.current <= policy.due, "Use sequential cut times and a deadline at or after close.");
  check(policy.start <= policy.end, "The first close date must be on or before the last.");
  if (again || next) {
    const expected = (again ? prior.policy.old : prior.policy.new).slice().sort();
    check(same(policy.old, expected), "The opening rule must match the previous comparison basis.");
    check(policy.edition !== policy.follows && policy.revision !== prior.policy.revision,
          "Give this edition and the source revision new keys.");
    if (again) check(keys.test(policy.reason), "Use a short correction reason code.");
  }
  const snapshots = Object.fromEntries(cuts.map(s => [s, loaded[s].digest]));
  return {schema: "friday-plan/1", policy, profile, snapshots};
}
function recap(plan) {
  const {policy: p, profile: cfg} = plan;
  const groups = [
    ...cuts.map(s => [friendly[s] + " · " + p[s], loaded[s].header.join(" · "), examined[s].stats]),
    ["First rule", p.old.join(", ")], ["Last rule", p.new.join(", ")],
    ["Close window", p.start + " through " + p.end, "Evidence due " + p.due],
    ["Source and edition", [p.scope, p.source, p.edition, p.revision].join(" · "),
      p.synthetic ? "Fictional rehearsal" : "Authorized operating data"],
    ["Map · " + cfg.map.revision, Object.entries(cfg.map.columns).map(([k, h]) => k + " → " +
      (h || cfg.fixed_currency)).join(" / "), "Owner → " + (cfg.owner || p.owner)],
    ["Amount and date", (cfg.scale === "major" ? "Major units" : "Integer hundredths") +
      " · " + (cfg.fixed_currency || "Currency per row"), el("time").selectedOptions[0].text +
      (cfg.scale === "major" ? " · decimal " + el("decimal").selectedOptions[0].text.toLowerCase() +
        " · grouping " + el("grouping").selectedOptions[0].text.toLowerCase() : "")],
  ];
  el("recap").replaceChildren(...groups.map(([name, ...info]) => {
    const block = create("div", "", "group");
    block.append(create("b", name), ...info.map(x => create("p", x)));
    return block;
  }));
}
async function save() {
  check(el("approved").checked, "Confirm the source and reporting choices before saving the plan.");
  const file = new Blob([JSON.stringify(saved, null, 2) + "\n"], {type: "application/json"});
  if (window.showSaveFilePicker) {
    try {
      const selected = await window.showSaveFilePicker({suggestedName: "friday.json",
        types: [{description: "Private plan", accept: {"application/json": [".json"]}}]});
      check(selected.name === "friday.json" && !(await selected.getFile()).size,
            "Save as friday.json in a fresh private week. Preserve earlier plans.");
      const writer = await selected.createWritable();
      await writer.write(file);
      await writer.close();
      notice("Plan saved. Run the command above with this week’s folder.", true);
      return;
    } catch (e) {
      if (e.name === "AbortError") return;
      if (e.name !== "SecurityError") throw e;
    }
  }
  const link = create("a");
  link.href = URL.createObjectURL(file);
  link.download = "friday.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 30000);
  notice("Download requested. Keep friday.json in the private week folder and check the filename before running.", true);
}
async function proceed() {
  const ticket = epoch;
  notice("");
  const input = [...el(screens[step]).querySelectorAll("input, select")].find(c => !c.validity.valid);
  if (input) { input.reportValidity(); return; }
  if (step === 0) {
    if (cuts.some(s => !loaded[s])) await Promise.all(cuts.map(choose));
    const old = await lastPlan();
    if (ticket !== epoch) return;
    check(cuts.every(s => loaded[s]), "Check both files and the chosen separator.");
    prior = old;
    columns();
    resetDates();
  } else if (step === 1) {
    profile = newProfile();
    validateProfile(profile);
    preview();
    check(cuts.every(s => !examined[s].count), "Fix the flagged rows or change the field mapping. Recheck both exports.");
    stages();
  } else if (step === 2) {
    saved = assemble();
    recap(saved);
  } else return save();
  show(step + 1);
}
for (const side of cuts) el(side).addEventListener("change", () => { reset(); choose(side); });
el("separator").addEventListener("change", () => { reset(); cuts.forEach(choose); });
el("kind").addEventListener("change", reset);
el("prior").addEventListener("change", reset);
el("mapping").addEventListener("change", () => { notice(""); preview(); });
el("approved").addEventListener("change", () => notice(""));
rail.forEach((button, i) => button.addEventListener("click", () => { if (i < step) show(i); }));
el("back").addEventListener("click", () => show(step - 1));
el("setup").addEventListener("submit", async event => {
  event.preventDefault();
  el("next").disabled = true;
  try { await proceed(); }
  catch (e) { notice(e.message); }
  finally { el("next").disabled = false; }
});
