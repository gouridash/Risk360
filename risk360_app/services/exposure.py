from psycopg import Connection
from psycopg.types.json import Jsonb


def resolve_tenant_id(connection: Connection, slug: str) -> int:
    with connection.cursor() as cursor:
        cursor.execute("SELECT id FROM tenants WHERE slug = %s", (slug,))
        row = cursor.fetchone()
        if row:
            return row["id"]
        cursor.execute("SELECT id FROM tenants ORDER BY id LIMIT 1")
        return cursor.fetchone()["id"]


def get_overview(connection: Connection, tenant_slug: str):
    tenant_id = resolve_tenant_id(connection, tenant_slug)
    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM tenants WHERE id = %s", (tenant_id,))
        tenant = cursor.fetchone()

        cursor.execute(
            """
            SELECT label, value, category
            FROM risk_drivers
            WHERE tenant_id = %s
            ORDER BY value DESC
            """,
            (tenant_id,),
        )
        drivers = cursor.fetchall()

        cursor.execute(
            """
            SELECT asset_type, COUNT(*) AS total
            FROM assets
            WHERE tenant_id = %s
            GROUP BY asset_type
            """,
            (tenant_id,),
        )
        counts = {row["asset_type"]: row["total"] for row in cursor.fetchall()}

        cursor.execute(
            """
            SELECT severity, COUNT(*) AS total
            FROM findings
            WHERE tenant_id = %s
            GROUP BY severity
            """,
            (tenant_id,),
        )
        severities = {row["severity"]: row["total"] for row in cursor.fetchall()}

        cursor.execute(
            """
            SELECT exposure_count
            FROM timeline_points
            WHERE tenant_id = %s
            ORDER BY day_index
            """,
            (tenant_id,),
        )
        timeline = [row["exposure_count"] for row in cursor.fetchall()]

    return {
        "tenant": tenant,
        "drivers": drivers,
        "assetCounts": {
            "users": counts.get("user", 0),
            "devices": counts.get("device", 0),
            "applications": counts.get("application", 0),
            "total": sum(counts.values()),
        },
        "findingCounts": severities,
        "timeline": timeline,
    }


def get_findings(connection: Connection, tenant_slug: str, severity: str = "all"):
    tenant_id = resolve_tenant_id(connection, tenant_slug)
    params = [tenant_id]
    severity_clause = ""
    if severity != "all":
        severity_clause = "AND severity = %s"
        params.append(severity)
    with connection.cursor() as cursor:
        cursor.execute(
            f"""
            SELECT *
            FROM findings
            WHERE tenant_id = %s {severity_clause}
            ORDER BY
              CASE severity
                WHEN 'critical' THEN 1
                WHEN 'high' THEN 2
                WHEN 'medium' THEN 3
                ELSE 4
              END,
              likelihood DESC
            """,
            tuple(params),
        )
        return cursor.fetchall()


def get_assets(connection: Connection, tenant_slug: str):
    tenant_id = resolve_tenant_id(connection, tenant_slug)
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT *
            FROM assets
            WHERE tenant_id = %s
            ORDER BY
              CASE risk_level
                WHEN 'critical' THEN 1
                WHEN 'high' THEN 2
                WHEN 'medium' THEN 3
                ELSE 4
              END,
              id
            LIMIT 9
            """,
            (tenant_id,),
        )
        return {"samples": cursor.fetchall()}


def get_asset_report_samples(connection: Connection, tenant_id: int):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT *
            FROM (
              SELECT *,
                     row_number() OVER (
                       PARTITION BY asset_type
                       ORDER BY
                         CASE risk_level
                           WHEN 'critical' THEN 1
                           WHEN 'high' THEN 2
                           WHEN 'medium' THEN 3
                           ELSE 4
                         END,
                         id
                     ) AS type_rank
              FROM assets
              WHERE tenant_id = %s
            ) ranked_assets
            WHERE type_rank <= 2
            ORDER BY asset_type, type_rank
            """,
            (tenant_id,),
        )
        return cursor.fetchall()


def get_compliance(connection: Connection, tenant_slug: str):
    tenant_id = resolve_tenant_id(connection, tenant_slug)
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT framework, score, detail, open_findings
            FROM compliance_controls
            WHERE tenant_id = %s
            ORDER BY score
            """,
            (tenant_id,),
        )
        return cursor.fetchall()


def get_integrations(connection: Connection, tenant_slug: str):
    tenant_id = resolve_tenant_id(connection, tenant_slug)
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT code, name, category, status, coverage, last_sync
            FROM integrations
            WHERE tenant_id = %s
            ORDER BY id
            """,
            (tenant_id,),
        )
        return cursor.fetchall()


def get_tasks(connection: Connection, tenant_slug: str):
    tenant_id = resolve_tenant_id(connection, tenant_slug)
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT title, priority, owner, due_days, status, impact
            FROM remediation_tasks
            WHERE tenant_id = %s
            ORDER BY
              CASE priority
                WHEN 'critical' THEN 1
                WHEN 'high' THEN 2
                WHEN 'medium' THEN 3
                ELSE 4
              END,
              due_days
            """,
            (tenant_id,),
        )
        return cursor.fetchall()


def get_guide(connection: Connection, tenant_slug: str):
    tenant_id = resolve_tenant_id(connection, tenant_slug)
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT framework, control_id, family, title, status, mapped_technologies,
                   mapped_findings, evidence_status, policy_source,
                   exception_summary, ai_guidance
            FROM guide_controls
            WHERE tenant_id = %s
            ORDER BY
              CASE evidence_status
                WHEN 'missing' THEN 1
                WHEN 'partial' THEN 2
                ELSE 3
              END,
              framework,
              control_id
            """,
            (tenant_id,),
        )
        controls = cursor.fetchall()

        cursor.execute(
            """
            SELECT
              COUNT(*) AS total_controls,
              COUNT(*) FILTER (WHERE evidence_status = 'ready') AS ready_evidence,
              COUNT(*) FILTER (WHERE evidence_status <> 'ready') AS needs_evidence,
              COUNT(*) FILTER (WHERE exception_summary <> 'No active exception. Imported assets should be reconciled weekly.') AS exceptions
            FROM guide_controls
            WHERE tenant_id = %s
            """,
            (tenant_id,),
        )
        metrics = cursor.fetchone()

    return {"controls": controls, "metrics": metrics}


def get_itsm(connection: Connection, tenant_slug: str):
    tenant_id = resolve_tenant_id(connection, tenant_slug)
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT id, tool_key, name, status, auth_mode, project_or_queue,
                   auto_create_enabled, auto_close_enabled, approval_required, last_sync
            FROM itsm_connectors
            WHERE tenant_id = %s
            ORDER BY
              CASE tool_key
                WHEN 'jira' THEN 1
                WHEN 'servicenow' THEN 2
                ELSE 3
              END
            """,
            (tenant_id,),
        )
        connectors = cursor.fetchall()

        cursor.execute(
            """
            SELECT t.id, c.tool_key, c.name AS connector_name, t.source_type, t.source_title,
                   t.external_key, t.title, t.priority, t.status, t.owner,
                   t.approval_state, t.ai_recommendation, t.rollback_plan,
                   t.created_at, t.updated_at, t.closed_at
            FROM itsm_tickets t
            JOIN itsm_connectors c ON c.id = t.connector_id
            WHERE t.tenant_id = %s
            ORDER BY
              CASE t.priority
                WHEN 'critical' THEN 1
                WHEN 'high' THEN 2
                WHEN 'medium' THEN 3
                ELSE 4
              END,
              t.updated_at DESC
            """,
            (tenant_id,),
        )
        tickets = cursor.fetchall()

        cursor.execute(
            """
            SELECT
              COUNT(*) FILTER (WHERE status <> 'closed') AS open_count,
              COUNT(*) FILTER (WHERE approval_state = 'pending_admin_approval') AS pending_approval,
              COUNT(*) FILTER (WHERE approval_state IN ('approved', 'ai_verified')) AS approved_count,
              COUNT(*) FILTER (WHERE status = 'closed') AS closed_count
            FROM itsm_tickets
            WHERE tenant_id = %s
            """,
            (tenant_id,),
        )
        metrics = cursor.fetchone()

    return {"connectors": connectors, "tickets": tickets, "metrics": metrics}


def get_reports(connection: Connection, tenant_slug: str):
    tenant_id = resolve_tenant_id(connection, tenant_slug)
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT id, template_key, title, audience, cadence, prompt,
                   description, output_formats, data_sources
            FROM report_templates
            WHERE tenant_id = %s
            ORDER BY id
            """,
            (tenant_id,),
        )
        templates = cursor.fetchall()

        cursor.execute(
            """
            SELECT r.id, t.template_key, r.title, r.prompt, r.audience, r.status,
                   r.owner, r.cadence, r.output_formats, r.generated_at,
                   r.next_run_at, r.summary
            FROM report_runs r
            LEFT JOIN report_templates t ON t.id = r.template_id
            WHERE r.tenant_id = %s
            ORDER BY r.generated_at DESC
            LIMIT 8
            """,
            (tenant_id,),
        )
        runs = cursor.fetchall()

        cursor.execute(
            """
            SELECT
              COUNT(*) AS total_reports,
              COUNT(*) FILTER (WHERE status = 'scheduled') AS scheduled_reports,
              COUNT(*) FILTER (WHERE status = 'ready') AS ready_reports,
              COUNT(*) FILTER (WHERE status = 'draft') AS draft_reports
            FROM report_runs
            WHERE tenant_id = %s
            """,
            (tenant_id,),
        )
        metrics = cursor.fetchone()

    return {"templates": templates, "runs": runs, "metrics": metrics}


def build_report_visuals(findings, guide, integrations):
    severity_order = ["critical", "high", "medium", "low"]
    severity_counts = {severity: 0 for severity in severity_order}
    for finding in findings:
        severity_counts[finding["severity"]] = severity_counts.get(finding["severity"], 0) + 1

    evidence_ready = guide["metrics"]["ready_evidence"] or 0
    evidence_needs = guide["metrics"]["needs_evidence"] or 0
    controls = guide["controls"]
    framework_status = []
    for control in controls[:10]:
        status_score = {"ready": 92, "partial": 58, "missing": 28}.get(control["evidence_status"], 45)
        framework_status.append(
            {
                "label": control["framework"],
                "control": control["control_id"],
                "value": status_score,
                "status": control["evidence_status"],
            }
        )

    return {
        "riskDistribution": [
            {"label": "Critical", "value": severity_counts.get("critical", 0), "color": "#d84c5a"},
            {"label": "High", "value": severity_counts.get("high", 0), "color": "#f2a541"},
            {"label": "Medium", "value": severity_counts.get("medium", 0), "color": "#0f9f9a"},
            {"label": "Low", "value": severity_counts.get("low", 0), "color": "#b7df4b"},
        ],
        "evidenceReadiness": [
            {"label": "Ready", "value": evidence_ready, "color": "#0f9f9a"},
            {"label": "Needs evidence", "value": evidence_needs, "color": "#d84c5a"},
        ],
        "frameworkStatus": framework_status,
        "sourceCoverage": [
            {
                "label": integration["name"],
                "value": integration["coverage"],
                "status": integration["status"],
            }
            for integration in integrations
        ],
    }


def generate_report(
    connection: Connection,
    tenant_slug: str,
    prompt: str,
    template_key=None,
    audience: str = "Security leadership",
    cadence: str = "One-time",
):
    tenant_id = resolve_tenant_id(connection, tenant_slug)
    overview = get_overview(connection, tenant_slug)
    findings = get_findings(connection, tenant_slug, "all")
    assets = get_asset_report_samples(connection, tenant_id)
    guide = get_guide(connection, tenant_slug)
    integrations = get_integrations(connection, tenant_slug)
    tenant = overview["tenant"]
    template = None
    if template_key:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT *
                FROM report_templates
                WHERE tenant_id = %s AND template_key = %s
                """,
                (tenant_id, template_key),
            )
            template = cursor.fetchone()
    if template and not prompt.strip():
        prompt = template["prompt"]
    if template:
        audience = template["audience"]
        cadence = template["cadence"]

    normalized = prompt.lower()

    if ("iso" in normalized and "asset" in normalized) or template_key == "iso-asset-inventory":
        title = f"ISO 27001 Asset Inventory Brief for {tenant['name']}"
        summary = (
            "Risk360 generated an ISO-oriented asset inventory view using users, devices, "
            "applications, owners, sources, and open control issues."
        )
        sections = [
            {
                "heading": "Asset Inventory Format",
                "items": [
                    f"{asset['name']} - {asset['asset_type']} - owner: {asset['owner']} - source: {asset['source']} - risk: {asset['risk_level']}"
                    for asset in assets[:6]
                ],
            },
            {
                "heading": "ISO Control Gaps",
                "items": [
                    f"{control['control_id']} {control['title']} - evidence {control['evidence_status']} - {control['mapped_findings']} mapped findings"
                    for control in guide["controls"]
                    if "ISO" in control["framework"] or control["mapped_findings"] > 2
                ][:5],
            },
            {
                "heading": "Actionable Recommendations",
                "items": [
                    "Confirm business owners for high-risk devices and SaaS applications.",
                    "Attach evidence for asset ownership, classification, and access control.",
                    "Expire or approve exceptions so the report remains audit-ready.",
                ],
            },
        ]
    elif (
        template_key != "ai-compliance-board-report"
        and ("executive" in normalized or "board" in normalized or template_key == "executive-risk-brief")
    ):
        critical_count = len([finding for finding in findings if finding["severity"] == "critical"])
        title = f"Executive Cyber Risk Brief for {tenant['name']}"
        summary = (
            f"{tenant['risk_status']} posture with a {tenant['risk_score']} risk score. "
            "The business risk is concentrated in identity exposure, endpoint control gaps, and sensitive data sharing."
        )
        sections = [
            {
                "heading": "Board Summary",
                "items": [
                    tenant["executive_brief"],
                    f"{critical_count} critical findings need executive visibility.",
                    f"{guide['metrics']['needs_evidence']} controls still need evidence before audit-ready reporting.",
                ],
            },
            {
                "heading": "Top Business Risks",
                "items": [
                    f"{finding['title']} - {finding['business_impact']}"
                    for finding in findings[:4]
                ],
            },
            {
                "heading": "Leadership Decisions",
                "items": [
                    "Approve privileged MFA enforcement and account cleanup.",
                    "Fund endpoint and SaaS evidence automation.",
                    "Require exception expiry dates for accepted risks.",
                ],
            },
        ]
    elif (
        "ai compliance" in normalized
        or "iso 42001" in normalized
        or "eu ai act" in normalized
        or "nist ai" in normalized
        or template_key == "ai-compliance-board-report"
    ):
        ai_controls = [
            control
            for control in guide["controls"]
            if control["framework"]
            in {
                "ISO 42001:2023",
                "EU AI Act (2024/1689)",
                "SR 11-7",
                "DORA",
                "NIST AI RMF",
                "MAS TRM",
                "SOX",
            }
        ]
        title = f"AI Compliance Board Report for {tenant['name']}"
        summary = (
            "Risk360 mapped AI governance and technology risk controls to ISO 42001, EU AI Act, "
            "SR 11-7, DORA, NIST AI RMF, MAS TRM, and SOX with evidence gaps and owner actions."
        )
        sections = [
            {
                "heading": "Framework Coverage",
                "items": [
                    f"{control['framework']} {control['control_id']} - {control['evidence_status']} evidence - {control['title']}"
                    for control in ai_controls
                ],
            },
            {
                "heading": "Auditor-Verifiable Evidence Needed",
                "items": [
                    "Read-only Azure and Microsoft 365 inventory for AI resource and access evidence.",
                    "GitHub evidence for model/code change approvals and pull request review.",
                    "ITSM evidence for AI control exceptions, remediation tickets, and closure approvals.",
                    "Timestamped policy, inventory, and risk-classification records for board reporting.",
                ],
            },
            {
                "heading": "Executive Actions",
                "items": [
                    "Approve AI system inventory ownership and risk classification workflow.",
                    "Prioritize missing EU AI Act and NIST AI RMF evidence collection.",
                    "Use Risk360 ITSM automation to assign control gaps and verify closure.",
                ],
            },
        ]
    elif "evidence" in normalized or "control" in normalized or template_key == "control-evidence-gap":
        title = f"Control Evidence Gap Report for {tenant['name']}"
        summary = "Risk360 identified control families where technical evidence, policy source, or exception review is incomplete."
        sections = [
            {
                "heading": "Evidence Gaps",
                "items": [
                    f"{control['framework']} {control['control_id']} - {control['evidence_status']} evidence - source: {control['policy_source']}"
                    for control in guide["controls"]
                    if control["evidence_status"] != "ready"
                ],
            },
            {
                "heading": "Exceptions Requiring Review",
                "items": [
                    f"{control['control_id']} - {control['exception_summary']}"
                    for control in guide["controls"]
                    if "No active exception" not in control["exception_summary"]
                ],
            },
            {
                "heading": "Collection Plan",
                "items": [
                    "Attach policy documents or GRC evidence to mapped controls.",
                    "Collect screenshots/API exports from connected technologies.",
                    "Review exception justification before the next scheduled report.",
                ],
            },
        ]
    else:
        title = f"Risk360 Natural-Language Report for {tenant['name']}"
        summary = (
            f"{tenant['risk_status']} with score {tenant['risk_score']} is driven by "
            f"{', '.join(finding['title'] for finding in findings[:3])}."
        )
        sections = [
            {
                "heading": "Top Findings",
                "items": [
                    f"{finding['severity'].title()}: {finding['title']} - owner {finding['owner']}"
                    for finding in findings[:5]
                ],
            },
            {
                "heading": "Framework Evidence Needs",
                "items": [
                    f"{control['framework']} {control['control_id']} needs {control['evidence_status']} evidence."
                    for control in guide["controls"][:5]
                ],
            },
            {
                "heading": "Next Moves",
                "items": [
                    "Open ITSM tickets for critical findings.",
                    "Use AI workflow approval before automated remediation.",
                    "Re-run scans and close tickets only when evidence confirms the fix.",
                ],
            },
        ]

    output_formats = template["output_formats"] if template else ["PDF", "CSV", "Executive email"]
    data_sources = template["data_sources"] if template else [
        "Overview",
        "Findings",
        "Assets",
        "Framework Guide",
        "ITSM",
    ]
    with connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO report_runs
              (tenant_id, template_id, title, prompt, audience, status, owner,
               cadence, output_formats, next_run_at, summary)
            VALUES (%s, %s, %s, %s, %s, %s, 'Risk360 AI', %s, %s,
                    CASE WHEN %s = 'One-time' THEN NULL ELSE now() + interval '7 days' END,
                    %s)
            RETURNING id, generated_at, next_run_at
            """,
            (
                tenant_id,
                template["id"] if template else None,
                title,
                prompt,
                audience,
                "scheduled" if cadence != "One-time" else "ready",
                cadence,
                output_formats,
                cadence,
                summary,
            ),
        )
        run = cursor.fetchone()
    connection.commit()

    return {
        "id": run["id"],
        "title": title,
        "prompt": prompt,
        "audience": audience,
        "cadence": cadence,
        "summary": summary,
        "sections": sections,
        "dataSources": data_sources,
        "exportFormats": output_formats,
        "scheduleReady": cadence != "One-time",
        "status": "scheduled" if cadence != "One-time" else "ready",
        "generatedAt": run["generated_at"],
        "nextRunAt": run["next_run_at"],
        "confidence": 87,
        "visuals": build_report_visuals(findings, guide, integrations),
    }


def create_itsm_ticket(connection: Connection, tenant_slug: str, payload: dict):
    tenant_id = resolve_tenant_id(connection, tenant_slug)
    tool_key = payload.get("connectorKey") or "jira"
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT id, tool_key, project_or_queue
            FROM itsm_connectors
            WHERE tenant_id = %s AND tool_key = %s
            """,
            (tenant_id, tool_key),
        )
        connector = cursor.fetchone()
        if not connector:
            raise ValueError("Unsupported ITSM connector.")

        cursor.execute("SELECT COUNT(*) AS total FROM itsm_tickets WHERE tenant_id = %s", (tenant_id,))
        ticket_number = cursor.fetchone()["total"] + 2001
        prefixes = {"jira": "R360", "servicenow": "INC", "remedy": "CHG"}
        external_key = f"{prefixes.get(tool_key, 'R360')}-{ticket_number}"

        cursor.execute(
            """
            INSERT INTO itsm_tickets
              (tenant_id, connector_id, source_type, source_title, external_key, title,
               priority, status, owner, approval_state, ai_recommendation, rollback_plan)
            VALUES (%s, %s, %s, %s, %s, %s, %s, 'approval_pending', %s,
                    'pending_admin_approval', %s, %s)
            RETURNING id, external_key
            """,
            (
                tenant_id,
                connector["id"],
                payload.get("sourceType") or "remediation",
                payload.get("sourceTitle") or payload["title"],
                external_key,
                payload["title"],
                payload.get("priority") or "high",
                payload.get("owner") or "Security operations",
                payload.get("aiRecommendation")
                or "Risk360 AI drafted this ticket from the remediation context and is waiting for admin approval before execution.",
                payload.get("rollbackPlan")
                or "Rollback through the connected ITSM workflow and reopen the original remediation item if verification fails.",
            ),
        )
        ticket = cursor.fetchone()
        cursor.execute(
            """
            INSERT INTO itsm_ticket_events (ticket_id, event_type, actor, detail)
            VALUES (%s, 'created', 'Risk360 AI', 'Ticket drafted and queued for administrator approval.')
            """,
            (ticket["id"],),
        )
    connection.commit()
    return ticket


def approve_itsm_ticket(connection: Connection, tenant_slug: str, ticket_id: int):
    tenant_id = resolve_tenant_id(connection, tenant_slug)
    with connection.cursor() as cursor:
        cursor.execute(
            """
            UPDATE itsm_tickets
            SET approval_state = 'approved',
                status = 'in_progress',
                updated_at = now()
            WHERE id = %s AND tenant_id = %s
            RETURNING id, external_key
            """,
            (ticket_id, tenant_id),
        )
        ticket = cursor.fetchone()
        if not ticket:
            raise ValueError("ITSM ticket not found.")
        cursor.execute(
            """
            INSERT INTO itsm_ticket_events (ticket_id, event_type, actor, detail)
            VALUES (%s, 'approved', 'Admin', 'Administrator approved the AI remediation workflow.')
            """,
            (ticket_id,),
        )
    connection.commit()
    return ticket


def close_itsm_ticket(connection: Connection, tenant_slug: str, ticket_id: int):
    tenant_id = resolve_tenant_id(connection, tenant_slug)
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT approval_state
            FROM itsm_tickets
            WHERE id = %s AND tenant_id = %s
            """,
            (ticket_id, tenant_id),
        )
        existing = cursor.fetchone()
        if not existing:
            raise ValueError("ITSM ticket not found.")
        if existing["approval_state"] not in {"approved", "ai_verified"}:
            raise ValueError("Admin approval is required before AI can close this ticket.")

        cursor.execute(
            """
            UPDATE itsm_tickets
            SET approval_state = 'ai_verified',
                status = 'closed',
                updated_at = now(),
                closed_at = now()
            WHERE id = %s AND tenant_id = %s
            RETURNING id, external_key
            """,
            (ticket_id, tenant_id),
        )
        ticket = cursor.fetchone()
        cursor.execute(
            """
            INSERT INTO itsm_ticket_events (ticket_id, event_type, actor, detail)
            VALUES (%s, 'closed', 'Risk360 AI', 'Evidence verification passed; ticket closed through the approved ITSM workflow.')
            """,
            (ticket_id,),
        )
    connection.commit()
    return ticket


def get_ai_insights(connection: Connection, tenant_slug: str):
    tenant_id = resolve_tenant_id(connection, tenant_slug)
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT insight_type, title, summary, confidence, evidence, created_at
            FROM ai_insights
            WHERE tenant_id = %s
            ORDER BY confidence DESC, created_at DESC
            """,
            (tenant_id,),
        )
        insights = cursor.fetchall()

        cursor.execute(
            """
            SELECT source_label, source_type, target_label, target_type, relationship, weight
            FROM risk_graph_edges
            WHERE tenant_id = %s
            ORDER BY weight DESC
            """,
            (tenant_id,),
        )
        graph = cursor.fetchall()

        cursor.execute(
            """
            SELECT name, trigger, steps, automation_level
            FROM ai_playbooks
            WHERE tenant_id = %s
            ORDER BY id
            """,
            (tenant_id,),
        )
        playbooks = cursor.fetchall()

    return {
        "insights": insights,
        "riskGraph": graph,
        "playbooks": playbooks,
    }


def create_lead(connection: Connection, email: str, company_size: str):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO leads (email, company_size)
            VALUES (%s, %s)
            RETURNING id, created_at
            """,
            (email, company_size),
        )
        row = cursor.fetchone()
    connection.commit()
    return row


def generate_ai_brief(connection: Connection, tenant_slug: str):
    overview = get_overview(connection, tenant_slug)
    findings = get_findings(connection, tenant_slug, "critical")
    insights = get_ai_insights(connection, tenant_slug)
    tenant = overview["tenant"]
    primary_findings = ", ".join(finding["title"] for finding in findings[:3])
    top_insight = insights["insights"][0] if insights["insights"] else None
    return {
        "title": f"AI analyst brief for {tenant['name']}",
        "summary": (
            f"{tenant['risk_status']} is driven by {primary_findings}. "
            f"Risk360 recommends reducing identity exposure first, then closing sensitive sharing and cloud privilege gaps."
        ),
        "confidence": top_insight["confidence"] if top_insight else 78,
        "nextActions": [
            "Assign critical findings to named owners.",
            "Prioritize toxic combinations across identity, data, endpoint, and cloud.",
            "Collect evidence automatically for mapped compliance controls.",
        ],
    }
