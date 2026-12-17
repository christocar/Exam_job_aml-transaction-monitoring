# outputs.tf
# Shown at the end of apply, or again with: terraform output

# ===== For GitHub Actions: copy these into the repo's Actions variables =====

output "workload_identity_provider" {
  description = "GCP_WORKLOAD_IDENTITY_PROVIDER: the provider that accepts GitHub's tokens."
  value       = google_iam_workload_identity_pool_provider.github.name
}

output "service_account" {
  description = "GCP_SERVICE_ACCOUNT: the account GitHub Actions acts as when it runs dbt."
  value       = google_service_account.dbt_ci.email
}

# ===== For reference =====

output "datasets" {
  description = "The BigQuery datasets that terraform manages."
  value       = [for ds in google_bigquery_dataset.layer : ds.dataset_id]
}
