variable "project_id" {
  type = string
}

variable "name" {
  type = string
}

variable "region" {
  type = string
}

variable "network_id" {
  description = "Pass network.sql_network_id so the private connection exists first."
  type        = string
}

variable "tier" {
  type    = string
  default = "db-custom-2-7680"
}

variable "disk_size_gb" {
  type    = number
  default = 20
}

variable "deletion_protection" {
  type    = bool
  default = true
}

variable "database" {
  type = string
}

variable "user" {
  type = string
}

variable "password" {
  type      = string
  sensitive = true
}

variable "labels" {
  type    = map(string)
  default = {}
}