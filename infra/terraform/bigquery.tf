# bigquery.tf
# The four BigQuery datasets, one per layer. dbt creates the tables inside
# them and ingestion/load_raw.py loads the raw tables.

locals {
  datasets = {
    raw       = "Raw IBM AML files loaded as STRING columns (decision 005)."
    staging   = "dbt staging views: typed and cleaned raw data."
    warehouse = "dbt star schema: the transaction fact table and its dimensions."
    marts     = "dbt marts: detection rules, evaluation and the dashboard's risk view."
  }
}

resource "google_bigquery_dataset" "layer" {
  for_each = local.datasets

  dataset_id  = "aml_${each.key}"
  location    = var.location
  description = each.value

  # Seven days of time travel, the BigQuery default
  max_time_travel_hours = "168"

  labels = {
    project = "aml-transaction-monitoring"
    layer   = each.key
  }

  # Never delete the tables together with a dataset
  delete_contents_on_destroy = false

  lifecycle {
    # The datasets hold the platform's data: terraform must never delete them.
    prevent_destroy = true

    # The BigQuery sandbox sets a 60-day expiry on every dataset and table.
    # It is not ours to change, so plan should not try.
    ignore_changes = [
      default_table_expiration_ms,
      default_partition_expiration_ms,
    ]
  }
}
