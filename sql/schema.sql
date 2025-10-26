-- Minimal example schema for BigQuery
-- Adjust dataset name at runtime or use templating in your loader.

-- Companies
CREATE TABLE IF NOT EXISTS `{{PROJECT}}.{{DATASET}}.companies` (
  company_id STRING,
  company_name STRING,
  industry STRING,
  company_size STRING,
  country STRING,
  state STRING,
  domain STRING,
  created_at TIMESTAMP
);

-- Contacts
CREATE TABLE IF NOT EXISTS `{{PROJECT}}.{{DATASET}}.contacts` (
  contact_id STRING,
  first_name STRING,
  last_name STRING,
  email STRING,
  title STRING,
  lifecycle_stage STRING,
  company_id STRING,
  source STRING,
  created_at TIMESTAMP
);

-- Deals
CREATE TABLE IF NOT EXISTS `{{PROJECT}}.{{DATASET}}.deals` (
  deal_id STRING,
  deal_name STRING,
  company_id STRING,
  primary_contact_id STRING,
  stage STRING,
  amount NUMERIC,
  probability FLOAT64,
  weighted_amount NUMERIC,
  product STRING,
  source STRING,
  created_at TIMESTAMP,
  expected_close_date TIMESTAMP
);
