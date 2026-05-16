export const $ = (selector) => document.querySelector(selector);
export const $$ = (selector) => Array.from(document.querySelectorAll(selector));

export async function api(path, params = {}) {
  const url = new URL(path, window.location.origin);
  Object.entries(params).forEach(([key, value]) => url.searchParams.set(key, value));
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`API request failed: ${response.status}`);
  }
  return response.json();
}

export function formatNumber(value) {
  return new Intl.NumberFormat("en-US").format(value);
}

export function severityCount(counts) {
  return counts.critical || 0;
}

export function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

export function keyValueGrid(items) {
  return `
    <div class="kv-grid">
      ${items
        .map(
          ([label, value]) => `
            <div>
              <span>${escapeHtml(label)}</span>
              <strong>${escapeHtml(value)}</strong>
            </div>
          `
        )
        .join("")}
    </div>
  `;
}

export function detailList(items) {
  return `
    <ul class="detail-list">
      ${items.map((item) => `<li>${item}</li>`).join("")}
    </ul>
  `;
}

export function chartTotal(items) {
  return items.reduce((total, item) => total + Number(item.value || 0), 0);
}

export function donutGradient(items) {
  const total = Math.max(chartTotal(items), 1);
  let cursor = 0;
  const segments = items
    .map((item) => {
      const start = cursor;
      cursor += (Number(item.value || 0) / total) * 100;
      return `${item.color} ${start}% ${cursor}%`;
    })
    .join(", ");
  return `conic-gradient(${segments})`;
}

export function chartLegend(items) {
  return `
    <ul class="chart-legend">
      ${items
        .map(
          (item) => `
            <li>
              <span><i class="legend-swatch" style="background:${escapeHtml(item.color)}"></i>${escapeHtml(item.label)}</span>
              <strong>${item.value}</strong>
            </li>
          `
        )
        .join("")}
    </ul>
  `;
}

export function barChart(items, label = "value") {
  const max = Math.max(...items.map((item) => Number(item.value || 0)), 1);
  return `
    <div class="bar-chart">
      ${items
        .map(
          (item) => `
            <div class="bar-row">
              <span>${escapeHtml(item.label)}</span>
              <div class="bar-track"><i style="width:${(Number(item.value || 0) / max) * 100}%; background:${escapeHtml(item.color || "#0f9f9a")}"></i></div>
              <span>${escapeHtml(item.value)}${label === "percent" ? "%" : ""}</span>
            </div>
          `
        )
        .join("")}
    </div>
  `;
}
