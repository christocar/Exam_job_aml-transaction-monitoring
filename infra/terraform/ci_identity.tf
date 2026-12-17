# ci_identity.tf
# Lets GitHub Actions run dbt in BigQuery without a key file.
# GitHub gives each run a short-lived OIDC token. Workload Identity Federation
# accepts only tokens from this repository's main branch and lets the run act
# as the dbt-ci service account, which has only the access dbt needs.

# ===== APIS =====
# Enabling an API that is already on is a no-op. They stay on after destroy,
# since other tools in the project may use them.

locals {
  required_apis = [
    "bigquery.googleapis.com",
    "cloudresourcemanager.googleapis.com",
    "iam.googleapis.com",
    "iamcredentials.googleapis.com",
    "sts.googleapis.com",
  ]
}

resource "google_project_service" "api" {
  for_each = toset(local.required_apis)

  service            = each.value
  disable_on_destroy = false
}

# ===== SERVICE ACCOUNT =====

resource "google_service_account" "dbt_ci" {
  account_id   = "dbt-ci"
  display_name = "dbt in GitHub Actions"
  description  = "Runs dbt build from GitHub Actions on main. Logs in through Workload Identity Federation, so it has no keys."

  depends_on = [google_project_service.api]
}

# Run query jobs in the project
resource "google_project_iam_member" "dbt_ci_job_user" {
  project = var.project_id
  role    = "roles/bigquery.jobUser"
  member  = google_service_account.dbt_ci.member
}

# Least privilege per dataset: dbt only reads the raw layer and writes the rest
locals {
  dbt_ci_dataset_roles = {
    raw       = "roles/bigquery.dataViewer"
    staging   = "roles/bigquery.dataEditor"
    warehouse = "roles/bigquery.dataEditor"
    marts     = "roles/bigquery.dataEditor"
  }
}

resource "google_bigquery_dataset_iam_member" "dbt_ci" {
  for_each = local.dbt_ci_dataset_roles

  dataset_id = google_bigquery_dataset.layer[each.key].dataset_id
  role       = each.value
  member     = google_service_account.dbt_ci.member
}

# ===== WORKLOAD IDENTITY FEDERATION =====
# A deleted pool keeps its id for 30 days, so a destroy followed by a new
# apply within that time needs a new pool id.

resource "google_iam_workload_identity_pool" "github" {
  workload_identity_pool_id = "github"
  display_name              = "GitHub Actions"
  description               = "OIDC tokens from GitHub Actions"

  depends_on = [google_project_service.api]
}

resource "google_iam_workload_identity_pool_provider" "github" {
  workload_identity_pool_id          = google_iam_workload_identity_pool.github.workload_identity_pool_id
  workload_identity_pool_provider_id = "github-oidc"
  display_name                       = "GitHub OIDC"

  attribute_mapping = {
    "google.subject"       = "assertion.sub"
    "attribute.repository" = "assertion.repository"
    "attribute.ref"        = "assertion.ref"
  }

  # Only this repository's main branch gets in. Pull requests cannot use it.
  attribute_condition = "assertion.repository == '${var.github_repository}' && assertion.ref == 'refs/heads/main'"

  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }
}

# Runs from the repository may act as the service account
resource "google_service_account_iam_member" "dbt_ci_workload_identity" {
  service_account_id = google_service_account.dbt_ci.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.github.name}/attribute.repository/${var.github_repository}"
}
