/* Aggregate data only. A missing release breaks the line. */
const $ = (s) => document.querySelector(s);
const roles = ["QB", "RB", "WR", "TE", "PICK"];
const ranks = ["QB12", "RB12", "WR24", "TE6"];
const percent = (x) => (Number.isFinite(x) ? x.toFixed(1) + "%" : "—");
const multiple = (x) => (Number.isFinite(x) ? x.toFixed(2) + "×" : "—");
const money = (x) =>
  Number.isFinite(x)
    ? (x < 0 ? "−" : x > 0 ? "+" : "") + "$" + Math.round(Math.abs(x))
    : "—";
const month = (d) => d3.utcFormat("%b %Y")(d);
const toDate = (m) => new Date(m + "-01T00:00:00Z");
let data,
  street = "ktc",
  plots = [],
  idx;
const league = $("#league"),
  rule = $("#rule"),
  slider = $("#cursor");
const fmt = new URLSearchParams(location.search).get("lg");
league.value = fmt === "1qb" ? fmt : "sf";
const isLifetime = (key) => key === "lifetime" || key === "premiumLifetime";
const dollars = (value) => "$" + Math.round(value).toLocaleString("en-US");

// The settlement contains discounted dollars by opening role, not percentages.
function roleValue(board, key, role) {
  if (!isLifetime(key)) return { share: board?.[key]?.[role] };
  const book = board?.[key];
  if (!book) return {};
  const total = roles.reduce((sum, p) => sum + book[p][0] + book[p][1], 0);
  const [earned, left] = book[role];
  const value = earned + left;
  return {
    share: total > 0 ? (100 * value) / total : undefined,
    earned,
    left,
    fraction: value > 0 ? earned / value : undefined,
  };
}

function chart(elem, primary, comparison, captures = [], ratio = false) {
  const w = elem.clientWidth,
    h = ratio ? 144 : 100;
  const svg = d3.select(elem).attr("viewBox", [0, 0, w, h]);
  const a = data.months.map((m) => ({
    x: toDate(m.month),
    a: primary(m),
    b: comparison(m),
  }));
  const x = d3
    .scaleUtc()
    .domain(d3.extent(a, (d) => d.x))
    .range([38, w - 10]);
  const limits = d3.extent([
    ...a.flatMap((r) => [r.a, r.b]),
    ...captures.map((d) => d.y),
    ratio ? 1 : undefined,
  ]);
  const y = d3
    .scaleLinear()
    .domain([limits[0] - 0.01, limits[1] + 0.01])
    .nice(3)
    .range([h - 24, 10]);
  const label = ratio ? (v) => v.toFixed(1) + "×" : (v) => v + "%";
  const tick = ratio ? [...new Set([...y.domain(), 1])] : y.domain();
  tick.forEach((v) => {
    svg
      .append("line")
      .attr("x1", 38)
      .attr("x2", w - 10)
      .attr("y1", y(v))
      .attr("y2", y(v))
      .attr("stroke", ratio && v === 1 ? "#727780" : "var(--line)");
    svg
      .append("text")
      .attr("x", 32)
      .attr("y", y(v) + 4)
      .attr("text-anchor", "end")
      .text(label(v));
  });
  for (let year = 2020; year <= 2026; year += w < 440 ? 2 : 1) {
    const t = x(toDate(year + "-01"));
    svg
      .append("line")
      .attr("x1", t)
      .attr("x2", t)
      .attr("y1", 10)
      .attr("y2", h - 24)
      .attr("stroke", "var(--line)")
      .attr("opacity", 0.6);
    svg
      .append("text")
      .attr("x", t)
      .attr("y", h - 6)
      .attr("text-anchor", "middle")
      .text("Jan ’" + String(year).slice(2));
  }
  const guide = svg
    .append("line")
    .attr("y1", 6)
    .attr("y2", h - 21)
    .attr("stroke", "#727780");
  const cursors = {};
  for (const field of ["b", "a"]) {
    const color = field === "a" ? "var(--brand)" : "var(--text)";
    const path = d3
      .line()
      .defined((d) => Number.isFinite(d[field]))
      .x((d) => x(d.x))
      .y((d) => y(d[field]));
    svg
      .append("path")
      .attr("d", path(a))
      .attr("stroke", color)
      .attr("fill", "none")
      .attr("stroke-width", field === "a" ? 2.35 : 1.65)
      .attr("stroke-dasharray", field === "b" ? "6 4" : null)
      .attr("stroke-linejoin", "round");
    cursors[field] = svg
      .append("circle")
      .attr("r", 3.7)
      .attr("stroke", "var(--bg)")
      .attr("fill", color);
  }
  svg
    .selectAll("circle.snap")
    .data(captures)
    .join("circle")
    .attr("r", 2.6)
    .attr("cx", (d) => x(new Date(d.date)))
    .attr("cy", (d) => y(d.y))
    .attr("fill", "var(--bg)")
    .attr("stroke", "var(--sub)");
  svg.on("pointermove pointerdown", (event) => {
    if (
      event.pointerType === "touch" &&
      event.type === "pointermove" &&
      Math.abs(event.movementY) > Math.abs(event.movementX)
    )
      return;
    select(d3.bisector((d) => d.x).center(a, x.invert(d3.pointer(event)[0])));
  });
  plots.push((i) => {
    const pt = a[i],
      t = x(pt.x);
    guide.attr("x1", t).attr("x2", t);
    for (const field of ["a", "b"])
      cursors[field]
        .attr("cx", t)
        .attr("cy", Number.isFinite(pt[field]) ? y(pt[field]) : 0)
        .attr("visibility", Number.isFinite(pt[field]) ? "visible" : "hidden");
  });
}
function select(i) {
  idx = i;
  slider.value = i;
  const row = data.months[i],
    q = row[street],
    key = rule.value;
  const stamp = month(toDate(row.month));
  document.querySelectorAll(".month").forEach((e) => (e.textContent = stamp));
  slider.setAttribute("aria-valuetext", stamp);
  plots.forEach((draw) => draw(i));
  const now = i === data.months.length - 1;
  const cash =
    now && !isLifetime(key)
      ? data.today[street + "-" + data.players][key]
      : null;
  roles.forEach((p) => {
    const elem = $("#r" + p),
      a = q?.share[p],
      { share: b, earned, left, fraction } = roleValue(q, key, p),
      diff = b - a;
    elem.children[2].textContent = percent(a);
    elem.children[3].textContent = percent(b);
    const cell = elem.children[4];
    const note = elem.querySelector(".settlement");
    if (note) {
      note.hidden = !Number.isFinite(fraction);
      note.textContent = note.hidden
        ? ""
        : `${dollars(earned)} earned (${percent(100 * fraction)}) and ${dollars(left)} estimated (${percent(100 * (1 - fraction))}).`;
    }
    cell.className = diff > 0 ? "positive" : diff < 0 ? "negative" : "";
    const bounds = cash?.composition95[p];
    cell.innerHTML = bounds
      ? money(cash.perTeam[p]) +
        "<small>" +
        bounds.map(money).join(" to ") +
        "</small>"
      : Number.isFinite(diff)
        ? (diff > 0 ? "+" : "") + diff.toFixed(1) + " pp"
        : "—";
  });
  $("#gap").textContent = cash ? "Gap / team" : "Gap";
  ranks.forEach((k) => {
    const cell = $("#r" + k + " .pair");
    cell.firstChild.textContent = multiple(row.ktc?.ratio[k]);
    cell.lastChild.textContent = multiple(row.dp?.ratio[k]);
  });
  const details =
    street === "ktc"
      ? q
        ? `KTC directly covers ${q.direct} of ${data.players} players and ${q.pickDirect} of 48 picks.` +
          (q.direct < data.players || q.pickDirect < 48
            ? " Missing quotes estimated from " +
              (row.proxy ? "two-QB" : "DP") +
              " prices" +
              (row.bridgeAge > 21
                ? " from " + row.bridgeAge + " days earlier"
                : "") +
              "."
            : "")
        : "KTC unavailable for this month."
      : row.dpDate
        ? "DP release on " + row.dpDate + "."
        : "No eligible DP release.";
  const note =
    !q || q[key]
      ? ""
      : row.month > data.settlement.close.slice(0, 7)
        ? " Forecast only after August 2026."
        : " No settlement for this month.";
  const quoteNote =
    street === "ktc" && row.pickBridgeDate
      ? " Unquoted picks use the prior DP ladder from " +
        row.pickBridgeDate +
        " because relative round prices changed abruptly."
      : street === "dp" && row.flatDP
        ? " DP's unusually flat slot pricing raises this month's pick share."
        : "";
  $("#coverage").textContent = details + quoteNote + note;
  $("#split").hidden = !cash;
  if (cash)
    $("#split").textContent =
      `Per team the 12 highest-priced WRs account for ${money(cash.top12.WR)} of the gap and the rest for ${money(cash.depth.WR)}.`;
  $("#money").textContent = cash
    ? "Dollar gaps use equal total budgets. The 95% ranges vary the mix of players. Future returns are uncertain."
    : "The gap is the comparison share minus the market share in percentage points.";
}
function render() {
  plots = [];
  const isK = street === "ktc",
    sf = data.format === "sf",
    key = rule.value,
    lifetime = isLifetime(key);
  const dots = isK && sf;
  const compare = lifetime ? "Lifetime" : "Model";
  document
    .querySelectorAll("#markets button")
    .forEach((b) => b.setAttribute("aria-pressed", b.dataset.board === street));
  $("#universe").textContent =
    `${data.players} players and the next 48 picks across 12 teams. ${lifetime ? "Lifetime adds prizes earned through 2025 to our August 2026 estimate of what remains. Both are discounted at 8% a year." : "Lifetime winnings discounted at 8% a year."}`;
  $(".legends .quote").textContent = isK ? "KTC estimate" : "DP";
  $(".legends .projection").textContent = compare;
  $(".capture").hidden = !dots;
  $("#chart").innerHTML =
    '<div class="line heading"><span>Role</span><span class="space"></span><div>' +
    (isK ? "KTC" : "DP") +
    "</div><div>" +
    compare +
    '</div><div id="gap"></div></div>';
  for (const p of roles) {
    const a = document.createElement("article");
    a.className = "line";
    a.id = "r" + p;
    a.innerHTML = `<h3 style="--role:var(--${p})">${p === "PICK" ? "Picks" : p}</h3><svg role="img" aria-label="${p} market and ${compare} share"></svg><b></b><b></b><b></b>`;
    if (lifetime)
      a.insertAdjacentHTML("beforeend", '<small class="settlement"></small>');
    $("#chart").appendChild(a);
    const marks = dots
      ? data.captures
          .filter((d) => d.share)
          .map((d) => ({ date: d.date, y: d.share[p] }))
      : [];
    chart(
      a.querySelector("svg"),
      (m) => m[street]?.share[p],
      (m) => roleValue(m[street], key, p).share,
      marks,
    );
  }
  $("#ratio").replaceChildren();
  for (const k of ranks) {
    const el = document.createElement("article");
    el.id = "r" + k;
    el.innerHTML = `<div class="spread"><h3 style="--role:var(--${k.slice(0, 2)})">${k}</h3><div class="pair"><b></b><b></b></div></div><svg role="img" aria-label="${k} relative to WR12"></svg>`;
    $("#ratio").append(el);
    chart(
      el.querySelector("svg"),
      (m) => m.ktc?.ratio[k],
      (m) => m.dp?.ratio[k],
      [],
      true,
    );
  }
  select(idx);
}
async function load() {
  const lg = league.value;
  const book = await d3.json("../positional-" + lg + ".json");
  if (lg !== league.value) return;
  data = book;
  const options = {
    live: lg === "sf" ? "Desk · TE 1.00 all years" : "1QB · TE 0.50",
    ...(lg === "sf" ? { current: "What if TE 1.25" } : {}),
    lifetime: lg === "sf" ? "Lifetime · TE 1.00" : "Lifetime · TE 0.50",
    ...(lg === "sf" ? { premiumLifetime: "Lifetime · What if TE 1.25" } : {}),
  };
  rule.replaceChildren(
    ...Object.entries(options).map(([v, s]) => new Option(s, v)),
  );
  idx = slider.max = data.months.length - 1;
  await document.fonts.ready;
  render();
}
slider.oninput = () => select(+slider.value);
league.onchange = load;
rule.onchange = () => {
  idx = data.months.length - 1;
  if (isLifetime(rule.value)) {
    const last = data.months.findLastIndex((m) => m[street]?.[rule.value]);
    if (last >= 0) idx = last;
  }
  render();
};
document.querySelectorAll("#markets button").forEach(
  (b) =>
    (b.onclick = () => {
      street = b.dataset.board;
      render();
    }),
);
window.addEventListener("resize", () => {
  if (data) render();
});
load();
