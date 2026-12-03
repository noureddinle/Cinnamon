variable "project_id" {
  type = string
}

variable "name" {
  type = string
}

variable "region" {
  type = string
}

variable "image" {
  description = "Only used on first apply; Cloud Build replaces it."
  type        = string
  default     = "us-docker.pkg.dev/cloudrun/container/job"
}

variable "service_account" {
  type = string
}

variable "network_id" {
  type = string
}

variable "subnet_id" {
  type = string
}

variable "cpu" {
  type    = string
  default = "1"
}

variable "memory" {
  type    = string
  default = "512Mi"
}

variable "timeout" {
  type    = string
  default = "600s"
}

variable "env" {
  type    = map(string)
  default = {}
}

variable "secrets" {
  description = "Env var name => Secret Manager ID."
  type        = map(string)
  default     = {}
}

variable "labels" {
  type    = map(string)
  default = {}
}