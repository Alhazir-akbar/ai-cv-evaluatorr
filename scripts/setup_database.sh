#!/bin/bash

# Database Setup Script for CV Screening System
# This script creates the PostgreSQL database and user

echo "================================================"
echo "CV Screening System - Database Setup"
echo "================================================"

# Get password from .env file
DB_PASSWORD=$(grep "DATABASE_URL" .env | grep -o "cv_screening_password" || echo "cv_screening_password")

echo ""
echo "Step 1: Creating PostgreSQL user and database..."
echo ""

# Create user and database as postgres superuser
sudo -u postgres psql <<EOF
-- Create user if not exists
DO \$\$
BEGIN
   IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'cv_screening_user') THEN
      CREATE USER cv_screening_user WITH PASSWORD '${DB_PASSWORD}';
      RAISE NOTICE 'User cv_screening_user created';
   ELSE
      RAISE NOTICE 'User cv_screening_user already exists';
   END IF;
END
\$\$;

-- Create database if not exists
SELECT 'CREATE DATABASE cv_screening OWNER cv_screening_user'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'cv_screening')\gexec

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE cv_screening TO cv_screening_user;

-- Connect to database and grant schema privileges
\c cv_screening
GRANT ALL ON SCHEMA public TO cv_screening_user;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO cv_screening_user;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO cv_screening_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO cv_screening_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO cv_screening_user;

-- Show result
\l cv_screening
EOF

echo ""
echo " Database setup complete!"
echo ""
echo "Database: cv_screening"
echo "User: cv_screening_user"
echo "Password: ${DB_PASSWORD}"
echo ""
