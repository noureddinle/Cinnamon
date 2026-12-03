variable "project_id" {
  type = string
}

variable "prefix" {
  type = string
}

variable "region" {
  type = string
}

variable "buckets" {
  description = "Bucket name => settings."
  type = map(object({
    delete_after_days = optional(number)
  }))
}

variable "access" {
  description = "Static key => { bucket, role, member }."
  type = map(object({
    bucket = string
    role   = string
    member = string
  }))
  default = {}
}

variable "labels" {
  type    = map(string)
  default = {}
}