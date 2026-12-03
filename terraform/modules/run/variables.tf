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
  default     = "us-docker.pkg.dev/cloudrun/container/hello"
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
  default = "2"
}

variable "memory" {
  type    = string
  default = "4Gi"
}

variable "min_instances" {
  type    = number
  default = 0
}

variable "max_instances" {
  type    = number
  default = 3
}

variable "concurrency" {
  type    = number
  default = 40
}

variable "timeout" {
  description = "Also the max length of a WebSocket session."
  type        = string
  default     = "3600s"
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

variable "invokers" {
  description = "Static key => IAM member allowed to call the service."
  type        = map(string)
  default     = {}
}

variable "labels" {
  type    = map(string)
  default = {}
}