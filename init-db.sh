#!/bin/bash
set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" <<-EOSQL
DO
$$
BEGIN
    IF NOT EXISTS (
        SELECT FROM pg_database WHERE datname = '$POSTGRES_NAME'
    ) THEN
        CREATE DATABASE "$POSTGRES_NAME";
    END IF;
END
$$;
EOSQL
