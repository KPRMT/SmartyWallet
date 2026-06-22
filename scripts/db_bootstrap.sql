-- Run as the postgres superuser. Idempotent.
-- Creates a dedicated, least-privilege app role and the app + test databases.
-- pgcrypto and citext are "trusted" extensions in PG13+, so the db-owner role
-- can install them itself when db/init.sql runs — no superuser needed afterward.

SELECT 'CREATE ROLE smarty LOGIN PASSWORD ''smarty'' CREATEDB'
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'smarty')\gexec

SELECT 'CREATE DATABASE smartywallet OWNER smarty'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'smartywallet')\gexec

SELECT 'CREATE DATABASE smartywallet_test OWNER smarty'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'smartywallet_test')\gexec
