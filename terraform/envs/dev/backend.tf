# terraform init -backend-config="bucket=<project_id>-software-tfstate"
terraform {
  backend "gcs" {
    prefix = "envs/dev"
  }
}