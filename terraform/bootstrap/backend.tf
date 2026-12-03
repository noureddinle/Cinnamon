# terraform init -migrate-state -backend-config="bucket=<project_id>-software-tfstate"
terraform {
  backend "gcs" {
    prefix = "bootstrap"
  }
}