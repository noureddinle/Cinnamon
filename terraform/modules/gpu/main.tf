locals {
  region = join("-", slice(split("-", var.zone), 0, 2))
}

resource "google_compute_address" "ip" {
  project      = var.project_id
  name         = "${var.name}-ip"
  region       = local.region
  subnetwork   = var.subnet_id
  address_type = "INTERNAL"
}

resource "google_compute_instance" "this" {
  project      = var.project_id
  name         = var.name
  zone         = var.zone
  machine_type = var.machine_type
  tags         = ["gpu", "ssh"]
  labels       = var.labels

  allow_stopping_for_update = true

  boot_disk {
    initialize_params {
      image = var.image
      size  = var.disk_size_gb
      type  = "pd-balanced"
    }
  }

  # No public IP. Outbound traffic goes through Cloud NAT.
  network_interface {
    subnetwork = var.subnet_id
    network_ip = google_compute_address.ip.address
  }

  # GPUs cannot live-migrate.
  scheduling {
    on_host_maintenance = "TERMINATE"
    automatic_restart   = true
  }

  service_account {
    email  = var.service_account
    scopes = ["cloud-platform"]
  }

  metadata = {
    enable-oslogin        = "TRUE"
    install-nvidia-driver = "True"

    vllm-compose   = var.compose.vllm
    speech-compose = var.compose.speech
    worker-compose = var.compose.worker

    # Set by Cloud Build on each deploy. Empty = container not started yet.
    speech-image = ""
    worker-image = ""

    startup-script = templatefile("${path.module}/startup.sh.tftpl", {
      project_id    = var.project_id
      registry_host = var.registry_host
      vllm          = var.vllm
      secrets       = var.secrets
      env           = var.env
    })
  }

  lifecycle {
    ignore_changes = [
      metadata["speech-image"],
      metadata["worker-image"],
    ]
  }
}

resource "google_compute_firewall" "ports" {
  project       = var.project_id
  name          = "${var.name}-ports"
  network       = var.network_id
  direction     = "INGRESS"
  source_ranges = var.allowed_ranges
  target_tags   = ["gpu"]

  allow {
    protocol = "tcp"
    ports    = ["8090", "8100"]
  }
}