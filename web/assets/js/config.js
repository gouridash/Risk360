export const tenantLabels = {
  healthcare: "Healthcare",
  finance: "Financial services",
  manufacturing: "Manufacturing",
};

export const dashboardViews = new Set([
  "overview",
  "findings",
  "assets",
  "compliance",
  "guide",
  "ai",
  "remediation",
  "itsm",
  "reports",
  "integrations",
]);

export const viewLabels = {
  overview: "Risk Overview",
  findings: "Prioritized Findings",
  assets: "Asset Inventory",
  compliance: "Compliance Posture",
  guide: "Framework Guide",
  ai: "AI Analyst",
  remediation: "Remediation Queue",
  itsm: "ITSM Operations",
  reports: "Reports Center",
  integrations: "Integration Center",
};

export const connectorPlaybooks = {
  M365: {
    auth: "Microsoft Graph OAuth, read-only",
    scopes: ["Reports.Read.All", "Sites.Read.All", "SecurityEvents.Read.All"],
    checks: [
      "Anonymous sharing links with sensitive terms",
      "Mailbox delegation and inactive user access",
      "M365 secure score and evidence exports",
    ],
  },
  ENT: {
    auth: "Entra ID app registration, read-only",
    scopes: ["Directory.Read.All", "AuditLog.Read.All", "RoleManagement.Read.Directory"],
    checks: [
      "Privileged users without phishing-resistant MFA",
      "Stale accounts and risky sign-ins",
      "Role assignments and conditional-access evidence",
    ],
  },
  AWS: {
    auth: "Cross-account IAM role, SecurityAudit policy",
    scopes: ["IAM access analyzer", "Config read", "CloudTrail read"],
    checks: [
      "Wildcard IAM permissions",
      "Public storage and encryption posture",
      "CloudTrail and Config evidence for audit",
    ],
  },
  GWS: {
    auth: "Google Workspace domain-wide delegation",
    scopes: ["Admin SDK read", "Reports API read", "Drive metadata read"],
    checks: [
      "External sharing exposure",
      "Admin roles and inactive accounts",
      "Workspace audit events for evidence",
    ],
  },
  GIT: {
    auth: "GitHub App installation, read-only",
    scopes: ["Repository metadata", "Dependabot alerts", "Audit log"],
    checks: [
      "Repositories without branch protection",
      "Secret scanning and dependency findings",
      "Code change evidence for SOX and SR 11-7",
    ],
  },
  CSV: {
    auth: "Secure CSV assessment import",
    scopes: ["Asset inventory", "Manual evidence", "Assessment questionnaire"],
    checks: [
      "Legacy and on-prem systems without APIs",
      "Policy attestations and compensating controls",
      "Evidence pack import for first customer demos",
    ],
  },
};
