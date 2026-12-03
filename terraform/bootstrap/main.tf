resource "google_storage_bucket" "terraform_state" {
  name          = "${var.project_id}-cinnamon-tfstate"
  project       = var.project_id
  location      = upper(var.region)
  storage_class = "STANDARD"

  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false
  deletion_policy             = "PREVENT"

  labels = {
    application = "cinnamon"
    environment = "dev"
    purpose     = "terraform-state"
  }

  versioning {
    enabled = true
  }

  lifecycle {
    prevent_destroy = true
  }
}