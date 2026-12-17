# providers.tf
# Pins Terraform and the Google provider, so every run uses the same versions.
# .terraform.lock.hcl records the exact provider build and is committed.

terraform {
  required_version = ">= 1.9"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 8.0"
    }
  }
}

provider "google" {
  project = var.project_id

  # Charge API quota to this project, not to whatever project the local
  # gcloud login defaults to. Needed for IAM calls with user credentials.
  user_project_override = true
  billing_project       = var.project_id
}
