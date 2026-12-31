BEGIN;
CREATE TABLE IF NOT EXISTS educational_units (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, organization_id BIGINT NOT NULL REFERENCES organizations(id),
 campus_id BIGINT REFERENCES campuses(id), parent_id BIGINT REFERENCES educational_units(id),
 unit_type VARCHAR(40) NOT NULL, code VARCHAR(80), name VARCHAR(240) NOT NULL, academic_year VARCHAR(30), notes TEXT,
 UNIQUE(organization_id,parent_id,unit_type,name)
);
CREATE TABLE IF NOT EXISTS asset_unit_links (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, asset_id BIGINT NOT NULL REFERENCES assets(id) ON DELETE CASCADE,
 unit_id BIGINT NOT NULL REFERENCES educational_units(id) ON DELETE CASCADE, relationship VARCHAR(40) NOT NULL DEFAULT 'assigned',
 quantity INTEGER NOT NULL DEFAULT 1 CHECK(quantity>0), assigned_at TIMESTAMPTZ NOT NULL DEFAULT now(), UNIQUE(asset_id,unit_id)
);
CREATE TABLE IF NOT EXISTS unit_asset_requirements (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, unit_id BIGINT NOT NULL REFERENCES educational_units(id) ON DELETE CASCADE,
 category_id BIGINT REFERENCES categories(id), asset_name VARCHAR(240) NOT NULL, required_quantity INTEGER NOT NULL CHECK(required_quantity>=0),
 priority VARCHAR(30) NOT NULL DEFAULT 'normal', notes TEXT, UNIQUE(unit_id,asset_name)
);
CREATE TABLE IF NOT EXISTS approval_policies (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, organization_id BIGINT NOT NULL REFERENCES organizations(id),
 name VARCHAR(200) NOT NULL, entity_type VARCHAR(80) NOT NULL, active BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE TABLE IF NOT EXISTS approval_steps (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, policy_id BIGINT NOT NULL REFERENCES approval_policies(id) ON DELETE CASCADE,
 step_order INTEGER NOT NULL CHECK(step_order>0), role_name VARCHAR(120) NOT NULL, approver_name VARCHAR(180), required BOOLEAN NOT NULL DEFAULT TRUE,
 UNIQUE(policy_id,step_order)
);
CREATE TABLE IF NOT EXISTS approval_instances (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, policy_id BIGINT NOT NULL REFERENCES approval_policies(id),
 entity_type VARCHAR(80) NOT NULL, entity_id BIGINT NOT NULL, status VARCHAR(40) NOT NULL DEFAULT 'pending',
 current_step INTEGER NOT NULL DEFAULT 1, created_by VARCHAR(180), created_at TIMESTAMPTZ NOT NULL DEFAULT now(), completed_at TIMESTAMPTZ
);
CREATE TABLE IF NOT EXISTS approval_decisions (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, instance_id BIGINT NOT NULL REFERENCES approval_instances(id) ON DELETE CASCADE,
 step_order INTEGER NOT NULL, approver VARCHAR(180) NOT NULL, decision VARCHAR(30) NOT NULL, note TEXT,
 decided_at TIMESTAMPTZ NOT NULL DEFAULT now(), UNIQUE(instance_id,step_order)
);
CREATE TABLE IF NOT EXISTS vendor_evaluations (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, vendor_id BIGINT NOT NULL REFERENCES vendors(id),
 work_order_id BIGINT REFERENCES maintenance_work_orders(id), quality_score SMALLINT NOT NULL CHECK(quality_score BETWEEN 1 AND 5),
 delivery_score SMALLINT NOT NULL CHECK(delivery_score BETWEEN 1 AND 5), communication_score SMALLINT NOT NULL CHECK(communication_score BETWEEN 1 AND 5),
 cost_score SMALLINT NOT NULL CHECK(cost_score BETWEEN 1 AND 5), notes TEXT, evaluated_by VARCHAR(180), evaluated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS asset_failure_signals (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, asset_id BIGINT NOT NULL REFERENCES assets(id),
 signal_type VARCHAR(100) NOT NULL, severity SMALLINT NOT NULL CHECK(severity BETWEEN 1 AND 5),
 observed_at TIMESTAMPTZ NOT NULL DEFAULT now(), source VARCHAR(60), details TEXT
);
CREATE TABLE IF NOT EXISTS predictive_alerts (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, asset_id BIGINT NOT NULL REFERENCES assets(id),
 risk_score NUMERIC(5,2) NOT NULL CHECK(risk_score BETWEEN 0 AND 100), risk_level VARCHAR(30) NOT NULL,
 reason TEXT NOT NULL, recommended_action TEXT, generated_at TIMESTAMPTZ NOT NULL DEFAULT now(), acknowledged BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE INDEX IF NOT EXISTS idx_unit_links_unit ON asset_unit_links(unit_id);
CREATE INDEX IF NOT EXISTS idx_approval_pending ON approval_instances(status,current_step);
CREATE INDEX IF NOT EXISTS idx_failure_asset_date ON asset_failure_signals(asset_id,observed_at DESC);
COMMIT;
