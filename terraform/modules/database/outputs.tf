output "connection_name" {
  value = google_sql_database_instance.this.connection_name
}

output "private_ip" {
  value = google_sql_database_instance.this.private_ip_address
}

output "database" {
  value = google_sql_database.this.name
}

output "user" {
  value = google_sql_user.this.name
}