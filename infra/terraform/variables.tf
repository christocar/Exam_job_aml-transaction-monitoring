# variables.tf
# Project-specific values have no default, so plan STOPS if one is missing.
# Everything else has a default that matches the platform.

# ===== PROJECT-SPECIFIC - set in terraform.tfvars =====

variable "project_id" {
  description = "The GCP project: gcloud config get-value project"
  type        = string

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{4,28}[a-z0-9]$", var.project_id))
    error_message = "project_id must be a GCP project id, for example \"aml-monitoring-christocar\"."
  }
}

variable "github_repository" {
  description = "owner/repo of the GitHub repository that may run dbt in BigQuery."
  type        = string

  validation {
    condition     = can(regex("^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$", var.github_repository))
    error_message = "github_repository must be owner/repo, for example \"christocar/Exam_job_aml-transaction-monitoring\"."
  }
}

# ===== SHARED - the defaults match the platform =====

variable "location" {
  description = "BigQuery location for all datasets. EU keeps the data in the EU (decision 002)."
  type        = string
  default     = "EU"
}
