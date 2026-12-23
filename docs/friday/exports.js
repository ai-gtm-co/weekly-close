"use strict";
// Local inspection only. The command parses the approved files again before any financial calculation.
const cuts = ["previous", "current"];
const friendly = {previous: "Opening", current: "Closing"};
const keys = /^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$/;
const stageCode = /^[a-z][a-z0-9_-]{0,63}$/;
const currencies = ["USD", "EUR", "GBP", "CAD"];
const topLimit = 32 * 1024 * 1024;

function check(ok, message) {
  if (!ok) throw new Error(message);
}
function asText(buffer) {
  try {
    return new TextDecoder("utf-8", {fatal: true}).decode(buffer);
  } catch {
    throw new Error("Save an authorized UTF-8 copy of the export.");
  }
}
function csvRows(text, sep) {
  const rows = [];
  let row = [], value = "", quoted = false, closed = false, beginning = true;
  function field() {
    check(row.length < 256 && value.length <= 131072, "Use at most 256 columns and 131,072 characters per field.");
    row.push(value);
    value = "";
    closed = false;
    beginning = true;
  }
  function line() {
    field();
    check(rows.length < 100001, "Use an independently controlled scope with at most 100,000 deals.");
    rows.push(row);
    row = [];
  }
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quoted) {
      if (c !== '"') value += c;
      else if (text[i + 1] === '"') { value += c; i++; }
      else { quoted = false; closed = true; }
    } else if (c === sep) field();
    else if (c === "\n" || c === "\r") {
      line();
      if (c === "\r" && text[i + 1] === "\n") i++;
    } else if (beginning && c === '"') {
      beginning = false;
      quoted = true;
    } else {
      check(!closed, "Unexpected text after a quoted field. Check the separator and quotes.");
      value += c;
      beginning = false;
    }
  }
  check(!quoted, "An export has an unclosed quoted field.");
  if (row.length || !beginning) line();
  const header = rows.shift();
  check(header && header.length >= 4, "Check the separator. Each cut needs a header with at least four columns.");
  const names = header.map(h => h.trim().toLowerCase());
  check(names.every(h => h.length > 0 && h.length <= 256 && !/[\u0000-\u001f\u007f]/.test(h))
        && new Set(names).size === names.length,
        "Supply distinct, nonblank headings in the export.");
  return {header, rows};
}
async function readExport(file, sep) {
  check(file && file.size > 0 && file.size <= topLimit, "Choose a nonempty UTF-8 export up to 32 MiB.");
  check(window.crypto && window.crypto.subtle, "Open the extracted page in a browser with local file hashing.");
  const bytes = await file.arrayBuffer();
  const {header, rows} = csvRows(asText(bytes), sep);
  const hash = await crypto.subtle.digest("SHA-256", bytes);
  const digest = Array.from(new Uint8Array(hash), b => b.toString(16).padStart(2, "0")).join("");
  return {header, rows, digest};
}
function wholeDate(value, mode) {
  let day = value;
  if (mode === "utc-date") {
    if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d{1,6})?)?(Z|[+-]\d\d:\d\d)$/.test(value)
        || !Number.isFinite(Date.parse(value)) || !wholeDate(value.slice(0, 10), "calendar-date")) return "";
    return new Date(value).toISOString().slice(0, 10);
  }
  if (mode === "dmy" || mode === "mdy") {
    if (!/^\d{1,2}\/\d{1,2}\/\d{4}$/.test(value)) return "";
    const [a, b, year] = value.split("/");
    day = [year, (mode === "dmy" ? b : a).padStart(2, "0"), (mode === "dmy" ? a : b).padStart(2, "0")].join("-");
  }
  if (!/^\d{4}-\d{2}-\d{2}$/.test(day) || day.startsWith("0000") || !Number.isFinite(Date.parse(day))) return "";
  return new Date(day).toISOString().slice(0, 10) === day ? day : "";
}
function looksNumeric(value, profile) {
  if (profile.scale === "minor") return /^\d{1,10}$/.test(value);
  const {decimal, grouping} = profile.map;
  const chunks = value.split(decimal);
  if (chunks.length > 2 || (chunks.length === 2 && !/^\d{1,2}$/.test(chunks[1]))) return false;
  const parts = grouping ? chunks[0].split(grouping) : [chunks[0]];
  if (parts.length > 1 && (!/^\d{1,3}$/.test(parts[0]) || parts.slice(1).some(x => !/^\d{3}$/.test(x)))) return false;
  return /^\d{1,8}$/.test(parts.join(""));
}
function inspectRows(info, profile) {
  const {header, rows} = info;
  const spec = profile.map;
  const positions = Object.fromEntries(Object.entries(spec.columns).map(([k, h]) => [k, header.indexOf(h)]));
  const ownerIndex = header.indexOf(profile.owner);
  const seen = new Map(), labels = new Map(), units = new Set(), invalid = new Map();
  let earliest = "", latest = "", duplicate = new Set();
  function issue(num, field) {
    if (!invalid.has(num)) invalid.set(num, new Set());
    invalid.get(num).add(field);
  }
  rows.forEach((row, index) => {
    const n = index + 2;
    if (row.length !== header.length) { issue(n, "column count"); return; }
    const column = name => row[positions[name]].trim();
    const source = column("id");
    const id = Object.hasOwn(spec.aliases, source) ? spec.aliases[source] : source;
    if (!keys.test(id)) issue(n, "deal ID");
    else if (seen.has(id)) {
      const prev = seen.get(id);
      duplicate.add(prev); duplicate.add(n);
      issue(prev, "duplicate ID"); issue(n, "duplicate ID");
    } else seen.set(id, n);
    const label = column("status");
    if (!label || label.length > 128) issue(n, "stage");
    else labels.set(label, (labels.get(label) || 0) + 1);
    const unit = profile.fixed_currency || column("currency").toUpperCase();
    if (currencies.includes(unit)) units.add(unit);
    else issue(n, "currency");
    if (profile.scale && !looksNumeric(column("amount"), profile)) issue(n, "amount");
    const day = wholeDate(column("close"), spec.time);
    if (!day && spec.time) issue(n, "close date");
    if (day && (!earliest || day < earliest)) earliest = day;
    if (day && day > latest) latest = day;
    if (ownerIndex >= 0 && row[ownerIndex].trim() && !keys.test(row[ownerIndex].trim())) issue(n, "owner ID");
  });
  const problems = Array.from(invalid).sort(([a], [b]) => a - b).slice(0, 6)
     .map(([i, fields]) => "Record " + i + " · " + [...fields].join(", ")).join(" / ");
  const stats = [
    (rows.length - invalid.size).toLocaleString("en") + " passing field checks",
    invalid.size.toLocaleString("en") + " flagged",
    duplicate.size + " duplicate rows", [...units].sort().join(", "),
    earliest && [earliest, latest].join(" through "),
  ].filter(Boolean).join(" · ");
  return {labels, problems, stats, count: invalid.size};
}
