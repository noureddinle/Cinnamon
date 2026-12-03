output "terraform_state_bucket" {
  description = "Name of the bucket used for Terraform remote state."
  value       = google_storage_bucket.terraform_state.name
}