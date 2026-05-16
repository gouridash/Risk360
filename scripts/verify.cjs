const { chromium } = require("playwright");

const baseUrl = process.env.CYBERIQ_URL || "http://localhost:4173";

async function verifyViewport(browser, name, viewport) {
  const page = await browser.newPage({ viewport });
  await page.goto(baseUrl, { waitUntil: "networkidle" });
  await page.waitForSelector("text=Risk360", { timeout: 5000 });
  await page.waitForFunction(() => document.querySelector("#risk-score-value")?.textContent?.trim() === "78");
  await page.click('[data-detail="critical"]');
  await page.waitForSelector("#detail-drawer:not([hidden])");
  await page.screenshot({
    path: `artifacts/risk360-${name}-detail.png`,
    fullPage: false,
  });
  await page.click("#drawer-close");
  await page.click('[data-detail="coverage"]');
  await page.waitForSelector("#detail-drawer:not([hidden])");
  await page.waitForSelector("text=connected coverage");
  await page.screenshot({
    path: `artifacts/risk360-${name}-coverage-detail.png`,
    fullPage: false,
  });
  await page.click("#drawer-close");
  await page.screenshot({
    path: `artifacts/risk360-${name}-viewport.png`,
    fullPage: false,
  });
  const complianceNav = page.locator('.nav-links [data-dashboard-view="compliance"]');
  if (await complianceNav.isVisible()) {
    await complianceNav.click();
  } else {
    await page.click('[data-view="compliance"]');
  }
  await page.waitForSelector('[data-panel="compliance"].active');
  await page.waitForSelector("#compliance-grid .compliance-item");
  const complianceHash = new URL(page.url()).hash;
  if (complianceHash !== "#/app/compliance") {
    throw new Error(`Expected Compliance navigation to set #/app/compliance, received ${complianceHash}.`);
  }
  await page.goto(`${baseUrl}/#/app/compliance`, { waitUntil: "networkidle" });
  await page.waitForSelector('[data-panel="compliance"].active');
  await page.click('[data-view="findings"]');
  await page.click('[data-filter="critical"]');
  const criticalRows = await page.locator("#finding-table tr").count();
  if (criticalRows < 1) {
    throw new Error("Expected at least one critical finding after filtering.");
  }
  await page.locator("#finding-table tr").first().click();
  await page.waitForSelector("#detail-drawer:not([hidden])");
  await page.click("#drawer-close");
  await page.click('[data-view="overview"]');
  await page.selectOption("#industry-select", "finance");
  await page.waitForFunction(() => document.querySelector("#risk-score-value")?.textContent?.trim() === "72");
  const score = await page.locator("#risk-score-value").textContent();
  if (score.trim() !== "72") {
    throw new Error(`Expected finance risk score to be 72, received ${score}.`);
  }
  await page.click('[data-view="remediation"]');
  const taskCount = await page.locator("#task-list .task-item").count();
  if (taskCount < 1) {
    throw new Error("Expected database-backed remediation tasks.");
  }
  await page.click('[data-view="guide"]');
  const guideCount = await page.locator("#guide-controls .compliance-item").count();
  if (guideCount < 1) {
    throw new Error("Expected framework guide controls.");
  }
  await page.click('[data-view="reports"]');
  await page.click("#report-form button");
  await page.waitForSelector("text=ISO 27001 Asset Inventory Brief", { timeout: 5000 });
  await page.waitForSelector(".report-visual-grid", { timeout: 5000 });
  await page.click('[data-view="itsm"]');
  const connectorCount = await page.locator("#itsm-connectors .integration-item").count();
  const ticketCount = await page.locator("#itsm-tickets .task-item").count();
  if (connectorCount < 3 || ticketCount < 1) {
    throw new Error("Expected ITSM connectors and ticket operations.");
  }
  await page.locator("#itsm-tickets .task-item").first().click();
  await page.waitForSelector("#detail-drawer:not([hidden])");
  await page.click("#drawer-close");
  await page.click('[data-view="ai"]');
  const insightCount = await page.locator("#ai-insights .task-item").count();
  if (insightCount < 1) {
    throw new Error("Expected AI analyst insights.");
  }
  await page.locator("#ai-insights .task-item").first().click();
  await page.waitForSelector("#detail-drawer:not([hidden])");
  await page.click("#drawer-close");
  await page.screenshot({
    path: `artifacts/risk360-${name}.png`,
    fullPage: true,
  });
  await page.close();
}

(async () => {
  const executablePath =
    process.env.CHROME_PATH ||
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
  const browser = await chromium.launch({ executablePath, headless: true });
  try {
    await verifyViewport(browser, "desktop", { width: 1440, height: 1100 });
    await verifyViewport(browser, "mobile", { width: 390, height: 1100 });
    console.log("Risk360 verification passed.");
  } finally {
    await browser.close();
  }
})().catch((error) => {
  console.error(error);
  process.exit(1);
});
