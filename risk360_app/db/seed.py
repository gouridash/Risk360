import importlib.util
from pathlib import Path

from psycopg.types.json import Jsonb

from risk360_app.config import ROOT


LEGACY_SEED = ROOT / "scripts" / "init_db.py"


def load_seed_constants():
    spec = importlib.util.spec_from_file_location("legacy_seed", LEGACY_SEED)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def seed(connection):
    data = load_seed_constants()
    with connection.cursor() as cursor:
        for tenant in data.TENANTS:
            cursor.execute(
                """
                INSERT INTO tenants
                  (slug, name, industry, risk_score, risk_status, risk_summary, coverage_score, executive_brief)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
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
            tenant_id = cursor.fetchone()["id"]

            for label, value, category in tenant["drivers"]:
                cursor.execute(
                    """
                    INSERT INTO risk_drivers (tenant_id, label, value, category)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (tenant_id, label, value, category),
                )

            for asset_type, count in tenant["asset_counts"].items():
                for index in range(count):
                    sample = data.ASSET_SAMPLES[index % len(data.ASSET_SAMPLES)]
                    cursor.execute(
                        """
                        INSERT INTO assets
                          (tenant_id, asset_type, name, owner, source, risk_level, status, last_seen, metadata)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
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
                            Jsonb(sample[7]),
                        ),
                    )

            for finding in data.FINDINGS:
                cursor.execute(
                    """
                    INSERT INTO findings
                      (tenant_id, title, severity, owner, frameworks, status, description,
                       remediation, business_impact, likelihood, affected_assets)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        tenant_id,
                        finding["title"],
                        finding["severity"],
                        finding["owner"],
                        finding["frameworks"],
                        finding["status"],
                        finding["description"],
                        finding["remediation"],
                        finding["business_impact"],
                        finding["likelihood"],
                        finding["affected_assets"],
                    ),
                )

            for framework, score, detail, open_findings in data.COMPLIANCE:
                adjusted = max(45, min(98, score + (82 - tenant["risk_score"]) // 3))
                cursor.execute(
                    """
                    INSERT INTO compliance_controls
                      (tenant_id, framework, score, detail, open_findings)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (tenant_id, framework, adjusted, detail, open_findings),
                )

            for code, name, category, status, coverage, last_sync in data.INTEGRATIONS:
                cursor.execute(
                    """
                    INSERT INTO integrations
                      (tenant_id, code, name, category, status, coverage, last_sync)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (tenant_id, code, name, category, status, coverage, last_sync),
                )

            for task in data.TASKS:
                cursor.execute(
                    """
                    INSERT INTO remediation_tasks
                      (tenant_id, title, priority, owner, due_days, status, impact)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (tenant_id, *task),
                )

            for day_index, value in enumerate(tenant["timeline"], 1):
                cursor.execute(
                    """
                    INSERT INTO timeline_points (tenant_id, day_index, exposure_count)
                    VALUES (%s, %s, %s)
                    """,
                    (tenant_id, day_index, value),
                )

            seed_ai_context(cursor, tenant_id, tenant)
            seed_guide_context(cursor, tenant_id, tenant)
            seed_report_context(cursor, tenant_id, tenant)
            seed_itsm_context(cursor, tenant_id, tenant)


def seed_ai_context(cursor, tenant_id, tenant):
    edges = [
        (
            "Privileged users without phishing-resistant MFA",
            "finding",
            "Global administrators",
            "identity",
            "creates takeover path to",
            92,
        ),
        (
            "Public file links containing regulated data",
            "finding",
            "HIPAA evidence repository",
            "data",
            "exposes",
            86,
        ),
        (
            "AWS IAM role allows wildcard administrative actions",
            "finding",
            "Production cloud account",
            "cloud",
            "can administer",
            83,
        ),
        (
            "Endpoint encryption missing on executive laptops",
            "finding",
            "Executive devices",
            "device",
            "weakens protection for",
            68,
        ),
    ]
    for edge in edges:
        cursor.execute(
            """
            INSERT INTO risk_graph_edges
              (tenant_id, source_label, source_type, target_label, target_type, relationship, weight)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (tenant_id, *edge),
        )

    insights = [
        (
            "attack_path",
            "Identity-to-data exposure path",
            "Privileged identities with weaker MFA can reach sensitive collaboration data through delegated access and public sharing gaps.",
            88,
            [
                "Global administrators without phishing-resistant MFA",
                "Public file shares detected with sensitive keywords",
                tenant["industry"],
            ],
        ),
        (
            "remediation",
            "Fastest risk reduction sequence",
            "The best first move is to enforce privileged MFA, then close public shares, then remove broad cloud permissions.",
            84,
            [
                "MFA enforcement",
                "Sharing link expiration",
                "Least-privilege cloud policy",
            ],
        ),
        (
            "executive",
            "Board-ready cyber risk narrative",
            "The current risk posture is driven by toxic combinations of identity, endpoint, cloud, and data exposure rather than one isolated tool finding.",
            81,
            [
                "Unified exposure model",
                "Risk graph",
                "Compliance mapping",
            ],
        ),
    ]
    for insight in insights:
        cursor.execute(
            """
            INSERT INTO ai_insights
              (tenant_id, insight_type, title, summary, confidence, evidence)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (tenant_id, insight[0], insight[1], insight[2], insight[3], Jsonb(insight[4])),
        )

    playbooks = [
        (
            "Privileged MFA enforcement",
            "critical identity finding",
            [
                "Identify privileged users without phishing-resistant MFA.",
                "Notify identity owner and create an emergency change window.",
                "Enforce MFA policy and monitor break-glass exceptions.",
                "Collect evidence for NIST, SOC 2, and HIPAA mappings.",
            ],
            "guided",
        ),
        (
            "Sensitive sharing containment",
            "public sensitive sharing finding",
            [
                "Inventory anonymous links with sensitive terms.",
                "Expire public links and move exceptions to owner approval.",
                "Send owners a review summary.",
                "Attach evidence to compliance control records.",
            ],
            "semi-automated",
        ),
    ]
    for playbook in playbooks:
        cursor.execute(
            """
            INSERT INTO ai_playbooks (tenant_id, name, trigger, steps, automation_level)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (tenant_id, playbook[0], playbook[1], Jsonb(playbook[2]), playbook[3]),
        )


def seed_itsm_context(cursor, tenant_id, tenant):
    slug = tenant["slug"]
    connectors = [
        (
            "jira",
            "Jira Service Management",
            "Connected",
            "OAuth 2.0",
            f"{slug.upper()}-SEC",
            True,
            True,
            True,
            "3 minutes ago",
        ),
        (
            "servicenow",
            "ServiceNow ITSM",
            "Connected",
            "OAuth + table API",
            "Cyber Risk Response",
            True,
            True,
            True,
            "8 minutes ago",
        ),
        (
            "remedy",
            "BMC Remedy",
            "Admin approval needed",
            "API user + approval group",
            "Security Change Queue",
            False,
            False,
            True,
            "Not connected",
        ),
    ]
    connector_ids = {}
    for connector in connectors:
        cursor.execute(
            """
            INSERT INTO itsm_connectors
              (tenant_id, tool_key, name, status, auth_mode, project_or_queue,
               auto_create_enabled, auto_close_enabled, approval_required, last_sync)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (tenant_id, *connector),
        )
        connector_ids[connector[0]] = cursor.fetchone()["id"]

    tickets = [
        (
            "jira",
            "finding",
            "Privileged users without phishing-resistant MFA",
            f"{slug.upper()}-1042",
            "Enforce phishing-resistant MFA for privileged users",
            "critical",
            "Identity operations",
            "approval_pending",
            "pending_admin_approval",
            "AI recommends creating a phased privileged-access policy change, notifying owners, enforcing FIDO2/passkey MFA, and collecting sign-in evidence after rollout.",
            "Rollback by restoring the previous conditional-access policy version and retaining break-glass monitoring for emergency access.",
        ),
        (
            "servicenow",
            "finding",
            "Public file links containing regulated data",
            f"INC00{tenant_id}4812",
            "Expire public sharing links with sensitive data",
            "high",
            "Collaboration security",
            "in_progress",
            "approved",
            "AI approved link expiration for anonymous shares that match regulated-data keywords, with owner notification and exception logging.",
            "Restore specific links only through owner-approved exceptions and retain the audit log for compliance evidence.",
        ),
        (
            "remedy",
            "change",
            "AWS IAM role allows wildcard administrative actions",
            f"CHG00{tenant_id}0817",
            "Replace wildcard AWS IAM actions with least privilege",
            "high",
            "Cloud platform",
            "waiting_admin_approval",
            "pending_admin_approval",
            "AI recommends a controlled change window, policy simulation, least-privilege replacement, and access analyzer verification before closure.",
            "Reattach the previous IAM policy version if production checks fail, then reopen the change for manual review.",
        ),
    ]
    for ticket in tickets:
        tool_key = ticket[0]
        cursor.execute(
            """
            INSERT INTO itsm_tickets
              (tenant_id, connector_id, source_type, source_title, external_key, title,
               priority, owner, status, approval_state, ai_recommendation, rollback_plan)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (tenant_id, connector_ids[tool_key], *ticket[1:]),
        )
        ticket_id = cursor.fetchone()["id"]
        cursor.execute(
            """
            INSERT INTO itsm_ticket_events (ticket_id, event_type, actor, detail)
            VALUES (%s, %s, %s, %s)
            """,
            (
                ticket_id,
                "created",
                "Risk360 AI",
                "Ticket created from prioritized exposure context with remediation plan and rollback notes.",
            ),
        )


def seed_guide_context(cursor, tenant_id, tenant):
    controls = [
        (
            "NIST 800-53 Rev. 5",
            "IA-2",
            "Identification and Authentication",
            "Privileged user authentication",
            "needs_review",
            ["Entra ID", "Okta", "Duo", "Microsoft 365"],
            4,
            "partial",
            "Identity access policy stored in SharePoint",
            "Legacy admin accounts need documented exception review every 30 days.",
            "Prioritize phishing-resistant MFA for privileged users, then attach sign-in evidence and conditional-access policy exports.",
        ),
        (
            "ISO 27001:2022",
            "A.5.9",
            "Asset Management",
            "Inventory of information and associated assets",
            "mapped",
            ["Intune", "SentinelOne", "AWS", "Microsoft 365", "CSV assessment"],
            2,
            "ready",
            "Risk360 asset inventory",
            "No active exception. Imported assets should be reconciled weekly.",
            "Use the asset report to show owner, source, business criticality, and control issues in ISO-ready format.",
        ),
        (
            "CIS Controls v8",
            "4.1",
            "Secure Configuration",
            "Establish and maintain secure configuration process",
            "needs_review",
            ["CrowdStrike", "SentinelOne", "Intune", "NinjaOne", "Automox"],
            5,
            "missing",
            "Endpoint baseline draft",
            "Factory-floor devices are temporarily excluded from standard hardening.",
            "Collect endpoint policy exports, close tamper-protection gaps, and require expiration dates for excluded devices.",
        ),
        (
            "MITRE ATT&CK",
            "T1078",
            "Valid Accounts",
            "Stolen or stale account abuse",
            "mapped",
            ["Entra ID", "Microsoft 365", "Okta", "Security awareness"],
            3,
            "partial",
            "Access review procedure",
            "Inactive service identities require owner sign-off before disablement.",
            "Correlate inactive accounts, mailbox delegation, leaked credentials, and failed phishing simulations into one identity attack path.",
        ),
        (
            "SOC 2",
            "CC6.6",
            "Logical Access",
            "Prevent unauthorized access to systems and data",
            "mapped",
            ["Microsoft 365", "Google Workspace", "AWS IAM", "GitHub"],
            3,
            "partial",
            "Data access control policy",
            "Public sharing exceptions require business owner and expiry date.",
            "Expire anonymous links, document approved exceptions, and attach evidence from collaboration platforms.",
        ),
        (
            "ISO 42001:2023",
            "6.1",
            "AI Management System",
            "AI risk assessment and treatment",
            "needs_review",
            ["Azure AI Foundry", "Microsoft 365 Copilot", "GitHub Copilot", "GRC evidence"],
            3,
            "partial",
            "AI use policy draft",
            "AI systems used by business teams require inventory owner validation.",
            "Build an AI system inventory, classify risk, attach approval evidence, and review treatment plans with timestamped artifacts.",
        ),
        (
            "EU AI Act (2024/1689)",
            "Article 9",
            "Risk Management",
            "High-risk AI system risk controls",
            "needs_review",
            ["Azure AI", "HR systems", "Identity governance", "Audit log export"],
            4,
            "missing",
            "No formal EU AI Act evidence source configured",
            "Potential high-risk use cases need legal and business owner confirmation.",
            "Identify AI use cases, classify high-risk systems, record human oversight controls, and produce auditor-verifiable evidence.",
        ),
        (
            "SR 11-7",
            "Model validation",
            "Model Risk Management",
            "Independent model validation evidence",
            "mapped",
            ["Model registry", "GitHub", "Change approvals", "ServiceNow"],
            2,
            "partial",
            "Model governance checklist",
            "Legacy analytics models need validation owner assignment.",
            "Connect model inventory, validation approvals, source control evidence, and change tickets into one model-risk report.",
        ),
        (
            "DORA",
            "ICT Risk",
            "Operational Resilience",
            "ICT third-party and resilience controls",
            "needs_review",
            ["AWS", "Microsoft 365", "ServiceNow", "Vendor register"],
            3,
            "partial",
            "ICT resilience policy",
            "Critical vendor dependencies require resilience evidence review.",
            "Map critical ICT services, ticket evidence, vendor dependencies, and incident response tests for DORA-ready reporting.",
        ),
        (
            "NIST AI RMF",
            "Govern",
            "AI Risk Management",
            "Govern, map, measure, and manage AI risks",
            "needs_review",
            ["Azure AI", "GitHub", "Security assessment", "Policy library"],
            3,
            "missing",
            "AI governance evidence not yet attached",
            "AI project intake is handled manually and needs standardized evidence.",
            "Create AI asset records, link model owners, document risk decisions, and collect monitoring evidence against AI RMF functions.",
        ),
        (
            "MAS TRM",
            "Technology Risk",
            "Financial Technology Risk",
            "Technology risk management controls",
            "mapped",
            ["Entra ID", "AWS", "GitHub", "Endpoint tools"],
            2,
            "partial",
            "Technology risk register",
            "Regional control mapping needs compliance owner review.",
            "Use identity, cloud, endpoint, and code evidence to produce MAS TRM control status for technology risk teams.",
        ),
        (
            "SOX",
            "ITGC",
            "Financial Reporting Controls",
            "Access and change management evidence",
            "mapped",
            ["Entra ID", "GitHub", "ServiceNow", "Microsoft 365"],
            2,
            "ready",
            "SOX ITGC evidence workspace",
            "No active exception. Quarterly access recertification still required.",
            "Correlate privileged access, repository changes, and ITSM approvals into SOX-ready ITGC evidence.",
        ),
    ]
    for control in controls:
        cursor.execute(
            """
            INSERT INTO guide_controls
              (tenant_id, framework, control_id, family, title, status,
               mapped_technologies, mapped_findings, evidence_status,
               policy_source, exception_summary, ai_guidance)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (tenant_id, *control),
        )


def seed_report_context(cursor, tenant_id, tenant):
    templates = [
        (
            "iso-asset-inventory",
            "ISO 27001 Asset Inventory",
            "Auditor",
            "Weekly",
            "Generate ISO 27001 asset inventory with control issues and actionable recommendations.",
            "Inventory users, devices, applications, owners, evidence status, and ISO control gaps.",
            ["PDF", "CSV", "Executive email"],
            ["Assets", "Findings", "Framework Guide", "Compliance"],
        ),
        (
            "executive-risk-brief",
            "Executive Risk Brief",
            "Board / leadership",
            "Monthly",
            "Create an executive cyber risk brief with top business risks, trend, and next actions.",
            "Board-ready summary of risk posture, highest-impact findings, and business recommendations.",
            ["PDF", "Slides", "Email"],
            ["Overview", "Findings", "AI Insights", "ITSM"],
        ),
        (
            "remediation-owner-pack",
            "Remediation Owner Pack",
            "IT and security owners",
            "Daily",
            "Create a remediation owner report with tickets, owners, approvals, and evidence needed.",
            "Operational work queue for teams that need to fix, verify, and close security issues.",
            ["CSV", "Jira export", "ServiceNow export"],
            ["Remediation", "ITSM", "Findings", "Assets"],
        ),
        (
            "control-evidence-gap",
            "Control Evidence Gap Report",
            "Compliance / GRC",
            "Biweekly",
            "Show controls missing evidence, policy source, exceptions, and mapped technologies.",
            "Control-by-control evidence plan with policy source, exception notes, and AI guidance.",
            ["PDF", "CSV", "Evidence package"],
            ["Framework Guide", "Compliance", "Integrations"],
        ),
        (
            "ai-compliance-board-report",
            "AI Compliance Board Report",
            "Board / leadership",
            "Monthly",
            "Create a board-ready AI compliance report mapped to ISO 42001, EU AI Act, SR 11-7, DORA, NIST AI RMF, MAS TRM, and SOX.",
            "AI governance posture, automated control checks, evidence status, and executive-ready remediation priorities.",
            ["PDF", "Slides", "Evidence package"],
            ["AI systems", "Framework Guide", "Integrations", "ITSM"],
        ),
    ]
    template_ids = {}
    for template in templates:
        cursor.execute(
            """
            INSERT INTO report_templates
              (tenant_id, template_key, title, audience, cadence, prompt,
               description, output_formats, data_sources)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (tenant_id, *template),
        )
        template_ids[template[0]] = cursor.fetchone()["id"]

    runs = [
        (
            "iso-asset-inventory",
            "ISO 27001 Asset Inventory Brief",
            "Auditor",
            "ready",
            "Compliance lead",
            "Weekly",
            ["PDF", "CSV"],
            "Prepared asset inventory with owner, source, risk level, mapped controls, and open evidence gaps.",
        ),
        (
            "executive-risk-brief",
            f"{tenant['name']} Executive Risk Brief",
            "Board / leadership",
            "scheduled",
            "CISO",
            "Monthly",
            ["PDF", "Email"],
            f"{tenant['risk_status']} posture is driven by identity, endpoint, and SaaS exposure combinations.",
        ),
        (
            "remediation-owner-pack",
            "Remediation Owner Pack",
            "IT and security owners",
            "draft",
            "Security operations",
            "Daily",
            ["CSV", "Jira export"],
            "Owner-ready remediation pack with ticket state, approval status, and evidence collection steps.",
        ),
        (
            "ai-compliance-board-report",
            "AI Compliance Board Report",
            "Board / leadership",
            "scheduled",
            "AI governance",
            "Monthly",
            ["PDF", "Slides"],
            "Board-ready AI compliance view covering ISO 42001, EU AI Act, SR 11-7, DORA, NIST AI RMF, MAS TRM, and SOX evidence.",
        ),
    ]
    for run in runs:
        template_key = run[0]
        template_prompt = next(template[4] for template in templates if template[0] == template_key)
        cursor.execute(
            """
            INSERT INTO report_runs
              (tenant_id, template_id, title, prompt, audience, status, owner,
               cadence, output_formats, next_run_at, summary)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, now() + interval '7 days', %s)
            """,
            (tenant_id, template_ids[template_key], run[1], template_prompt, *run[2:]),
        )
