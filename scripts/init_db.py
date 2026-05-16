#!/usr/bin/env python3
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "risk360.db"
SCHEMA_PATH = ROOT / "data" / "schema.sql"


TENANTS = [
    {
        "slug": "healthcare",
        "name": "Acme Healthcare",
        "industry": "Healthcare",
        "risk_score": 78,
        "risk_status": "Elevated exposure",
        "risk_summary": "Identity and endpoint controls are creating the highest likelihood of account takeover and regulated data access risk.",
        "coverage_score": 82,
        "executive_brief": "Prioritize MFA enforcement for privileged users, patch unsupported clinical workstations, and close exposed file-sharing links before the next HIPAA evidence review.",
        "drivers": [
            ("Privileged users without phishing-resistant MFA", 92, "identity"),
            ("Unsupported endpoint operating systems", 81, "endpoint"),
            ("Public file links containing regulated data", 74, "data"),
            ("Inactive accounts with mailbox access", 67, "identity"),
        ],
        "asset_counts": {"user": 642, "device": 421, "application": 221},
        "timeline": [42, 64, 58, 82, 74, 91, 68, 77, 54, 49, 63, 71, 60, 45],
    },
    {
        "slug": "finance",
        "name": "Meridian Finance",
        "industry": "Financial services",
        "risk_score": 72,
        "risk_status": "Material control gaps",
        "risk_summary": "Vendor access, stale cloud permissions, and weak retention controls are the leading risks across regulated systems.",
        "coverage_score": 88,
        "executive_brief": "Review third-party administrator access, reduce excessive AWS IAM permissions, and preserve audit evidence for SOC 2 and PCI DSS controls.",
        "drivers": [
            ("Third-party administrators with standing access", 88, "identity"),
            ("IAM roles with wildcard permissions", 76, "cloud"),
            ("Unreviewed payment application access", 71, "software"),
            ("Audit log retention below policy", 58, "compliance"),
        ],
        "asset_counts": {"user": 384, "device": 318, "application": 230},
        "timeline": [34, 48, 52, 69, 62, 75, 57, 64, 55, 47, 51, 59, 44, 39],
    },
    {
        "slug": "manufacturing",
        "name": "Northstar Manufacturing",
        "industry": "Manufacturing",
        "risk_score": 84,
        "risk_status": "High operational exposure",
        "risk_summary": "Legacy devices, unmanaged remote access, and OT network segmentation issues are increasing business continuity risk.",
        "coverage_score": 76,
        "executive_brief": "Segment remote vendor access, isolate unsupported plant-floor devices, and complete endpoint coverage before expanding cloud integrations.",
        "drivers": [
            ("Remote access tools outside SSO", 95, "software"),
            ("Legacy endpoints missing EDR", 89, "endpoint"),
            ("Flat network segments in production", 84, "network"),
            ("Shared local administrator credentials", 72, "identity"),
        ],
        "asset_counts": {"user": 528, "device": 914, "application": 277},
        "timeline": [61, 72, 68, 88, 81, 96, 79, 85, 77, 73, 82, 90, 75, 69],
    },
]


FINDINGS = [
    {
        "title": "Global administrators without phishing-resistant MFA",
        "severity": "critical",
        "owner": "Identity team",
        "frameworks": ["NIST", "HIPAA", "SOC 2"],
        "status": "Open",
        "description": "Privileged accounts can approve high-impact changes using weaker authentication methods.",
        "remediation": "Require phishing-resistant MFA for all privileged roles, remove standing admin access, and create break-glass account monitoring.",
        "business_impact": "Account takeover could lead to broad system compromise and regulated data exposure.",
        "likelihood": 91,
        "affected_assets": 14,
    },
    {
        "title": "Public file shares detected with sensitive keywords",
        "severity": "critical",
        "owner": "Data security",
        "frameworks": ["HIPAA", "ISO 27001"],
        "status": "Owner assigned",
        "description": "External sharing links include content matching PHI, payment, or confidential business patterns.",
        "remediation": "Disable anonymous links, expire existing public shares, and trigger owner review for sensitive repositories.",
        "business_impact": "Sensitive information could be exposed outside approved business workflows.",
        "likelihood": 86,
        "affected_assets": 37,
    },
    {
        "title": "Endpoint encryption missing on executive laptops",
        "severity": "high",
        "owner": "Endpoint team",
        "frameworks": ["CIS", "SOC 2"],
        "status": "In progress",
        "description": "Several high-value laptops do not show current disk encryption evidence.",
        "remediation": "Force encryption policy, validate escrowed recovery keys, and block noncompliant devices from sensitive SaaS apps.",
        "business_impact": "Lost or stolen devices may expose executive email, files, or credentials.",
        "likelihood": 68,
        "affected_assets": 8,
    },
    {
        "title": "AWS IAM role allows wildcard administrative actions",
        "severity": "critical",
        "owner": "Cloud team",
        "frameworks": ["NIST", "PCI DSS"],
        "status": "Open",
        "description": "A production role allows broad administrative actions across multiple AWS services.",
        "remediation": "Replace wildcard actions with least-privilege policies and require approval for privilege escalation.",
        "business_impact": "Cloud compromise could affect production availability and customer data confidentiality.",
        "likelihood": 83,
        "affected_assets": 21,
    },
    {
        "title": "Inactive users retain mailbox delegation",
        "severity": "high",
        "owner": "IT operations",
        "frameworks": ["SOC 2", "CIS"],
        "status": "Planned",
        "description": "Disabled or inactive users still have delegation paths into active mailboxes.",
        "remediation": "Remove mailbox delegation for inactive identities and automate access cleanup during offboarding.",
        "business_impact": "Dormant access paths create avoidable identity and data exposure.",
        "likelihood": 72,
        "affected_assets": 19,
    },
    {
        "title": "Security awareness training overdue for finance users",
        "severity": "medium",
        "owner": "GRC",
        "frameworks": ["NIST", "ISO 27001"],
        "status": "Scheduled",
        "description": "A high-risk business unit has not completed annual training requirements.",
        "remediation": "Run targeted training, track completion by manager, and flag overdue users in quarterly access review.",
        "business_impact": "Phishing resilience and audit readiness are weakened for a sensitive department.",
        "likelihood": 55,
        "affected_assets": 44,
    },
]

COMPLIANCE = [
    ("NIST CSF", 76, "21 controls need evidence", 21),
    ("HIPAA", 69, "Access and audit controls exposed", 18),
    ("SOC 2", 82, "Vendor review gaps remaining", 11),
    ("CIS Controls", 74, "Endpoint baseline drift", 16),
    ("PCI DSS", 88, "Logging review due", 7),
    ("ISO 27001", 79, "Risk treatment updates needed", 13),
    ("ISO 42001:2023", 64, "AI management system evidence needed", 17),
    ("EU AI Act", 58, "AI system inventory and risk classification gaps", 22),
    ("SR 11-7", 71, "Model risk validation records incomplete", 12),
    ("DORA", 73, "ICT resilience evidence needs review", 15),
    ("NIST AI RMF", 67, "AI govern, map, measure, manage gaps", 18),
    ("MAS TRM", 70, "Technology risk controls need evidence", 14),
    ("SOX", 84, "Access and change evidence mostly ready", 8),
]

INTEGRATIONS = [
    ("M365", "Microsoft 365", "Productivity", "Connected", 91, "12 minutes ago"),
    ("ENT", "Entra ID", "Identity", "Connected", 94, "8 minutes ago"),
    ("AWS", "Amazon Web Services", "Cloud", "Needs scope", 62, "2 days ago"),
    ("GWS", "Google Workspace", "Productivity", "Available", 0, "Not connected"),
    ("GIT", "GitHub", "Code", "Available", 0, "Not connected"),
    ("CSV", "Assessment import", "Assessment", "Ready", 100, "Today"),
]

TASKS = [
    ("Enforce phishing-resistant MFA for privileged roles", "critical", "Identity team", 3, "Open", "Reduces account takeover blast radius."),
    ("Expire anonymous sharing links with sensitive content", "critical", "Data security", 2, "Owner assigned", "Reduces regulated data exposure."),
    ("Replace wildcard AWS IAM policies", "high", "Cloud team", 7, "Open", "Improves least-privilege posture."),
    ("Validate disk encryption on executive endpoints", "high", "Endpoint team", 5, "In progress", "Protects sensitive device data."),
]

ASSET_SAMPLES = [
    ("user", "Avery Chen", "Identity team", "Entra ID", "critical", "Privileged", "2026-05-11", {"mfa": "weak", "role": "Global Admin"}),
    ("user", "Jordan Miles", "Finance", "Microsoft 365", "high", "Active", "2026-05-10", {"mfa": "enabled", "mailboxDelegation": "review"}),
    ("device", "EXEC-LT-044", "Endpoint team", "Intune", "high", "Encryption missing", "2026-05-11", {"os": "macOS", "edr": "active"}),
    ("device", "CLINIC-WS-102", "Clinical IT", "CSV import", "critical", "Unsupported OS", "2026-05-09", {"os": "Windows 10 21H1", "edr": "missing"}),
    ("application", "Payroll Portal", "Finance", "SSO inventory", "high", "SAML configured", "2026-05-08", {"sso": "partial", "reviewDue": "yes"}),
    ("application", "Legacy VPN", "IT operations", "Assessment import", "critical", "Outside SSO", "2026-05-07", {"mfa": "not enforced", "users": 38}),
]


def insert_tenant(cursor, tenant):
    cursor.execute(
        """
        INSERT INTO tenants
          (slug, name, industry, risk_score, risk_status, risk_summary, coverage_score, executive_brief)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            tenant["slug"],
            tenant["name"],
            tenant["industry"],
            tenant["risk_score"],
            tenant["risk_status"],
            tenant["risk_summary"],
            tenant["coverage_score"],
            tenant["executive_brief"],
        ),
    )
    tenant_id = cursor.lastrowid

    for label, value, category in tenant["drivers"]:
        cursor.execute(
            "INSERT INTO risk_drivers (tenant_id, label, value, category) VALUES (?, ?, ?, ?)",
            (tenant_id, label, value, category),
        )

    for asset_type, count in tenant["asset_counts"].items():
        for index in range(count):
            sample = ASSET_SAMPLES[index % len(ASSET_SAMPLES)]
            cursor.execute(
                """
                INSERT INTO assets
                  (tenant_id, asset_type, name, owner, source, risk_level, status, last_seen, metadata_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    tenant_id,
                    asset_type,
                    f"{sample[1]} {index + 1}" if index else sample[1],
                    sample[2],
                    sample[3],
                    sample[4],
                    sample[5],
                    sample[6],
                    json.dumps(sample[7]),
                ),
            )

    for finding in FINDINGS:
        cursor.execute(
            """
            INSERT INTO findings
              (tenant_id, title, severity, owner, frameworks_json, status, description,
               remediation, business_impact, likelihood, affected_assets)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                tenant_id,
                finding["title"],
                finding["severity"],
                finding["owner"],
                json.dumps(finding["frameworks"]),
                finding["status"],
                finding["description"],
                finding["remediation"],
                finding["business_impact"],
                finding["likelihood"],
                finding["affected_assets"],
            ),
        )

    for framework, score, detail, open_findings in COMPLIANCE:
        adjusted = max(45, min(98, score + (82 - tenant["risk_score"]) // 3))
        cursor.execute(
            """
            INSERT INTO compliance_controls
              (tenant_id, framework, score, detail, open_findings)
            VALUES (?, ?, ?, ?, ?)
            """,
            (tenant_id, framework, adjusted, detail, open_findings),
        )

    for code, name, category, status, coverage, last_sync in INTEGRATIONS:
        cursor.execute(
            """
            INSERT INTO integrations
              (tenant_id, code, name, category, status, coverage, last_sync)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (tenant_id, code, name, category, status, coverage, last_sync),
        )

    for task in TASKS:
        cursor.execute(
            """
            INSERT INTO remediation_tasks
              (tenant_id, title, priority, owner, due_days, status, impact)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (tenant_id, *task),
        )

    for day_index, value in enumerate(tenant["timeline"], 1):
        cursor.execute(
            "INSERT INTO timeline_points (tenant_id, day_index, exposure_count) VALUES (?, ?, ?)",
            (tenant_id, day_index, value),
        )


def main():
    DB_PATH.parent.mkdir(exist_ok=True)
    with sqlite3.connect(DB_PATH) as connection:
        connection.executescript(SCHEMA_PATH.read_text())
        cursor = connection.cursor()
        for table in [
            "leads",
            "timeline_points",
            "remediation_tasks",
            "integrations",
            "compliance_controls",
            "findings",
            "assets",
            "risk_drivers",
            "tenants",
        ]:
            cursor.execute(f"DELETE FROM {table}")
        for tenant in TENANTS:
            insert_tenant(cursor, tenant)
        connection.commit()
    print(f"Seeded {DB_PATH}")


if __name__ == "__main__":
    main()
