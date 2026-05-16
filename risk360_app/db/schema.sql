DROP TABLE IF EXISTS leads CASCADE;
DROP TABLE IF EXISTS itsm_ticket_events CASCADE;
DROP TABLE IF EXISTS itsm_tickets CASCADE;
DROP TABLE IF EXISTS itsm_connectors CASCADE;
DROP TABLE IF EXISTS report_runs CASCADE;
DROP TABLE IF EXISTS report_templates CASCADE;
DROP TABLE IF EXISTS guide_controls CASCADE;
DROP TABLE IF EXISTS ai_playbooks CASCADE;
DROP TABLE IF EXISTS ai_insights CASCADE;
DROP TABLE IF EXISTS risk_graph_edges CASCADE;
DROP TABLE IF EXISTS timeline_points CASCADE;
DROP TABLE IF EXISTS remediation_tasks CASCADE;
DROP TABLE IF EXISTS integrations CASCADE;
DROP TABLE IF EXISTS compliance_controls CASCADE;
DROP TABLE IF EXISTS findings CASCADE;
DROP TABLE IF EXISTS assets CASCADE;
DROP TABLE IF EXISTS risk_drivers CASCADE;
DROP TABLE IF EXISTS tenants CASCADE;

CREATE TABLE tenants (
  id BIGSERIAL PRIMARY KEY,
  slug TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  industry TEXT NOT NULL,
  risk_score INTEGER NOT NULL CHECK (risk_score BETWEEN 0 AND 100),
  risk_status TEXT NOT NULL,
  risk_summary TEXT NOT NULL,
  coverage_score INTEGER NOT NULL CHECK (coverage_score BETWEEN 0 AND 100),
  executive_brief TEXT NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE risk_drivers (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  label TEXT NOT NULL,
  value INTEGER NOT NULL CHECK (value BETWEEN 0 AND 100),
  category TEXT NOT NULL
);

CREATE TABLE assets (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  asset_type TEXT NOT NULL,
  name TEXT NOT NULL,
  owner TEXT NOT NULL,
  source TEXT NOT NULL,
  risk_level TEXT NOT NULL,
  status TEXT NOT NULL,
  last_seen DATE NOT NULL,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX assets_tenant_type_idx ON assets (tenant_id, asset_type);
CREATE INDEX assets_tenant_risk_idx ON assets (tenant_id, risk_level);
CREATE INDEX assets_metadata_gin_idx ON assets USING GIN (metadata);

CREATE TABLE findings (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  title TEXT NOT NULL,
  severity TEXT NOT NULL CHECK (severity IN ('critical', 'high', 'medium', 'low')),
  owner TEXT NOT NULL,
  frameworks TEXT[] NOT NULL DEFAULT '{}',
  status TEXT NOT NULL,
  description TEXT NOT NULL,
  remediation TEXT NOT NULL,
  business_impact TEXT NOT NULL,
  likelihood INTEGER NOT NULL CHECK (likelihood BETWEEN 0 AND 100),
  affected_assets INTEGER NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX findings_tenant_severity_idx ON findings (tenant_id, severity);
CREATE INDEX findings_frameworks_gin_idx ON findings USING GIN (frameworks);

CREATE TABLE compliance_controls (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  framework TEXT NOT NULL,
  score INTEGER NOT NULL CHECK (score BETWEEN 0 AND 100),
  detail TEXT NOT NULL,
  open_findings INTEGER NOT NULL
);

CREATE TABLE integrations (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  code TEXT NOT NULL,
  name TEXT NOT NULL,
  category TEXT NOT NULL,
  status TEXT NOT NULL,
  coverage INTEGER NOT NULL CHECK (coverage BETWEEN 0 AND 100),
  last_sync TEXT NOT NULL
);

CREATE TABLE remediation_tasks (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  title TEXT NOT NULL,
  priority TEXT NOT NULL,
  owner TEXT NOT NULL,
  due_days INTEGER NOT NULL,
  status TEXT NOT NULL,
  impact TEXT NOT NULL
);

CREATE TABLE timeline_points (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  day_index INTEGER NOT NULL,
  exposure_count INTEGER NOT NULL
);

CREATE TABLE risk_graph_edges (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  source_label TEXT NOT NULL,
  source_type TEXT NOT NULL,
  target_label TEXT NOT NULL,
  target_type TEXT NOT NULL,
  relationship TEXT NOT NULL,
  weight INTEGER NOT NULL CHECK (weight BETWEEN 0 AND 100)
);

CREATE TABLE ai_insights (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  insight_type TEXT NOT NULL,
  title TEXT NOT NULL,
  summary TEXT NOT NULL,
  confidence INTEGER NOT NULL CHECK (confidence BETWEEN 0 AND 100),
  evidence JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX ai_insights_evidence_gin_idx ON ai_insights USING GIN (evidence);

CREATE TABLE ai_playbooks (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  trigger TEXT NOT NULL,
  steps JSONB NOT NULL,
  automation_level TEXT NOT NULL
);

CREATE TABLE guide_controls (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  framework TEXT NOT NULL,
  control_id TEXT NOT NULL,
  family TEXT NOT NULL,
  title TEXT NOT NULL,
  status TEXT NOT NULL,
  mapped_technologies TEXT[] NOT NULL DEFAULT '{}',
  mapped_findings INTEGER NOT NULL DEFAULT 0,
  evidence_status TEXT NOT NULL,
  policy_source TEXT NOT NULL,
  exception_summary TEXT NOT NULL,
  ai_guidance TEXT NOT NULL
);

CREATE INDEX guide_controls_tenant_framework_idx ON guide_controls (tenant_id, framework);

CREATE TABLE report_templates (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  template_key TEXT NOT NULL,
  title TEXT NOT NULL,
  audience TEXT NOT NULL,
  cadence TEXT NOT NULL,
  prompt TEXT NOT NULL,
  description TEXT NOT NULL,
  output_formats TEXT[] NOT NULL DEFAULT '{}',
  data_sources TEXT[] NOT NULL DEFAULT '{}',
  UNIQUE (tenant_id, template_key)
);

CREATE TABLE report_runs (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  template_id BIGINT REFERENCES report_templates(id) ON DELETE SET NULL,
  title TEXT NOT NULL,
  prompt TEXT NOT NULL,
  audience TEXT NOT NULL,
  status TEXT NOT NULL,
  owner TEXT NOT NULL,
  cadence TEXT NOT NULL,
  output_formats TEXT[] NOT NULL DEFAULT '{}',
  generated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  next_run_at TIMESTAMPTZ,
  summary TEXT NOT NULL
);

CREATE INDEX report_runs_tenant_generated_idx ON report_runs (tenant_id, generated_at DESC);

CREATE TABLE itsm_connectors (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  tool_key TEXT NOT NULL CHECK (tool_key IN ('jira', 'servicenow', 'remedy')),
  name TEXT NOT NULL,
  status TEXT NOT NULL,
  auth_mode TEXT NOT NULL,
  project_or_queue TEXT NOT NULL,
  auto_create_enabled BOOLEAN NOT NULL DEFAULT false,
  auto_close_enabled BOOLEAN NOT NULL DEFAULT false,
  approval_required BOOLEAN NOT NULL DEFAULT true,
  last_sync TEXT NOT NULL,
  UNIQUE (tenant_id, tool_key)
);

CREATE TABLE itsm_tickets (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  connector_id BIGINT NOT NULL REFERENCES itsm_connectors(id) ON DELETE CASCADE,
  source_type TEXT NOT NULL,
  source_title TEXT NOT NULL,
  external_key TEXT NOT NULL,
  title TEXT NOT NULL,
  priority TEXT NOT NULL,
  status TEXT NOT NULL,
  owner TEXT NOT NULL,
  approval_state TEXT NOT NULL,
  ai_recommendation TEXT NOT NULL,
  rollback_plan TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  closed_at TIMESTAMPTZ
);

CREATE INDEX itsm_tickets_tenant_status_idx ON itsm_tickets (tenant_id, status);
CREATE INDEX itsm_tickets_external_key_idx ON itsm_tickets (external_key);

CREATE TABLE itsm_ticket_events (
  id BIGSERIAL PRIMARY KEY,
  ticket_id BIGINT NOT NULL REFERENCES itsm_tickets(id) ON DELETE CASCADE,
  event_type TEXT NOT NULL,
  actor TEXT NOT NULL,
  detail TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE leads (
  id BIGSERIAL PRIMARY KEY,
  email TEXT NOT NULL,
  company_size TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
