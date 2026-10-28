variable "project_id" {
  description = "ID of the existing GCP project for this deployment."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{4,28}[a-z0-9]$", var.project_id))
    error_message = "Use a valid GCP project ID: 6-30 lowercase letters, digits, or hyphens; start with a letter and end with a letter or digit."
  }
}

variable "region" {
  description = "GCP region for development resources."
  type        = string
  default     = "europe-west9"
  nullable    = false
}