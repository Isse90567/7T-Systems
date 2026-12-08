-- 7T Shared Postgres init
-- Runs only on first initialization of an empty volume.
-- Real project credentials belong in project env files or provisioning scripts.

-- Keep the registry database private by default.
REVOKE ALL ON DATABASE shared_registry FROM PUBLIC;

-- Example (run via scripts/provision-project.sh, not committed with secrets):
-- CREATE ROLE spot_automation LOGIN PASSWORD '<secret>';
-- CREATE DATABASE spot_automation OWNER spot_automation;
-- REVOKE ALL ON DATABASE spot_automation FROM PUBLIC;
-- GRANT CONNECT, TEMP ON DATABASE spot_automation TO spot_automation;
