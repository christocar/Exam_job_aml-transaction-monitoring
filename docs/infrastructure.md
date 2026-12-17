# Infrastructure

The GCP infrastructure is described as code with Terraform in `infra/terraform/`. Decision 018 in `decisions.md` explains why.

## What Terraform manages

| File | Resources |
|---|---|
| `bigquery.tf` | The datasets `aml_raw`, `aml_staging`, `aml_warehouse` and `aml_marts` (EU) |
| `ci_identity.tf` | Required APIs, the `dbt-ci` service account and its access, Workload Identity Federation for GitHub Actions |
| `outputs.tf` | Values that GitHub Actions needs |

Terraform does not manage tables. dbt builds them, and `ingestion/load_raw.py` loads the raw tables.

The datasets are protected: `prevent_destroy` stops Terraform from deleting them, and `delete_contents_on_destroy = false` keeps the tables if a dataset is ever removed by hand.

## Prerequisites

- **Terraform 1.9 or later, 64-bit.** Check with `terraform -version`: it must say `windows_amd64` (or `linux_amd64`, `darwin_arm64`). A 32-bit build (`windows_386`) wraps large numbers such as the 60-day table expiry and must not be used.
- **gcloud** logged in with Application Default Credentials: `gcloud auth application-default login`.
- Owner access to the GCP project.

## First-time setup

Run from the repository root:

```bash
cp infra/terraform/terraform.tfvars.example infra/terraform/terraform.tfvars
# fill in project_id and github_repository, never commit the file
cd infra/terraform
terraform init
terraform plan
```

## Changing the infrastructure

Always apply a saved plan, so exactly what was reviewed is what runs:

```bash
cd infra/terraform
terraform plan -out=tfplan
# read the plan: the last line must say "0 to destroy"
terraform apply tfplan
rm tfplan
terraform plan   # must say "No changes"
```

**Stop rule:** if a plan shows anything to destroy, or the words `must be replaced`, do not apply. Find out why first.

## State

`terraform.tfstate` is kept locally and is gitignored, since it can hold sensitive values. It is the only record of what Terraform manages, so back it up after each apply, for example in a password manager or an encrypted folder. If it is lost, the resources must be imported again with `import` blocks.

A production setup would keep state in a versioned Cloud Storage bucket with locking. The BigQuery sandbox does not offer Cloud Storage.

## GitHub Actions

GitHub Actions logs in to GCP without a key file. Workload Identity Federation accepts only tokens from this repository's `main` branch and lets the run act as `dbt-ci`. Pull requests cannot use it.

The values for the repository's Actions variables come from:

```bash
cd infra/terraform
terraform output
```

| Actions variable | Terraform output |
|---|---|
| `GCP_WORKLOAD_IDENTITY_PROVIDER` | `workload_identity_provider` |
| `GCP_SERVICE_ACCOUNT` | `service_account` |

CI checks the Terraform code on every pull request (`fmt -check`, `init -lockfile=readonly`, `validate`). It never logs in to GCP and never sees state.

## Building dbt from GitHub Actions

`.github/workflows/cd.yml` runs `dbt build` in BigQuery when `main` changes (decision 019). It is off until it is turned on.

**Turn it on (once):** in GitHub, go to **Settings → Secrets and variables → Actions**.

| Type | Name | Value |
|---|---|---|
| Variable | `GCP_WORKLOAD_IDENTITY_PROVIDER` | `terraform output -raw workload_identity_provider` |
| Variable | `GCP_SERVICE_ACCOUNT` | `terraform output -raw service_account` |
| Secret | `DBT_PSEUDONYM_SALT` | The value in the local `.env` |
| Variable | `DBT_BUILD_ENABLED` | `true` |

The salt must be identical in `.env` and in the secret. If it is ever changed, change both.

**Run it by hand:** **Actions → CD → Run workflow** on `main`. Each run saves dbt's `run_results.json` and `manifest.json` as the artifact `dbt-results`.

**Turn it off:** set `DBT_BUILD_ENABLED` to `false`.

## Troubleshooting

- **`SERVICE_DISABLED` or "has not been used in project" right after an API was enabled:** Google needs a minute or two. Wait and run `plan -out=tfplan` and `apply tfplan` again; Terraform continues where it stopped.
- **Large numbers look wrong in a plan** (for example `889032704` instead of `5184000000`, or a negative `creation_time`): Terraform is a 32-bit build. Install the 64-bit build, delete `.terraform/` and run `terraform init` again.
- **The Workload Identity pool cannot be created after a destroy:** a deleted pool keeps its id for 30 days. Use a new `workload_identity_pool_id` or wait.
- **The CD run fails at "Log in to Google Cloud":** check that both GCP variables are set exactly as in `terraform output`, and that the run is on `main`. Other branches are refused by design.
- **CI fails on `-lockfile=readonly` after a provider upgrade:** update the lock file for all platforms and commit it:

```bash
terraform providers lock -platform=windows_amd64 -platform=linux_amd64 -platform=darwin_amd64 -platform=darwin_arm64
```
