variable "project_id" {
  type = string
}

variable "region" {
  type = string
}

variable "name" {
  type = string
}

variable "keep_count" {
  type    = number
  default = 20
}

variable "labels" {
  type    = map(string)
  default = {}
}