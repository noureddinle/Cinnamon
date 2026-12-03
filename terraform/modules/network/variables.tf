variable "project_id" {
  type = string
}

variable "name" {
  type = string
}

variable "subnets" {
  type = map(object({
    region = string
    cidr   = string
  }))
}

variable "nat_regions" {
  type    = list(string)
  default = []
}