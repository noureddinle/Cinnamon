locals {
  name       = "cinnamon"
  gpu_region = join("-", slice(split("-", var.gpu_zone), 0, 2))
  compose    = "${path.root}/../../../docker/compose"

  labels = {
    app         = local.name
    environment = "dev"
    managed_by  = "terraform"
  }

  database_url = format(
    "postgresql://%s:%s@%s:5432/%s?sslmode=require",
    module.database.user,
    random_password.database.result,
    module.database.private_ip,
    module.database.database,
  )

  # Shared by api and the GPU VM.
  env = {
    ENVIRONMENT        = "production"
    GCP_PROJECT_ID     = var.project_id
    GCP_REGION         = var.region
    LLM_MODEL          = var.llm_model
    LLM_CONTEXT_LIMIT  = tostring(var.vllm_context)
    GCP_STORAGE_BUCKET = module.storage.names["audio"]
    JOBS_RESULT_BUCKET = module.storage.names["results"]
  }
}

# =============================================================================
# Foundation
# =============================================================================

module "apis" {
  source = "../../modules/apis"

  project_id = var.project_id
}

module "network" {
  source = "../../modules/network"

  project_id = var.project_id
  name       = local.name

  subnets = {
    app = { region = var.region, cidr = "10.10.0.0/24" }
    gpu = { region = local.gpu_region, cidr = "10.20.0.0/24" }
  }

  nat_regions = [local.gpu_region]

  depends_on = [module.apis]
}

module "registry" {
  source = "../../modules/registry"

  project_id = var.project_id
  region     = var.region
  name       = local.name
  labels     = local.labels

  depends_on = [module.apis]
}

module "accounts" {
  source = "../../modules/accounts"

  project_id = var.project_id
  prefix     = local.name

  accounts = {
    api        = "Cinnamon api (Cloud Run)"
    gpu        = "Cinnamon GPU VM (vllm, speech, worker)"
    migrations = "Cinnamon migrations (Cloud Run job)"
    deploy     = "Cinnamon deploy (Cloud Build)"
  }

  roles = {
    api        = ["roles/logging.logWriter", "roles/monitoring.metricWriter"]
    gpu        = ["roles/logging.logWriter", "roles/monitoring.metricWriter", "roles/artifactregistry.reader"]
    migrations = ["roles/logging.logWriter"]
    deploy = [
      "roles/run.developer",
      "roles/artifactregistry.writer",
      "roles/compute.instanceAdmin.v1",
      # deploy-gpu SSHes to the VM through IAP with OS Login.
      "roles/iap.tunnelResourceAccessor",
      "roles/compute.osAdminLogin",
      "roles/logging.logWriter",
    ]
  }

  act_as = {
    deploy = ["api", "gpu", "migrations"]
  }

  depends_on = [module.apis]
}

# =============================================================================
# Data
# =============================================================================

resource "random_password" "database" {
  length  = 32
  special = false
}

resource "random_password" "internal_key" {
  length  = 48
  special = false
}

resource "random_password" "realtime_secret" {
  length  = 48
  special = false
}

module "database" {
  source = "../../modules/database"

  project_id          = var.project_id
  name                = "${local.name}-db"
  region              = var.region
  network_id          = module.network.sql_network_id
  tier                = var.db_tier
  deletion_protection = var.db_deletion_protection
  database            = "cinnamon"
  user                = "cinnamon"
  password            = random_password.database.result
  labels              = local.labels
}

module "secrets" {
  source = "../../modules/secrets"

  project_id = var.project_id
  prefix     = local.name
  labels     = local.labels

  secrets = {
    database-url = {
      readers = {
        api        = module.accounts.members["api"]
        gpu        = module.accounts.members["gpu"]
        migrations = module.accounts.members["migrations"]
      }
    }
    internal-key = {
      readers = {
        api = module.accounts.members["api"]
        gpu = module.accounts.members["gpu"]
      }
    }
    realtime-secret = {
      readers = {
        api = module.accounts.members["api"]
        gpu = module.accounts.members["gpu"]
      }
    }
    huggingface = {
      readers = {
        api = module.accounts.members["api"]
        gpu = module.accounts.members["gpu"]
      }
    }
    web-search = {
      readers = {
        api = module.accounts.members["api"]
      }
    }
  }

  values = {
    database-url    = local.database_url
    internal-key    = random_password.internal_key.result
    realtime-secret = random_password.realtime_secret.result
    huggingface     = var.huggingface_token
    web-search      = var.tavily_api_key
  }

  depends_on = [module.apis]
}

module "storage" {
  source = "../../modules/storage"

  project_id = var.project_id
  prefix     = local.name
  region     = var.region
  labels     = local.labels

  buckets = {
    audio   = { delete_after_days = 90 }
    results = { delete_after_days = 30 }
    builds  = { delete_after_days = 7 }
  }

  access = {
    audio-api     = { bucket = "audio", role = "roles/storage.objectAdmin", member = module.accounts.members["api"] }
    audio-gpu     = { bucket = "audio", role = "roles/storage.objectViewer", member = module.accounts.members["gpu"] }
    results-gpu   = { bucket = "results", role = "roles/storage.objectAdmin", member = module.accounts.members["gpu"] }
    results-api   = { bucket = "results", role = "roles/storage.objectViewer", member = module.accounts.members["api"] }
    builds-deploy = { bucket = "builds", role = "roles/storage.objectAdmin", member = module.accounts.members["deploy"] }
  }

  depends_on = [module.apis]
}

# =============================================================================
# Compute
# =============================================================================

module "gpu" {
  source = "../../modules/gpu"

  project_id      = var.project_id
  name            = "${local.name}-gpu"
  zone            = var.gpu_zone
  machine_type    = var.gpu_machine_type
  network_id      = module.network.id
  subnet_id       = module.network.subnet_ids["gpu"]
  allowed_ranges  = [module.network.subnet_cidrs["app"], module.network.subnet_cidrs["gpu"]]
  service_account = module.accounts.emails["gpu"]
  registry_host   = module.registry.host
  labels          = local.labels

  compose = {
    vllm   = file("${local.compose}/vllm.yml")
    speech = file("${local.compose}/speech.yml")
    worker = file("${local.compose}/worker.yml")
  }

  vllm = {
    image   = var.vllm_image
    model   = var.llm_model
    gpus    = var.vllm_gpus
    memory  = 0.65
    context = var.vllm_context
    parser  = var.vllm_parser
  }

  secrets = {
    database_url    = module.secrets.ids["database-url"]
    internal_key    = module.secrets.ids["internal-key"]
    realtime_secret = module.secrets.ids["realtime-secret"]
    huggingface     = module.secrets.ids["huggingface"]
  }

  env = local.env
}

module "api" {
  source = "../../modules/run"

  project_id      = var.project_id
  name            = "${local.name}-api"
  region          = var.region
  service_account = module.accounts.emails["api"]
  network_id      = module.network.id
  subnet_id       = module.network.subnet_ids["app"]
  invokers        = var.api_invokers
  labels          = local.labels

  env = merge(local.env, {
    LLM_BASE_URL     = "http://${module.gpu.ip}:8100/v1"
    SPEECH_URL       = "http://${module.gpu.ip}:8090"
    EMBEDDING_DEVICE = "cpu"
  })

  secrets = {
    VECTOR_DATABASE_URL   = module.secrets.ids["database-url"]
    INTERNAL_API_KEY      = module.secrets.ids["internal-key"]
    REALTIME_TOKEN_SECRET = module.secrets.ids["realtime-secret"]
    HUGGINGFACE_TOKEN     = module.secrets.ids["huggingface"]
    WEB_SEARCH_API_KEY    = module.secrets.ids["web-search"]
  }
}

module "migrations" {
  source = "../../modules/job"

  project_id      = var.project_id
  name            = "${local.name}-migrations"
  region          = var.region
  service_account = module.accounts.emails["migrations"]
  network_id      = module.network.id
  subnet_id       = module.network.subnet_ids["app"]
  labels          = local.labels

  secrets = {
    VECTOR_DATABASE_URL = module.secrets.ids["database-url"]
  }
}