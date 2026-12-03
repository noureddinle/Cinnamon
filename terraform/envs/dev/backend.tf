# terraform init -backend-config="bucket=<project_id>-cinnamon-tfstate"
terraform {
  backend "gcs" {
    prefix = "envs/dev"
  }
}