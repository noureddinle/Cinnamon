variable "project_id" {
  type = string
}

variable "prefix" {
  type = string
}

variable "accounts" {
  description = "Short name => display name."
  type        = map(string)
}

variable "roles" {
  description = "Short name => project roles."
  type        = map(list(string))
  default     = {}
}

variable "act_as" {
  description = "Short name => accounts it may act as."
  type        = map(list(string))
  default     = {}
}