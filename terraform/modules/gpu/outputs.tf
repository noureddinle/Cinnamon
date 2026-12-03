output "name" {
  value = google_compute_instance.this.name
}

output "zone" {
  value = google_compute_instance.this.zone
}

output "ip" {
  value = google_compute_address.ip.address
}