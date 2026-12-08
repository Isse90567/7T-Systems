\set ON_ERROR_STOP on

DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'spot_automation_monitor') THEN
    CREATE ROLE spot_automation_monitor NOLOGIN;
  END IF;
END
$$;

GRANT pg_monitor TO spot_automation_monitor;
GRANT CONNECT ON DATABASE "Spot_Automation" TO spot_automation_monitor;
GRANT USAGE ON SCHEMA public TO spot_automation_monitor;
ALTER ROLE spot_automation_monitor WITH LOGIN PASSWORD :'monitor_password';
