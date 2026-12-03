output "emails" {
  value = { for key, account in google_service_account.this : key => account.email }
}

output "members" {
  value = { for key, account in google_service_account.this : key => account.member }
}