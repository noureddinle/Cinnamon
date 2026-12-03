output "apis" {
  value = [for api in google_project_service.this : api.service]
}