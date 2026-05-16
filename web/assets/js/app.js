import { connectorPlaybooks, dashboardViews, tenantLabels, viewLabels } from "./config.js";
import {
  $,
  $$,
  api,
  barChart,
  chartLegend,
  chartTotal,
  detailList,
  donutGradient,
  escapeHtml,
  formatNumber,
  keyValueGrid,
  severityCount,
} from "./utils.js";

let currentTenant = "healthcare";
let currentSeverity = "all";
let currentView = "overview";
let activeDrawerActions = [];
let activeReport = null;
let activeReportTemplateKey = null;

const state = {
  overview: null,
  findings: [],
  assets: [],
  compliance: [],
  guide: {
    controls: [],
    metrics: {},
  },
  integrations: [],
  tasks: [],
  itsm: {
    connectors: [],
    tickets: [],
    metrics: {},
  },
  reports: {
    templates: [],
    runs: [],
    metrics: {},
  },
  ai: {
    insights: [],
    riskGraph: [],
    playbooks: [],
  },
};

function tenantName() {
  return state.overview?.tenant?.name || tenantLabels[currentTenant] || "Risk360";
}

function updatePageChrome() {
  const label = viewLabels[currentView] || "Risk360";
  $("#page-eyebrow").textContent = currentView === "overview" ? "Live demo workspace" : "Risk360 app page";
  $("#dashboard-title").textContent =
    currentView === "overview" ? `${tenantName()} Risk Overview` : `${tenantName()} ${label}`;
}

function switchView(view, options = {}) {
  if (!dashboardViews.has(view)) return;
  currentView = view;
  document.body.classList.add("app-mode");
  $$(".side-link").forEach((item) => item.classList.toggle("active", item.dataset.view === view));
  $$(".dashboard-view").forEach((panel) => panel.classList.toggle("active", panel.dataset.panel === view));
  updatePageChrome();
  if (options.updateHash) {
    history.replaceState(null, "", `#/app/${view}`);
  }
  document.querySelector("#dashboard")?.scrollIntoView({
    behavior: options.instant ? "auto" : "smooth",
    block: "start",
  });
}

function routeDashboardHash() {
  const view = window.location.hash.replace("#", "");
  const appMatch = window.location.hash.match(/^#\/app\/([a-z-]+)$/);
  if (appMatch && dashboardViews.has(appMatch[1])) {
    switchView(appMatch[1], { instant: true });
    return;
  }
  if (view === "dashboard") {
    switchView("overview", { instant: true, updateHash: true });
    return;
  }
  if (dashboardViews.has(view)) {
    switchView(view, { instant: true, updateHash: true });
    return;
  }
  document.body.classList.remove("app-mode");
}

function openDetail({ eyebrow = "Risk360 detail", title, body, actions = [] }) {
  activeDrawerActions = actions;
  $("#detail-eyebrow").textContent = eyebrow;
  $("#detail-title").textContent = title;
  $("#detail-body").innerHTML = body;
  $("#detail-actions").innerHTML = actions
    .map(
      (action, index) => `
        <button class="drawer-action ${action.secondary ? "secondary" : ""}" type="button" data-action-index="${index}">
          ${escapeHtml(action.label)}
        </button>
      `
    )
    .join("");
  $("#detail-overlay").hidden = false;
  $("#detail-drawer").hidden = false;
}

function closeDetail() {
  $("#detail-overlay").hidden = true;
  $("#detail-drawer").hidden = true;
  activeDrawerActions = [];
}

async function runDrawerAction(index) {
  const action = activeDrawerActions[index];
  if (!action) return;
  if (action.api) {
    const response = await fetch(action.api, {
      method: action.method || "POST",
      headers: { "Content-Type": "application/json" },
      body: action.payload ? JSON.stringify(action.payload) : undefined,
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(payload.detail || payload.error || "Risk360 action failed.");
    }
    if (action.refreshItsm) {
      await refreshItsm();
    }
  }
  if (action.filter) {
    currentSeverity = action.filter;
    $$(".filter-chip").forEach((chip) =>
      chip.classList.toggle("active", chip.dataset.filter === currentSeverity)
    );
    renderFindings(currentSeverity);
  }
  if (action.view) {
    switchView(action.view);
  }
  if (action.close !== false) {
    closeDetail();
  }
}

async function loadTenant() {
  const overview = await api("/api/overview", { tenant: currentTenant });
  const assets = await api("/api/assets", { tenant: currentTenant });
  const compliance = await api("/api/compliance", { tenant: currentTenant });
  const guide = await api("/api/guide", { tenant: currentTenant });
  const integrations = await api("/api/integrations", { tenant: currentTenant });
  const remediation = await api("/api/remediation", { tenant: currentTenant });
  const itsm = await api("/api/itsm", { tenant: currentTenant });
  const reports = await api("/api/reports", { tenant: currentTenant });
  const ai = await api("/api/ai/insights", { tenant: currentTenant });

  state.overview = overview;
  state.assets = assets.samples;
  state.compliance = compliance.controls;
  state.guide = guide;
  state.integrations = integrations.integrations;
  state.tasks = remediation.tasks;
  state.itsm = itsm;
  state.reports = reports;
  state.ai = ai;

  renderOverview(overview);
  renderAssets(overview.assetCounts, overview.timeline, assets.samples);
  renderCompliance(compliance.controls);
  renderGuide(guide);
  renderIntegrations(integrations.integrations);
  renderTasks(remediation.tasks);
  renderItsm(itsm);
  renderReports(reports);
  renderAi(ai);
  updatePageChrome();
  await renderFindings(currentSeverity);
}

async function refreshItsm() {
  const itsm = await api("/api/itsm", { tenant: currentTenant });
  state.itsm = itsm;
  renderItsm(itsm);
}

async function refreshReports() {
  const reports = await api("/api/reports", { tenant: currentTenant });
  state.reports = reports;
  renderReports(reports);
}

function renderOverview(data) {
  const tenant = data.tenant;
  $("#risk-score-value").textContent = tenant.risk_score;
  $("#risk-status").textContent = tenant.risk_status;
  $("#risk-summary").textContent = tenant.risk_summary;
  $("#critical-count").textContent = severityCount(data.findingCounts);
  $("#asset-count").textContent = formatNumber(data.assetCounts.total);
  $("#coverage-score").textContent = `${tenant.coverage_score}%`;
  $("#ai-brief").innerHTML = `<strong>Recommended next move</strong>${tenant.executive_brief}`;
  $("#risk-drivers").innerHTML = data.drivers
    .map(
      (driver) => `
        <div class="driver" role="button" tabindex="0" data-driver="${escapeHtml(driver.label)}">
          <div class="driver-row">
            <strong>${escapeHtml(driver.label)}</strong>
            <span>${driver.value}%</span>
          </div>
          <div class="driver-track"><span style="width:${driver.value}%"></span></div>
        </div>
      `
    )
    .join("");
  bindDriverDetails(data.drivers);
}

async function renderFindings(filter = "all") {
  const data = await api("/api/findings", { tenant: currentTenant, severity: filter });
  state.findings = data.findings;
  $("#finding-table").innerHTML = data.findings
    .map(
      (finding, index) => `
        <tr tabindex="0" data-finding-index="${index}">
          <td>
            <strong>${escapeHtml(finding.title)}</strong>
            <small class="table-detail">${escapeHtml(finding.business_impact)}</small>
          </td>
          <td><span class="severity ${finding.severity}">${finding.severity}</span></td>
          <td>${escapeHtml(finding.owner)}</td>
          <td><span class="likelihood" style="--value:${finding.likelihood}px">${finding.likelihood}%</span></td>
          <td>${finding.affected_assets}</td>
          <td>${finding.frameworks
            .map((framework) => `<span class="framework">${escapeHtml(framework)}</span>`)
            .join("")}</td>
          <td><span class="status">${escapeHtml(finding.status)}</span></td>
        </tr>
      `
    )
    .join("");
  bindFindingDetails();
}

function renderAssets(counts, timeline, samples) {
  $("#users-count").textContent = formatNumber(counts.users);
  $("#devices-count").textContent = formatNumber(counts.devices);
  $("#apps-count").textContent = formatNumber(counts.applications);
  $("#timeline").innerHTML = timeline
    .map((value) => `<span class="bar" style="height:${value}%"></span>`)
    .join("");
  $("#asset-samples").innerHTML = samples
    .map(
      (asset, index) => `
        <article class="asset-sample" role="button" tabindex="0" data-asset-index="${index}">
          <span class="severity ${asset.risk_level}">${asset.risk_level}</span>
          <strong>${escapeHtml(asset.name)}</strong>
          <span>${escapeHtml(asset.asset_type)} · ${escapeHtml(asset.owner)}</span>
          <small>${escapeHtml(asset.status)} from ${escapeHtml(asset.source)}</small>
        </article>
      `
    )
    .join("");
  bindAssetDetails();
}

function renderCompliance(controls) {
  $("#compliance-grid").innerHTML = controls
    .map(
      (control, index) => `
        <article class="compliance-item" role="button" tabindex="0" data-control-index="${index}">
          <strong>${escapeHtml(control.framework)}</strong>
          <div class="progress" aria-label="${escapeHtml(control.framework)} ${control.score}% complete">
            <span style="width:${control.score}%"></span>
          </div>
          <p>${control.score}% aligned</p>
          <small>${escapeHtml(control.detail)} · ${control.open_findings} open items</small>
        </article>
      `
    )
    .join("");
  bindComplianceDetails();
}

function renderGuide(guide) {
  $("#guide-total-count").textContent = guide.metrics.total_controls || 0;
  $("#guide-ready-count").textContent = guide.metrics.ready_evidence || 0;
  $("#guide-exception-count").textContent = guide.metrics.exceptions || 0;
  $("#guide-controls").innerHTML = guide.controls
    .map(
      (control, index) => `
        <article class="compliance-item" role="button" tabindex="0" data-guide-index="${index}">
          <strong>${escapeHtml(control.framework)} · ${escapeHtml(control.control_id)}</strong>
          <p>${escapeHtml(control.title)}</p>
          <small>${escapeHtml(control.family)} · ${escapeHtml(control.evidence_status)} evidence · ${control.mapped_findings} mapped findings</small>
        </article>
      `
    )
    .join("");
  bindGuideDetails();
}

function renderIntegrations(integrations) {
  const connected = integrations.filter((integration) =>
    ["Connected", "Ready"].includes(integration.status)
  );
  const pending = integrations.filter((integration) => integration.status !== "Connected" && integration.status !== "Ready");
  const averageCoverage = Math.round(
    integrations.reduce((total, integration) => total + integration.coverage, 0) / Math.max(integrations.length, 1)
  );
  $("#integration-connected-count").textContent = connected.length;
  $("#integration-average-coverage").textContent = `${averageCoverage}%`;
  $("#integration-pending-count").textContent = pending.length;

  $("#integration-grid").innerHTML = integrations
    .map(
      (integration, index) => `
        <article class="integration-item" role="button" tabindex="0" data-integration-index="${index}">
          <span class="integration-icon">${escapeHtml(integration.code)}</span>
          <span>
            <strong>${escapeHtml(integration.name)}</strong>
            <small>${escapeHtml(integration.status)} · ${integration.coverage}% coverage · ${escapeHtml(integration.last_sync)}</small>
            <div class="progress" aria-label="${escapeHtml(integration.name)} ${integration.coverage}% coverage">
              <span style="width:${integration.coverage}%"></span>
            </div>
          </span>
        </article>
      `
    )
    .join("");

  $("#connector-launch-list").innerHTML = integrations
    .map((integration) => {
      const playbook = connectorPlaybooks[integration.code] || connectorPlaybooks.CSV;
      return `
        <article class="connector-launch-item">
          <strong>${escapeHtml(integration.name)}</strong>
          <p>${escapeHtml(playbook.auth)}. MVP shows the consent path, expected read-only data, and the checks Risk360 will run after approval.</p>
          <div class="connector-scope-list">
            ${playbook.scopes.map((scope) => `<span>${escapeHtml(scope)}</span>`).join("")}
          </div>
        </article>
      `;
    })
    .join("");
  bindIntegrationDetails();
}

function renderTasks(tasks) {
  $("#task-list").innerHTML = tasks
    .map(
      (task, index) => `
        <article class="task-item" role="button" tabindex="0" data-task-index="${index}">
          <div>
            <span class="severity ${task.priority}">${task.priority}</span>
            <strong>${escapeHtml(task.title)}</strong>
            <p>${escapeHtml(task.impact)}</p>
            <div class="task-meta">
              <span>${escapeHtml(task.owner)}</span>
              <span>${escapeHtml(task.status)}</span>
            </div>
          </div>
          <div class="task-due">
            <strong>${task.due_days}</strong>
            <span>days target</span>
          </div>
        </article>
      `
    )
    .join("");
  bindTaskDetails();
}

function renderItsm(itsm) {
  $("#itsm-open-count").textContent = itsm.metrics.open_count || 0;
  $("#itsm-approval-count").textContent = itsm.metrics.pending_approval || 0;
  $("#itsm-closed-count").textContent = itsm.metrics.closed_count || 0;

  $("#itsm-connectors").innerHTML = itsm.connectors
    .map(
      (connector, index) => `
        <article class="integration-item" role="button" tabindex="0" data-itsm-connector-index="${index}">
          <span class="integration-icon">${escapeHtml(connector.tool_key.slice(0, 3).toUpperCase())}</span>
          <span>
            <strong>${escapeHtml(connector.name)}</strong>
            <small>${escapeHtml(connector.status)} · ${escapeHtml(connector.project_or_queue)} · ${escapeHtml(connector.last_sync)}</small>
          </span>
        </article>
      `
    )
    .join("");

  $("#itsm-tickets").innerHTML = itsm.tickets
    .map(
      (ticket, index) => `
        <article class="task-item" role="button" tabindex="0" data-ticket-index="${index}">
          <div>
            <span class="severity ${ticket.priority}">${escapeHtml(ticket.priority)}</span>
            <strong>${escapeHtml(ticket.external_key)} · ${escapeHtml(ticket.title)}</strong>
            <p>${escapeHtml(ticket.ai_recommendation)}</p>
            <div class="task-meta">
              <span>${escapeHtml(ticket.connector_name)}</span>
              <span>${escapeHtml(ticket.owner)}</span>
              <span>${escapeHtml(ticket.approval_state.replaceAll("_", " "))}</span>
            </div>
          </div>
          <div class="task-due ticket-state">
            <strong>${escapeHtml(ticket.status.replaceAll("_", " "))}</strong>
            <span>ticket status</span>
          </div>
        </article>
      `
    )
    .join("");

  bindItsmDetails();
}

function renderReports(reports) {
  $("#report-total-count").textContent = reports.metrics.total_reports || 0;
  $("#report-scheduled-count").textContent = reports.metrics.scheduled_reports || 0;
  $("#report-ready-count").textContent = reports.metrics.ready_reports || 0;

  $("#report-template-list").innerHTML = reports.templates
    .map(
      (template, index) => `
        <article class="report-template" role="button" tabindex="0" data-report-template-index="${index}">
          <div>
            <span class="severity medium">${escapeHtml(template.audience)}</span>
            <strong>${escapeHtml(template.title)}</strong>
            <p>${escapeHtml(template.description)}</p>
            <div class="task-meta">
              <span>${escapeHtml(template.cadence)}</span>
              <span>${template.data_sources.length} data sources</span>
              <span>${template.output_formats.join(", ")}</span>
            </div>
          </div>
        </article>
      `
    )
    .join("");

  $("#report-run-list").innerHTML = reports.runs
    .map(
      (run, index) => `
        <article class="task-item" role="button" tabindex="0" data-report-run-index="${index}">
          <div>
            <span class="severity ${run.status === "ready" ? "medium" : "high"}">${escapeHtml(run.status)}</span>
            <strong>${escapeHtml(run.title)}</strong>
            <p>${escapeHtml(run.summary)}</p>
            <div class="task-meta">
              <span>${escapeHtml(run.audience)}</span>
              <span>${escapeHtml(run.cadence)}</span>
              <span>${escapeHtml(run.owner)}</span>
            </div>
          </div>
          <div class="task-due ticket-state">
            <strong>${escapeHtml(run.output_formats[0] || "PDF")}</strong>
            <span>primary output</span>
          </div>
        </article>
      `
    )
    .join("");

  bindReportDetails();
}

function renderReportVisuals(report) {
  const visuals = report.visuals;
  if (!visuals) return "";
  const riskItems = visuals.riskDistribution || [];
  const evidenceItems = visuals.evidenceReadiness || [];
  const sourceItems = visuals.sourceCoverage || [];
  const frameworkItems = visuals.frameworkStatus || [];

  return `
    <div class="report-visual-grid">
      <article class="report-visual-card">
        <h4>Finding severity mix</h4>
        <div class="report-donut-wrap">
          <div class="report-donut" style="background:${donutGradient(riskItems)}">
            <strong>${chartTotal(riskItems)}</strong>
          </div>
          ${chartLegend(riskItems)}
        </div>
      </article>
      <article class="report-visual-card">
        <h4>Control evidence readiness</h4>
        ${barChart(evidenceItems)}
      </article>
      <article class="report-visual-card">
        <h4>Framework evidence grid</h4>
        ${barChart(frameworkItems.slice(0, 7), "percent")}
      </article>
      <article class="report-visual-card">
        <h4>Connected source coverage</h4>
        <div class="source-grid">
          ${sourceItems
            .map(
              (item) => `
                <div class="source-cell">
                  <strong>${escapeHtml(item.label)}</strong>
                  <span>${escapeHtml(item.status)} · ${item.value}% coverage</span>
                </div>
              `
            )
            .join("")}
        </div>
      </article>
    </div>
  `;
}

function renderAi(ai) {
  $("#ai-insights").innerHTML = ai.insights
    .map(
      (insight, index) => `
        <article class="task-item" role="button" tabindex="0" data-ai-insight-index="${index}">
          <div>
            <span class="severity medium">${escapeHtml(insight.insight_type)}</span>
            <strong>${escapeHtml(insight.title)}</strong>
            <p>${escapeHtml(insight.summary)}</p>
            <div class="task-meta">
              <span>${insight.confidence}% confidence</span>
              <span>${insight.evidence.length} evidence points</span>
            </div>
          </div>
          <div class="task-due">
            <strong>${insight.confidence}</strong>
            <span>AI score</span>
          </div>
        </article>
      `
    )
    .join("");

  $("#risk-graph").innerHTML = ai.riskGraph
    .map(
      (edge, index) => `
        <article class="task-item" role="button" tabindex="0" data-graph-index="${index}">
          <div>
            <span class="severity high">${escapeHtml(edge.relationship)}</span>
            <strong>${escapeHtml(edge.source_label)}</strong>
            <p>${escapeHtml(edge.source_type)} → ${escapeHtml(edge.target_type)} · ${escapeHtml(edge.target_label)}</p>
          </div>
          <div class="task-due">
            <strong>${edge.weight}</strong>
            <span>path weight</span>
          </div>
        </article>
      `
    )
    .join("");

  $("#ai-playbooks").innerHTML = ai.playbooks
    .map(
      (playbook, index) => `
        <article class="asset-sample" role="button" tabindex="0" data-playbook-index="${index}">
          <span class="severity ${playbook.automation_level === "semi-automated" ? "high" : "medium"}">
            ${escapeHtml(playbook.automation_level)}
          </span>
          <strong>${escapeHtml(playbook.name)}</strong>
          <span>${escapeHtml(playbook.trigger)}</span>
          <small>${playbook.steps.length} guided steps</small>
        </article>
      `
    )
    .join("");

  bindAiDetails();
}

function onActivate(element, callback) {
  element.addEventListener("click", callback);
  element.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      callback(event);
    }
  });
}

function bindDashboardCards() {
  $$("[data-detail]").forEach((card) => {
    onActivate(card, () => openMetricDetail(card.dataset.detail));
  });
}

function openMetricDetail(kind) {
  const overview = state.overview;
  if (!overview) return;
  const { tenant, assetCounts, findingCounts } = overview;
  const details = {
    posture: {
      eyebrow: "Overall exposure",
      title: `${tenant.name} risk score: ${tenant.risk_score}`,
      body: `
        <p>${escapeHtml(tenant.risk_summary)}</p>
        <div class="detail-section">
          <h3>Executive brief</h3>
          <p>${escapeHtml(tenant.executive_brief)}</p>
        </div>
        ${keyValueGrid([
          ["Status", tenant.risk_status],
          ["Coverage", `${tenant.coverage_score}%`],
          ["Critical findings", severityCount(findingCounts)],
          ["Tracked assets", formatNumber(assetCounts.total)],
        ])}
      `,
      actions: [
        { label: "Open remediation", view: "remediation" },
        { label: "View findings", view: "findings", secondary: true },
      ],
    },
    critical: {
      eyebrow: "Immediate action",
      title: `${severityCount(findingCounts)} critical findings`,
      body: `
        <p>Critical findings are prioritized by exploitability, blast radius, control coverage, and business impact.</p>
        ${detailList(
          state.findings
            .filter((finding) => finding.severity === "critical")
            .slice(0, 4)
            .map((finding) => `<strong>${escapeHtml(finding.title)}</strong><br>${escapeHtml(finding.business_impact)}`)
        )}
      `,
      actions: [{ label: "Filter critical findings", view: "findings", filter: "critical" }],
    },
    assets: {
      eyebrow: "Exposure inventory",
      title: `${formatNumber(assetCounts.total)} tracked assets`,
      body: `
        <p>Risk360 groups users, devices, and software into a single exposure inventory so owners can see where risk concentrates.</p>
        ${keyValueGrid([
          ["Users", formatNumber(assetCounts.users)],
          ["Devices", formatNumber(assetCounts.devices)],
          ["Software", formatNumber(assetCounts.applications)],
          ["Highest-risk samples", state.assets.length],
        ])}
      `,
      actions: [{ label: "Open assets", view: "assets" }],
    },
    coverage: {
      eyebrow: "Control coverage",
      title: `${tenant.coverage_score}% connected coverage`,
      body: `
        <p>Coverage reflects connected identity, endpoint, cloud, SaaS, code, and assessment sources in this demo workspace.</p>
        ${detailList(
          state.integrations.map(
            (integration) =>
              `<strong>${escapeHtml(integration.name)}</strong><br>${escapeHtml(integration.status)} · ${integration.coverage}% coverage`
          )
        )}
      `,
      actions: [{ label: "Open integrations", view: "integrations" }],
    },
  };
  openDetail(details[kind]);
}

function bindDriverDetails(drivers) {
  $$("#risk-drivers .driver").forEach((driverElement, index) => {
    const driver = drivers[index];
    onActivate(driverElement, () => {
      openDetail({
        eyebrow: `${driver.category} risk driver`,
        title: driver.label,
        body: `
          <p>This driver contributes ${driver.value}% to the current prioritized exposure model.</p>
          ${keyValueGrid([
            ["Category", driver.category],
            ["Weighted impact", `${driver.value}%`],
            ["Tenant", state.overview.tenant.name],
            ["Recommended queue", "Remediation"],
          ])}
          <div class="detail-section">
            <h3>Suggested investigation</h3>
            ${detailList([
              "Review the related finding owners and affected assets.",
              "Confirm whether the control gap is recurring or isolated.",
              "Use the remediation queue to assign the first corrective action.",
            ])}
          </div>
        `,
        actions: [
          { label: "Open findings", view: "findings" },
          { label: "Open remediation", view: "remediation", secondary: true },
        ],
      });
    });
  });
}

function bindFindingDetails() {
  $$("#finding-table tr").forEach((row) => {
    onActivate(row, () => {
      const finding = state.findings[Number(row.dataset.findingIndex)];
      openDetail({
        eyebrow: `${finding.severity} finding`,
        title: finding.title,
        body: `
          <p>${escapeHtml(finding.description)}</p>
          ${keyValueGrid([
            ["Owner", finding.owner],
            ["Status", finding.status],
            ["Likelihood", `${finding.likelihood}%`],
            ["Affected assets", finding.affected_assets],
          ])}
          <div class="detail-section">
            <h3>Business impact</h3>
            <p>${escapeHtml(finding.business_impact)}</p>
          </div>
          <div class="detail-section">
            <h3>Recommended remediation</h3>
            <p>${escapeHtml(finding.remediation)}</p>
          </div>
          <div class="detail-section">
            <h3>Framework mapping</h3>
            ${detailList(finding.frameworks.map((framework) => escapeHtml(framework)))}
          </div>
        `,
        actions: [
          { label: "Open remediation", view: "remediation" },
          { label: "View assets", view: "assets", secondary: true },
        ],
      });
    });
  });
}

function bindAssetDetails() {
  $$("#asset-samples .asset-sample").forEach((card) => {
    onActivate(card, () => {
      const asset = state.assets[Number(card.dataset.assetIndex)];
      const metadata = Object.entries(asset.metadata || {}).map(([key, value]) => [
        key.replace(/([A-Z])/g, " $1"),
        value,
      ]);
      openDetail({
        eyebrow: `${asset.asset_type} asset`,
        title: asset.name,
        body: `
          <p>${escapeHtml(asset.status)} from ${escapeHtml(asset.source)}. Last seen ${escapeHtml(asset.last_seen)}.</p>
          ${keyValueGrid([
            ["Risk level", asset.risk_level],
            ["Owner", asset.owner],
            ["Source", asset.source],
            ["Status", asset.status],
          ])}
          <div class="detail-section">
            <h3>Asset metadata</h3>
            ${metadata.length ? keyValueGrid(metadata) : "<p>No additional metadata captured.</p>"}
          </div>
        `,
        actions: [
          { label: "Open findings", view: "findings" },
          { label: "Open assets", view: "assets", secondary: true },
        ],
      });
    });
  });
}

function bindComplianceDetails() {
  $$("#compliance-grid .compliance-item").forEach((card) => {
    onActivate(card, () => {
      const control = state.compliance[Number(card.dataset.controlIndex)];
      openDetail({
        eyebrow: "Compliance control family",
        title: control.framework,
        body: `
          <p>${escapeHtml(control.detail)}</p>
          ${keyValueGrid([
            ["Alignment", `${control.score}%`],
            ["Open items", control.open_findings],
            ["Risk model", "Mapped to active findings"],
            ["Evidence status", control.score >= 80 ? "Mostly ready" : "Needs review"],
          ])}
          <div class="detail-section">
            <h3>Next evidence actions</h3>
            ${detailList([
              "Review mapped findings and remediation owners.",
              "Attach control evidence from connected systems.",
              "Export an executive-ready compliance summary.",
            ])}
          </div>
        `,
        actions: [
          { label: "Open compliance", view: "compliance" },
          { label: "View findings", view: "findings", secondary: true },
        ],
      });
    });
  });
}

function bindGuideDetails() {
  $$("#guide-controls [data-guide-index]").forEach((card) => {
    onActivate(card, () => {
      const control = state.guide.controls[Number(card.dataset.guideIndex)];
      openDetail({
        eyebrow: "Framework guide",
        title: `${control.framework} ${control.control_id}`,
        body: `
          <p>${escapeHtml(control.ai_guidance)}</p>
          ${keyValueGrid([
            ["Family", control.family],
            ["Status", control.status.replaceAll("_", " ")],
            ["Evidence", control.evidence_status],
            ["Mapped findings", control.mapped_findings],
            ["Policy source", control.policy_source],
          ])}
          <div class="detail-section">
            <h3>Technologies that satisfy this control</h3>
            ${detailList(control.mapped_technologies.map((technology) => escapeHtml(technology)))}
          </div>
          <div class="detail-section">
            <h3>Exception handling</h3>
            <p>${escapeHtml(control.exception_summary)}</p>
          </div>
        `,
        actions: [
          { label: "Open reports", view: "reports" },
          { label: "Open compliance", view: "compliance", secondary: true },
        ],
      });
    });
  });
}

function bindIntegrationDetails() {
  $$("#integration-grid .integration-item").forEach((card) => {
    onActivate(card, () => {
      const integration = state.integrations[Number(card.dataset.integrationIndex)];
      const playbook = connectorPlaybooks[integration.code] || connectorPlaybooks.CSV;
      openDetail({
        eyebrow: `${integration.category} connector`,
        title: integration.name,
        body: `
          <p>${escapeHtml(integration.name)} is ${escapeHtml(integration.status.toLowerCase())} in this MVP workspace. Production mode will use ${escapeHtml(playbook.auth)}.</p>
          ${keyValueGrid([
            ["Status", integration.status],
            ["Coverage", `${integration.coverage}%`],
            ["Last sync", integration.last_sync],
            ["Category", integration.category],
            ["Access mode", "Read-only"],
          ])}
          <div class="detail-section">
            <h3>Read-only scopes</h3>
            ${detailList(playbook.scopes.map((scope) => escapeHtml(scope)))}
          </div>
          <div class="detail-section">
            <h3>MVP checks this connector demonstrates</h3>
            ${detailList(playbook.checks.map((check) => escapeHtml(check)))}
          </div>
          <div class="detail-section">
            <h3>Production build path</h3>
            ${detailList([
              "Create the vendor app or API role with least-privilege read-only access.",
              "Store encrypted credentials and rotate tokens safely.",
              "Run background sync jobs that create assets, findings, evidence, and report inputs.",
            ])}
          </div>
        `,
        actions: [
          { label: "Open integrations", view: "integrations" },
          { label: "Review coverage", view: "compliance", secondary: true },
        ],
      });
    });
  });
}

function bindTaskDetails() {
  $$("#task-list .task-item").forEach((card) => {
    onActivate(card, () => {
      const task = state.tasks[Number(card.dataset.taskIndex)];
      openDetail({
        eyebrow: `${task.priority} remediation`,
        title: task.title,
        body: `
          <p>${escapeHtml(task.impact)}</p>
          ${keyValueGrid([
            ["Owner", task.owner],
            ["Status", task.status],
            ["Target", `${task.due_days} days`],
            ["Priority", task.priority],
          ])}
          <div class="detail-section">
            <h3>Action checklist</h3>
            ${detailList([
              "Confirm affected assets and business owner.",
              "Apply the lowest-risk corrective change first.",
              "Collect evidence after validation and mark the task ready for review.",
            ])}
          </div>
        `,
        actions: [
          {
            label: "Create ITSM ticket",
            view: "itsm",
            api: `/api/itsm/tickets?tenant=${currentTenant}`,
            payload: {
              connectorKey: "jira",
              sourceType: "remediation",
              sourceTitle: task.title,
              title: task.title,
              priority: task.priority,
              owner: task.owner,
              aiRecommendation: `Risk360 AI recommends opening an ITSM work item for ${task.title} and waiting for admin approval before execution.`,
              rollbackPlan: "Use the ITSM change record to reverse the approved remediation if verification fails.",
            },
            refreshItsm: true,
          },
          { label: "Open remediation", view: "remediation" },
          { label: "View findings", view: "findings", secondary: true },
        ],
      });
    });
  });
}

function bindItsmDetails() {
  $$("#itsm-connectors [data-itsm-connector-index]").forEach((card) => {
    onActivate(card, () => {
      const connector = state.itsm.connectors[Number(card.dataset.itsmConnectorIndex)];
      openDetail({
        eyebrow: "ITSM connector",
        title: connector.name,
        body: `
          <p>${escapeHtml(connector.name)} is configured for Risk360 ticket orchestration in this workspace.</p>
          ${keyValueGrid([
            ["Status", connector.status],
            ["Authentication", connector.auth_mode],
            ["Project or queue", connector.project_or_queue],
            ["Approval required", connector.approval_required ? "Yes" : "No"],
            ["Auto create", connector.auto_create_enabled ? "Enabled" : "Disabled"],
            ["Auto close", connector.auto_close_enabled ? "Enabled" : "Disabled"],
          ])}
          <div class="detail-section">
            <h3>Production connector flow</h3>
            ${detailList([
              "Create tickets from critical findings, AI scan results, and remediation tasks.",
              "Sync ticket status and owner changes back into Risk360.",
              "Close tickets only after admin approval and evidence-based verification.",
            ])}
          </div>
        `,
        actions: [{ label: "Open ITSM", view: "itsm" }],
      });
    });
  });

  $$("#itsm-tickets [data-ticket-index]").forEach((card) => {
    onActivate(card, () => {
      const ticket = state.itsm.tickets[Number(card.dataset.ticketIndex)];
      const actions = [{ label: "Open ITSM", view: "itsm", secondary: true }];
      if (ticket.approval_state === "pending_admin_approval") {
        actions.unshift({
          label: "Approve AI workflow",
          view: "itsm",
          api: `/api/itsm/tickets/${ticket.id}/approve?tenant=${currentTenant}`,
          refreshItsm: true,
        });
      }
      if (ticket.approval_state === "approved" && ticket.status !== "closed") {
        actions.unshift({
          label: "AI verify and close",
          view: "itsm",
          api: `/api/itsm/tickets/${ticket.id}/close?tenant=${currentTenant}`,
          refreshItsm: true,
        });
      }

      openDetail({
        eyebrow: `${ticket.connector_name} ticket`,
        title: `${ticket.external_key}: ${ticket.title}`,
        body: `
          <p>${escapeHtml(ticket.ai_recommendation)}</p>
          ${keyValueGrid([
            ["Source", ticket.source_title],
            ["Priority", ticket.priority],
            ["Owner", ticket.owner],
            ["Status", ticket.status.replaceAll("_", " ")],
            ["Approval", ticket.approval_state.replaceAll("_", " ")],
            ["Connector", ticket.connector_name],
          ])}
          <div class="detail-section">
            <h3>Rollback plan</h3>
            <p>${escapeHtml(ticket.rollback_plan)}</p>
          </div>
          <div class="detail-section">
            <h3>AI closure rule</h3>
            ${detailList([
              "Admin approval is required before any automated closure.",
              "Risk360 verifies the finding evidence after the fix is applied.",
              "The ITSM ticket is closed only after verification passes.",
            ])}
          </div>
        `,
        actions,
      });
    });
  });
}

function bindReportDetails() {
  $$("#report-template-list [data-report-template-index]").forEach((card) => {
    onActivate(card, () => {
      const template = state.reports.templates[Number(card.dataset.reportTemplateIndex)];
      activeReportTemplateKey = template.template_key;
      $("#report-prompt").value = template.prompt;
      $("#report-audience").value = template.audience;
      $("#report-cadence").value = template.cadence;
      $$("#report-template-list .report-template").forEach((item) => item.classList.remove("active"));
      card.classList.add("active");
    });
  });

  $$("#report-run-list [data-report-run-index]").forEach((card) => {
    onActivate(card, () => {
      const run = state.reports.runs[Number(card.dataset.reportRunIndex)];
      openDetail({
        eyebrow: "Report run",
        title: run.title,
        body: `
          <p>${escapeHtml(run.summary)}</p>
          ${keyValueGrid([
            ["Audience", run.audience],
            ["Status", run.status],
            ["Owner", run.owner],
            ["Cadence", run.cadence],
            ["Template", run.template_key || "Custom prompt"],
            ["Outputs", run.output_formats.join(", ")],
          ])}
          <div class="detail-section">
            <h3>Prompt</h3>
            <p>${escapeHtml(run.prompt)}</p>
          </div>
        `,
        actions: [{ label: "Open reports", view: "reports" }],
      });
    });
  });
}

function bindAiDetails() {
  $$("#ai-insights [data-ai-insight-index]").forEach((card) => {
    onActivate(card, () => {
      const insight = state.ai.insights[Number(card.dataset.aiInsightIndex)];
      openDetail({
        eyebrow: "AI analyst insight",
        title: insight.title,
        body: `
          <p>${escapeHtml(insight.summary)}</p>
          ${keyValueGrid([
            ["Type", insight.insight_type],
            ["Confidence", `${insight.confidence}%`],
            ["Evidence points", insight.evidence.length],
            ["Mode", "deterministic MVP analyst"],
          ])}
          <div class="detail-section">
            <h3>Evidence considered</h3>
            ${detailList(insight.evidence.map((item) => escapeHtml(item)))}
          </div>
        `,
        actions: [
          { label: "Open findings", view: "findings" },
          { label: "Open remediation", view: "remediation", secondary: true },
        ],
      });
    });
  });

  $$("#risk-graph [data-graph-index]").forEach((card) => {
    onActivate(card, () => {
      const edge = state.ai.riskGraph[Number(card.dataset.graphIndex)];
      openDetail({
        eyebrow: "Risk graph edge",
        title: edge.source_label,
        body: `
          <p>${escapeHtml(edge.source_label)} ${escapeHtml(edge.relationship)} ${escapeHtml(edge.target_label)}.</p>
          ${keyValueGrid([
            ["Source type", edge.source_type],
            ["Target type", edge.target_type],
            ["Relationship", edge.relationship],
            ["Weight", edge.weight],
          ])}
          <div class="detail-section">
            <h3>Why it matters</h3>
            <p>This is the kind of toxic combination Risk360 should identify: one weakness becomes more urgent when it connects to identities, data, cloud permissions, or business-critical systems.</p>
          </div>
        `,
        actions: [
          { label: "Open AI Analyst", view: "ai" },
          { label: "View findings", view: "findings", secondary: true },
        ],
      });
    });
  });

  $$("#ai-playbooks [data-playbook-index]").forEach((card) => {
    onActivate(card, () => {
      const playbook = state.ai.playbooks[Number(card.dataset.playbookIndex)];
      openDetail({
        eyebrow: "AI remediation playbook",
        title: playbook.name,
        body: `
          <p>Triggered by ${escapeHtml(playbook.trigger)} with ${escapeHtml(playbook.automation_level)} automation.</p>
          ${keyValueGrid([
            ["Automation", playbook.automation_level],
            ["Steps", playbook.steps.length],
            ["Owner model", "security + IT"],
            ["Evidence", "control-ready"],
          ])}
          <div class="detail-section">
            <h3>Guided steps</h3>
            ${detailList(playbook.steps.map((step) => escapeHtml(step)))}
          </div>
        `,
        actions: [
          { label: "Open remediation", view: "remediation" },
          { label: "Open integrations", view: "integrations", secondary: true },
        ],
      });
    });
  });
}

function bindNavigation() {
  $$(".side-link").forEach((button) => {
    button.addEventListener("click", () => {
      switchView(button.dataset.view, { updateHash: true });
    });
  });

  $$("[data-dashboard-view]").forEach((link) => {
    link.addEventListener("click", (event) => {
      event.preventDefault();
      switchView(link.dataset.dashboardView, { updateHash: true });
    });
  });

  $$(".filter-chip").forEach((button) => {
    button.addEventListener("click", async () => {
      currentSeverity = button.dataset.filter;
      $$(".filter-chip").forEach((chip) => chip.classList.remove("active"));
      button.classList.add("active");
      await renderFindings(currentSeverity);
    });
  });

  $("#industry-select").addEventListener("change", async (event) => {
    currentTenant = event.target.value;
    $("#dashboard-title").textContent = `${tenantLabels[currentTenant]} workspace loading`;
    await loadTenant();
  });

  $("#report-form").addEventListener("submit", generateReport);
  $("#report-prompt").addEventListener("input", () => {
    activeReportTemplateKey = null;
    $$("#report-template-list .report-template").forEach((item) => item.classList.remove("active"));
  });
  $("#report-copy").addEventListener("click", copyReportSummary);
  $("#report-download").addEventListener("click", downloadReportHtml);
  $("#report-schedule").addEventListener("click", markReportScheduled);
  $("#demo-form").addEventListener("submit", submitDemoRequest);
  $("#drawer-close").addEventListener("click", closeDetail);
  $("#detail-overlay").addEventListener("click", closeDetail);
  $("#detail-actions").addEventListener("click", async (event) => {
    const button = event.target.closest("[data-action-index]");
    if (button) {
      button.disabled = true;
      try {
        await runDrawerAction(Number(button.dataset.actionIndex));
      } catch (error) {
        button.disabled = false;
        $("#detail-body").insertAdjacentHTML(
          "afterbegin",
          `<p class="form-note">${escapeHtml(error.message)}</p>`
        );
      }
    }
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !$("#detail-drawer").hidden) {
      closeDetail();
    }
  });
  window.addEventListener("hashchange", routeDashboardHash);
  bindDashboardCards();
}

async function generateReport(event) {
  event.preventDefault();
  const output = $("#report-output");
  const prompt = $("#report-prompt").value;
  output.innerHTML = "<strong>Generating report...</strong>";
  $("#report-actions").hidden = true;
  $("#report-copy").textContent = "Copy summary";
  $("#report-schedule").textContent = "Schedule";
  try {
    const response = await fetch(`/api/reports/generate?tenant=${currentTenant}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        prompt,
        templateKey: activeReportTemplateKey,
        audience: $("#report-audience").value,
        cadence: $("#report-cadence").value,
      }),
    });
    const report = await response.json();
    if (!response.ok) {
      throw new Error(report.detail || "Unable to generate report.");
    }
    activeReport = report;
    output.innerHTML = `
      <strong>${escapeHtml(report.title)}</strong>
      <p>${escapeHtml(report.summary)}</p>
      ${keyValueGrid([
        ["Audience", report.audience],
        ["Cadence", report.cadence],
        ["Status", report.status],
        ["Confidence", `${report.confidence}%`],
        ["Data sources", report.dataSources.join(", ")],
        ["Outputs", report.exportFormats.join(", ")],
      ])}
      ${renderReportVisuals(report)}
      ${report.sections
        .map(
          (section) => `
            <div class="detail-section">
              <h3>${escapeHtml(section.heading)}</h3>
              ${detailList(section.items.map((item) => escapeHtml(item)))}
            </div>
          `
        )
        .join("")}
      <div class="task-meta">
        ${report.exportFormats.map((format) => `<span>${escapeHtml(format)}</span>`).join("")}
        <span>${report.scheduleReady ? "Schedule-ready" : "One-time report"}</span>
      </div>
    `;
    $("#report-actions").hidden = false;
    await refreshReports();
  } catch (error) {
    activeReport = null;
    output.innerHTML = `<strong>Report failed</strong><p>${escapeHtml(error.message)}</p>`;
  }
}

function reportToHtml(report) {
  return `<!doctype html>
<html>
  <head>
    <meta charset="utf-8" />
    <title>${escapeHtml(report.title)}</title>
    <style>
      body { font-family: Arial, sans-serif; color: #111827; line-height: 1.5; margin: 40px; }
      h1 { margin-bottom: 8px; }
      h2 { border-top: 1px solid #d8e0eb; padding-top: 18px; }
      li { margin-bottom: 8px; }
      .meta { color: #5d6677; font-size: 14px; }
    </style>
  </head>
  <body>
    <h1>${escapeHtml(report.title)}</h1>
    <p class="meta">Audience: ${escapeHtml(report.audience)} | Cadence: ${escapeHtml(report.cadence)} | Confidence: ${report.confidence}%</p>
    <p>${escapeHtml(report.summary)}</p>
    ${report.sections
      .map(
        (section) => `
          <h2>${escapeHtml(section.heading)}</h2>
          <ul>${section.items.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>
        `
      )
      .join("")}
  </body>
</html>`;
}

async function copyReportSummary() {
  if (!activeReport) return;
  const text = `${activeReport.title}\n\n${activeReport.summary}\n\n${activeReport.sections
    .map((section) => `${section.heading}\n${section.items.map((item) => `- ${item}`).join("\n")}`)
    .join("\n\n")}`;
  await navigator.clipboard.writeText(text);
  $("#report-copy").textContent = "Copied";
}

function downloadReportHtml() {
  if (!activeReport) return;
  const blob = new Blob([reportToHtml(activeReport)], { type: "text/html" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `${activeReport.title.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "")}.html`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 0);
}

function markReportScheduled() {
  if (!activeReport) return;
  $("#report-schedule").textContent = activeReport.scheduleReady ? "Scheduled" : "Use recurring cadence";
}

async function submitDemoRequest(event) {
  event.preventDefault();
  const note = $("#form-note");
  note.textContent = "Saving request...";
  try {
    const response = await fetch("/api/leads", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        email: $("#demo-email").value,
        companySize: $("#demo-company-size").value,
      }),
    });
    const payload = await response.json();
    if (!response.ok) {
      throw new Error(payload.error || "Unable to save request.");
    }
    note.textContent = "Demo request captured in the Risk360 database.";
    $("#demo-form").reset();
  } catch (error) {
    note.textContent = error.message;
  }
}

bindNavigation();
routeDashboardHash();
loadTenant().catch((error) => {
  console.error(error);
  $("#dashboard-title").textContent = "Risk360 API unavailable";
  $("#risk-summary").textContent =
    "Start Risk360 with .venv/bin/uvicorn risk360_app.main:app --host 127.0.0.1 --port 4173.";
});
