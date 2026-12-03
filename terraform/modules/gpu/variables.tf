variable "project_id" {
  type = string
}

variable "name" {
  type = string
}

variable "zone" {
  type = string
}

variable "machine_type" {
  description = "G2 includes L4 GPUs: g2-standard-48 = 4x L4."
  type        = string
}

variable "image" {
  description = "Deep Learning VM: NVIDIA driver + Docker."
  type        = string
  default     = "projects/deeplearning-platform-release/global/images/family/common-cu128-ubuntu-2204-nvidia-570"
}

variable "disk_size_gb" {
  type    = number
  default = 300
}

variable "network_id" {
  type = string
}

variable "subnet_id" {
  type = string
}

variable "allowed_ranges" {
  description = "CIDRs allowed to reach speech (8090) and vllm (8100)."
  type        = list(string)
}

variable "service_account" {
  type = string
}

variable "registry_host" {
  type = string
}

variable "compose" {
  description = "Contents of docker/compose/{vllm,speech,worker}.yml."
  type = object({
    vllm   = string
    speech = string
    worker = string
  })
}

variable "vllm" {
  type = object({
    image   = string
    model   = string
    gpus    = number
    memory  = number
    context = number
    parser  = string
  })
}

variable "secrets" {
  description = "Secret Manager IDs."
  type = object({
    database_url    = string
    internal_key    = string
    realtime_secret = string
    huggingface     = string
  })
}

variable "env" {
  description = "Plain app settings written to .env.app."
  type        = map(string)
  default     = {}
}

variable "labels" {
  type    = map(string)
  default = {}
}