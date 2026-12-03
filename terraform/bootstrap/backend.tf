# terraform init -migrate-state -backend-config="bucket=<project_id>-cinnamon-tfstate"
terraform {
  backend "gcs" {
    prefix = "bootstrap"
  }
}