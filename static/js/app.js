const $ = (s) => document.querySelector(s);
let allBooks = [];
let ratingChart = null;
let priceChart = null;

const escapeHtml = (v) =>
  String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

// ---- animated counter ----
function countUp(el, to, { decimals = 0, prefix = "" } = {}) {
  const start = performance.now();
  const dur = 900;
  const step = (now) => {
    const t = Math.min((now - start) / dur, 1);
    const eased = 1 - Math.pow(1 - t, 3);
    el.textContent = prefix + (to * eased).toFixed(decimals);
    if (t < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

// ---- charts ----
Chart.defaults.color = "#a0aec0";
Chart.defaults.font.family = "system-ui, sans-serif";

function drawCharts(stats) {
  const grid = { color: "rgba(255,255,255,0.08)" };
  if (ratingChart) ratingChart.destroy();
  if (priceChart) priceChart.destroy();

  ratingChart = new Chart($("#ratingChart"), {
    type: "bar",
    data: {
      labels: ["1★", "2★", "3★", "4★", "5★"],
      datasets: [{ data: stats.rating_counts, backgroundColor: "#ffffff", borderRadius: 8, barThickness: 14 }],
    },
    options: {
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { x: { grid: { display: false } }, y: { grid, beginAtZero: true, ticks: { precision: 0 } } },
    },
  });

  const ctx = $("#priceChart").getContext("2d");
  const g = ctx.createLinearGradient(0, 0, 0, 260);
  g.addColorStop(0, "rgba(0,117,255,0.75)");
  g.addColorStop(1, "rgba(0,117,255,0.02)");
  priceChart = new Chart(ctx, {
    type: "line",
    data: {
      labels: stats.price_labels,
      datasets: [{ data: stats.price_counts, borderColor: "#21d4fd", backgroundColor: g, fill: true, tension: 0.45, pointRadius: 3 }],
    },
    options: {
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { x: { grid: { display: false } }, y: { grid, beginAtZero: true, ticks: { precision: 0 } } },
    },
  });
}

// ---- table ----
function renderTable(books) {
  const body = $("#tbody");
  if (!books.length) {
    body.innerHTML = '<tr><td colspan="5" class="text-center muted py-4">No matching books</td></tr>';
    return;
  }
  body.innerHTML = books
    .map((b, i) => {
      const stars = "★".repeat(b.rating) + "☆".repeat(5 - b.rating);
      const stock = b.in_stock
        ? '<span class="badge-stock">In stock</span>'
        : '<span class="badge-stock badge-out">' + escapeHtml(b.availability) + "</span>";
      const delay = Math.min(i, 25) * 15;
      return `<tr class="row-in" style="animation-delay:${delay}ms">
        <td class="muted">${i + 1}</td>
        <td><a class="text-white text-decoration-none" href="${escapeHtml(b.url)}" target="_blank" rel="noopener">${escapeHtml(b.title)}</a></td>
        <td>£${Number(b.price).toFixed(2)}</td>
        <td class="stars" title="${b.rating} / 5">${stars}</td>
        <td>${stock}</td></tr>`;
    })
    .join("");
}

// ---- show a result on the page ----
function showResult(data) {
  allBooks = data.books || [];
  const s = data.stats;
  if (!s) return;

  countUp($("#statTotal"), s.total);
  countUp($("#statPrice"), s.avg_price, { decimals: 2, prefix: "£" });
  countUp($("#statRating"), s.avg_rating, { decimals: 2 });
  countUp($("#statStock"), s.in_stock);

  const r = data.report;
  countUp($("#repScraped"), r.scraped);
  countUp($("#repDup"), r.duplicates_removed);
  countUp($("#repDrop"), r.rows_dropped);
  countUp($("#repPrice"), r.prices_filled);
  countUp($("#repRating"), r.ratings_filled);
  countUp($("#repFinal"), r.final);

  drawCharts(s);
  renderTable(allBooks);
  $("#tableInfo").textContent = `${allBooks.length} cleaned books`;
  $("#dlCsv").classList.remove("disabled");
  $("#dlJson").classList.remove("disabled");
}

// ---- UI helpers ----
function setBusy(busy) {
  $("#scrapeBtn").disabled = busy;
  $("#pages").disabled = busy;
  $(".btn-label").classList.toggle("d-none", busy);
  $(".btn-busy").classList.toggle("d-none", !busy);
  $("#progWrap").classList.toggle("d-none", !busy);
}

function showError(msg) {
  const box = $("#alertBox");
  box.textContent = msg;
  box.classList.toggle("d-none", !msg);
}

// ---- events ----
$("#pages").addEventListener("input", (e) => ($("#pagesValue").textContent = e.target.value));

$("#search").addEventListener("input", (e) => {
  const q = e.target.value.trim().toLowerCase();
  const list = q ? allBooks.filter((b) => b.title.toLowerCase().includes(q)) : allBooks;
  renderTable(list);
  $("#tableInfo").textContent = `${list.length} of ${allBooks.length} books`;
});

$("#scrapeBtn").addEventListener("click", async () => {
  const pages = Number($("#pages").value);
  showError("");
  setBusy(true);

  // fake progress bar (the server answers once it is done)
  let pct = 5;
  const bar = $("#progBar");
  bar.style.width = pct + "%";
  const timer = setInterval(() => {
    pct = Math.min(pct + (95 - pct) * 0.08, 95);
    bar.style.width = pct + "%";
  }, 300);

  try {
    const res = await fetch("/api/scrape", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pages }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Something went wrong.");
    bar.style.width = "100%";
    showResult(data);
  } catch (err) {
    showError(err.message);
  } finally {
    clearInterval(timer);
    setTimeout(() => setBusy(false), 400);
  }
});

// load the previous result, if the server already has one
fetch("/api/data").then((r) => r.json()).then((d) => d.stats && showResult(d)).catch(() => {});
