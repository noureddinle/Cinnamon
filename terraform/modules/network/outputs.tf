output "id" {
  value = google_compute_network.this.id
}

# Using this output makes Cloud SQL wait until the private connection exists.
output "sql_network_id" {
  value = google_service_networking_connection.sql.network
}

output "subnet_ids" {
  value = { for key, subnet in google_compute_subnetwork.this : key => subnet.id }
}

output "subnet_cidrs" {
  value = { for key, subnet in google_compute_subnetwork.this : key => subnet.ip_cidr_range }
}