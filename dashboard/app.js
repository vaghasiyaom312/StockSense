const data = window.STOCKSENSE;
const $ = (id) => document.getElementById(id);
const euro = (v) => new Intl.NumberFormat("en-IE", { style: "currency", currency: "EUR", maximumFractionDigits: 0 }).format(v);
const sum = (list, get) => list.reduce((total, x) => total + get(x), 0);
const buckets = ["0-3", "4-7", "8-14", "15-30", "31+"];
const REVIEW_DAYS = 7;
let category = "All";

const inCategory = (list) => list.filter((x) => category === "All" || x.category === category);
const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;

/* Same rule as reorder() in stocksense/engine.py */
function orderUnits(p, lead, safety) {
  const usable = p.units - p.at_risk;
  if (p.per_day <= 0 || usable > p.per_day * (lead + safety)) return 0;
  const cover = Math.min(lead + safety + REVIEW_DAYS, p.shelf_life_days);
  return Math.max(0, Math.ceil((p.per_day * cover - usable) / p.case_size - 1e-9)) * p.case_size;
}

function showTip(text, x, y) {
  const tip = $("tip");
  tip.textContent = text;
  tip.hidden = false;
  const box = tip.getBoundingClientRect();
  tip.style.left = `${Math.max(8, Math.min(x - box.width / 2, innerWidth - box.width - 8))}px`;
  tip.style.top = `${Math.max(8, y - box.height - 14)}px`;
}
const hideTip = () => { $("tip").hidden = true; };
function withTip(el, text) {
  el.addEventListener("pointermove", (e) => showTip(text(), e.clientX, e.clientY));
  el.addEventListener("pointerleave", hideTip);
}

function drawTiles(orders) {
  const products = inCategory(data.products);
  const tiles = [
    ["Stock value", euro(sum(products, (p) => p.units * p.unit_cost))],
    ["Likely to expire unsold", euro(sum(products, (p) => p.at_risk * p.unit_cost))],
    ["Longest cover", `${Math.round(Math.max(...products.map((p) => p.days_of_cover)))} days`],
    ["Products to order", String(orders.length)],
  ];
  $("tiles").innerHTML = tiles.map(([name, value]) => `<div><dt>${name}</dt><dd>${value}</dd></div>`).join("");
}

const expiryState = {};
function drawExpiry() {
  const rows = inCategory(data.expiry);
  const totals = buckets.map((b) => {
    const match = rows.filter((r) => r.bucket === b);
    return { value: sum(match, (r) => r.value), units: sum(match, (r) => r.units) };
  });
  const max = Math.max(...totals.map((t) => t.value), 1);
  if (!$("expiry").children.length) {
    buckets.forEach((b, i) => {
      const col = document.createElement("div");
      col.className = "col";
      col.innerHTML = `<span class="value"></span><div class="bar ${i < 2 ? "amber" : "ink"}"></div><span class="name">${b.replace("-", "–")}</span>`;
      withTip(col, () => `${b.replace("-", "–")} days: ${euro(expiryState[b].value)}, ${plural(expiryState[b].units, "unit")}`);
      $("expiry").append(col);
    });
  }
  totals.forEach((t, i) => {
    expiryState[buckets[i]] = t;
    const col = $("expiry").children[i];
    col.querySelector(".value").textContent = euro(t.value);
    col.querySelector(".bar").style.height = `${(t.value / max) * 13}rem`;
  });
}

function drawRotation() {
  const rows = inCategory(data.rotation);
  const waste = (rule) => sum(rows.filter((r) => r.rule === rule), (r) => r.wasted_value);
  const fifo = waste("fifo"), lifo = waste("lifo"), max = Math.max(fifo, lifo, 1);
  const line = (name, value, style) => `<div class="rot"><div class="line"><span>${name}</span><b>${euro(value)}</b></div><div class="bar ${style}" style="width:${(value / max) * 100}%"></div></div>`;
  const text = lifo > fifo ? `Selling the oldest batch first cuts waste by ${Math.round((1 - fifo / lifo) * 100)}% in this sample.` : "Nothing expired here under either rule: long shelf life.";
  $("rotation").innerHTML = line("Oldest batch first (FIFO)", fifo, "ink") + line("Newest batch first", lifo, "hollow") + `<p class="takeaway">${text}</p>`;
}

function drawProducts() {
  const select = $("product"), before = select.value, products = inCategory(data.products);
  select.innerHTML = products.map((p) => `<option value="${p.sku}">${p.name}</option>`).join("");
  if (products.some((p) => p.sku === before)) select.value = before;
}

let hover = null;
function drawSales() {
  const p = data.products.find((x) => x.sku === $("product").value);
  const el = $("sales"), w = el.clientWidth, h = 240, left = 34, right = 8, top = 12, bottom = 28;
  const step = [2, 5, 10, 20, 50].find((s) => Math.max(...p.sales) / s <= 4) ?? 100;
  const max = Math.ceil(Math.max(...p.sales, 1) / step) * step;
  const x = (i) => left + (i / (p.sales.length - 1)) * (w - left - right);
  const y = (v) => top + (1 - v / max) * (h - top - bottom);
  const day = (i) => new Date(Date.parse(data.as_of) - (p.sales.length - 1 - i) * 864e5).toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });
  let grid = "";
  for (let v = 0; v <= max; v += step) grid += `<line x1="${left}" x2="${w - right}" y1="${y(v)}" y2="${y(v)}" stroke="#0e3529" stroke-opacity="${v ? 0.12 : 0.6}"/><text x="${left - 8}" y="${y(v) + 4}" text-anchor="end">${v}</text>`;
  const ticks = w < 500 ? [0, 45, 89] : [0, 22, 45, 67, 89];
  const labels = ticks.map((i, n) => `<text x="${x(i)}" y="${h - 6}" text-anchor="${n === 0 ? "start" : n === ticks.length - 1 ? "end" : "middle"}">${day(i)}</text>`).join("");
  el.innerHTML = `<svg viewBox="0 0 ${w} ${h}" aria-hidden="true">${grid}${labels}<path d="M${p.sales.map((v, i) => `${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join("L")}" fill="none" stroke="#0e3529" stroke-width="2" stroke-linejoin="round"/><g id="cross" visibility="hidden"><line y1="${top}" y2="${h - bottom}" stroke="#0e3529"/><circle r="5" fill="#ffb224" stroke="#0e3529" stroke-width="2"/></g></svg>`;
  $("sales-sub").textContent = `${p.per_day.toFixed(1)} per day on average over the last 28 days. ${p.units} in stock, enough for ${p.days_of_cover} days.`;

  const point = (i) => {
    hover = Math.max(0, Math.min(p.sales.length - 1, i));
    const cross = $("cross"), box = el.getBoundingClientRect(), cx = x(hover), cy = y(p.sales[hover]);
    cross.setAttribute("visibility", "visible");
    cross.firstChild.setAttribute("x1", cx);
    cross.firstChild.setAttribute("x2", cx);
    cross.lastChild.setAttribute("cx", cx);
    cross.lastChild.setAttribute("cy", cy);
    showTip(`${day(hover)}: ${plural(p.sales[hover], "unit")}`, box.left + cx, box.top + cy);
  };
  const clear = () => { hover = null; $("cross").setAttribute("visibility", "hidden"); hideTip(); };
  el.onpointermove = (e) => point(Math.round(((e.clientX - el.getBoundingClientRect().left - left) / (w - left - right)) * (p.sales.length - 1)));
  el.onpointerleave = clear;
  el.onblur = clear;
  el.onkeydown = (e) => {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    e.preventDefault();
    point(hover === null ? p.sales.length - 1 : hover + (e.key === "ArrowRight" ? 1 : -1));
  };
}

function drawOrders() {
  const lead = Number($("lead").value), safety = Number($("safety").value);
  $("lead-out").textContent = plural(lead, "day");
  $("safety-out").textContent = plural(safety, "day");
  const products = inCategory(data.products).map((p) => ({ ...p, order: orderUnits(p, lead, safety) })).sort((a, b) => (b.order > 0) - (a.order > 0) || a.days_of_cover - b.days_of_cover);
  const orders = products.filter((p) => p.order > 0);
  $("order-sum").textContent = orders.length ? `${plural(orders.length, "product")} to order for ${euro(sum(orders, (p) => p.order * p.unit_cost))}` : "Nothing to order today";
  $("rows").innerHTML = products.map((p) => `<tr><th scope="row">${p.name}</th><td>${p.units}</td><td>${p.at_risk || "–"}</td><td>${p.per_day.toFixed(1)}</td><td>${p.days_of_cover}</td><td>${p.order ? `<span class="tag">${p.order} units</span>` : "–"}</td></tr>`).join("");
  drawTiles(orders);
}

function drawAll() {
  drawExpiry();
  drawRotation();
  drawProducts();
  drawSales();
  drawOrders();
}

$("as-of").textContent = new Date(data.as_of).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
$("days").textContent = data.days;
["All", ...new Set(data.products.map((p) => p.category))].forEach((name) => {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = name;
  button.setAttribute("aria-pressed", String(name === category));
  button.onclick = () => {
    category = name;
    for (const b of $("filters").children) b.setAttribute("aria-pressed", String(b === button));
    drawAll();
  };
  $("filters").append(button);
});
$("product").onchange = drawSales;
$("lead").oninput = drawOrders;
$("safety").oninput = drawOrders;
new ResizeObserver(drawSales).observe($("sales"));
drawAll();
