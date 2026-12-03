variable "project_id" {
  type = string
}

variable "region" {
  description = "Cloud Run, Cloud SQL, buckets, registry."
  type        = string
  default     = "europe-west9"
}

variable "gpu_zone" {
  description = "europe-west9 has no L4 GPUs."
  type        = string
  default     = "europe-west4-a"
}

variable "gpu_machine_type" {
  description = "g2-standard-48 = 4x L4 (96 GB), enough for Gemma 26B in bf16."
  type        = string
  default     = "g2-standard-48"
}

variable "vllm_image" {
  description = "Pin a version, e.g. vllm/vllm-openai:vX.Y.Z."
  type        = string
}

variable "vllm_parser" {
  description = "vLLM --tool-call-parser for your model."
  type        = string
}

variable "vllm_gpus" {
  description = "GPUs vLLM splits the model across."
  type        = number
  default     = 4
}

variable "vllm_context" {
  type    = number
  default = 32768
}

variable "llm_model" {
  type    = string
  default = "google/gemma-4-26B-A4B-it"
}

variable "huggingface_token" {
  description = "For gated models (Gemma, pyannote)."
  type        = string
  sensitive   = true
}

variable "db_tier" {
  type    = string
  default = "db-custom-2-7680"
}

variable "db_deletion_protection" {
  type    = bool
  default = true
}

variable "api_invokers" {
  description = "Who can call the api, e.g. { public = \"allUsers\" }."
  type        = map(string)
  default     = {}
}

variable "tavily_api_key" {
  type      = string
  sensitive = true
}
