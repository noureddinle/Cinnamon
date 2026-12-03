output "api_url" {
  value = module.api.url
}

output "registry" {
  value = module.registry.url
}

output "builds_bucket" {
  value = module.storage.names["builds"]
}

output "gpu" {
  value = {
    name = module.gpu.name
    zone = module.gpu.zone
    ip   = module.gpu.ip
  }
}

output "migrations_job" {
  value = module.migrations.name
}

output "database" {
  value = module.database.connection_name
}

output "deploy_account" {
  value = module.accounts.emails["deploy"]
}