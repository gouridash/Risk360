# Risk360 by ProDash

Risk360 is a demo-ready MVP for a ProDash cybersecurity SaaS product at
`risk360.prodashin.com`.

The current build is a lightweight database-backed MVP. It uses PostgreSQL for
demo tenants, assets, findings, compliance controls, framework guide mappings,
natural-language reports, integrations, remediation tasks, ITSM ticket
operations, AI analyst context, and demo lead capture. It is intended for early
sales conversations, product validation, partner
presentations, and stakeholder review before production integrations are added.

## What is included

- Risk360 product landing page
- ProDash-aligned product branding
- Page-like app shell with dedicated dashboard, findings, assets, compliance,
  guide, AI analyst, remediation, ITSM, reports, and integrations routes
- Industry switching for healthcare, financial services, and manufacturing
- Risk score, critical findings, asset inventory, and coverage metrics
- Prioritized findings table with severity filters
- Compliance posture mapped to NIST, HIPAA, SOC 2, PCI DSS, ISO 27001, CIS,
  ISO 42001:2023, EU AI Act, SR 11-7, DORA, NIST AI RMF, MAS TRM, and SOX
- Framework guide showing control coverage, mapped technologies, evidence
  status, policy sources, and exceptions
- Report center with templates, saved report runs, recurring cadence metadata,
  graphical report visuals, copy/download actions, and natural-language
  generation for ISO-style asset inventory, executive risk, remediation owner,
  AI compliance, and control evidence reports
- Initial integration center for M365, Entra ID, AWS, Google Workspace, GitHub,
  and CSV imports, including MVP read-only setup workflows and checks
- ITSM orchestration demo for Jira Service Management, ServiceNow ITSM, and BMC
  Remedy-style change queues
- Approval-gated AI ticket workflow for creating, approving, verifying, and
  closing remediation tickets
- PostgreSQL database with seeded tenant, risk, asset, and finding data
- Local API server for overview, findings, assets, compliance, integrations,
  remediation, framework guide, reports, ITSM operations, AI insights, health
  checks, and lead capture
- 2-3 day launch plan section
- Demo request form that writes to the local database

## Tech stack

- Frontend: plain HTML, CSS, and vanilla JavaScript modules
- Backend/API: FastAPI on Python 3
- App server: Uvicorn
- Database: PostgreSQL 17 for local development and production-shaped data
- Verification: Playwright smoke test through `scripts/verify.cjs`
- No WordPress, React, or Node server is required for the current Risk360 app

## Source layout

```text
risk360_app/
  main.py              FastAPI application setup and static web serving
  config.py            Runtime settings and database URL handling
  database.py          PostgreSQL connection helpers
  routers/api.py       API endpoints for dashboard, reports, ITSM, AI, and leads
  services/exposure.py Risk scoring and exposure logic
  db/
    schema.sql         Application database schema
    seed.py            Demo tenant, framework, report, and integration data
web/
  index.html           Landing page and app shell
  assets/
    css/styles.css     Shared UI styling
    js/app.js          Frontend page rendering and workflows
    js/config.js       UI labels and integration playbooks
    js/utils.js        Shared DOM, API, formatting, and chart helpers
scripts/
  init_postgres.py     Local PostgreSQL reset and seed script
  verify.cjs           Playwright smoke test
```

## Local PostgreSQL

PostgreSQL was installed with Homebrew as `postgresql@17`.

Useful commands:

```bash
brew services start postgresql@17
brew services stop postgresql@17
/opt/homebrew/opt/postgresql@17/bin/pg_isready -h 127.0.0.1 -p 5432
```

Local development database:

```text
Database: risk360_dev
User: risk360_app
Host: 127.0.0.1
Port: 5432
```

Use `.env.example` as the reference for the PostgreSQL connection string.

## Local preview

Seed or refresh the database:

```bash
.venv/bin/python scripts/init_postgres.py
```

Start the FastAPI app server:

```bash
.venv/bin/uvicorn risk360_app.main:app --host 127.0.0.1 --port 4173
```

Then visit:

```text
http://localhost:4173
```

Direct app pages use hash routes such as:

```text
http://localhost:4173/#/app/reports
http://localhost:4173/#/app/integrations
```

The app uses PostgreSQL through the `DATABASE_URL` value shown in
`.env.example`.

## Verification

The MVP includes an optional Playwright smoke test at `scripts/verify.cjs`. It
checks that the dashboard loads, findings filters work, industry switching
updates the risk score, framework guide and report generation render, ITSM
ticket operations render, and desktop/mobile screenshots can be captured.

```bash
node scripts/verify.cjs
```

This assumes Playwright is available in the local environment. The app itself
does not require Node.js or Playwright to run.

## API routes

- `GET /api/health`
- `GET /api/overview?tenant=healthcare`
- `GET /api/findings?tenant=healthcare&severity=critical`
- `GET /api/assets?tenant=healthcare`
- `GET /api/compliance?tenant=healthcare`
- `GET /api/guide?tenant=healthcare`
- `GET /api/integrations?tenant=healthcare`
- `GET /api/remediation?tenant=healthcare`
- `GET /api/reports?tenant=healthcare`
- `POST /api/reports/generate?tenant=healthcare`
- `GET /api/itsm?tenant=healthcare`
- `POST /api/itsm/tickets?tenant=healthcare`
- `POST /api/itsm/tickets/{ticket_id}/approve?tenant=healthcare`
- `POST /api/itsm/tickets/{ticket_id}/close?tenant=healthcare`
- `GET /api/ai/insights?tenant=healthcare`
- `POST /api/ai/brief?tenant=healthcare`
- `POST /api/leads`

## Recommended MVP roadmap

Phase 1 keeps the product demo-ready and fast to launch.

- Add ProDash logo assets and final Risk360 brand marks
- Add demo script and customer-ready screenshots
- Add pricing or "request quote" flow
- Add lead capture destination

Phase 2 turns the demo into a real SaaS MVP.

- Authentication and organization accounts
- Production database-backed tenants, users, assets, and findings
- Admin roles and audit logs
- PDF report export
- Microsoft 365 / Entra ID connector
- CSV security assessment imports
- Jira, ServiceNow, and Remedy connector credential setup
- Approval workflow for AI-assisted remediation changes
- AI remediation generation using approved model/provider

Phase 3 moves toward production security.

- Secure multi-tenant backend
- Background scan jobs
- Cloud connectors for AWS and Google Workspace
- Evidence collection for compliance
- Alerting, notifications, ticket creation, and verified ticket closure
- Security review, logging, backup, and deployment hardening
