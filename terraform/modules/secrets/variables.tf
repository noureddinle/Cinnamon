variable "project_id" {
  type = string
}

variable "prefix" {
  type = string
}

variable "secrets" {
  description = "Secret name => readers (short name => IAM member)."
  type = map(object({
    readers = map(string)
  }))
}

variable "values" {
  description = "Secret name => value."
  type        = map(string)
  sensitive   = true
}

variable "labels" {
  type    = map(string)
  default = {}
}
