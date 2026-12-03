resource "google_service_account" "this" {
  for_each = var.accounts

  project      = var.project_id
  account_id   = "${var.prefix}-${each.key}"
  display_name = each.value
}

locals {
  roles = merge([
    for account, roles in var.roles : {
      for role in roles : "${account}/${role}" => {
        account = account
        role    = role
      }
    }
  ]...)

  act_as = merge([
    for account, targets in var.act_as : {
      for target in targets : "${account}/${target}" => {
        account = account
        target  = target
      }
    }
  ]...)
}

resource "google_project_iam_member" "this" {
  for_each = local.roles

  project = var.project_id
  role    = each.value.role
  member  = google_service_account.this[each.value.account].member
}

# Lets one account deploy resources that run as another account.
resource "google_service_account_iam_member" "act_as" {
  for_each = local.act_as

  service_account_id = google_service_account.this[each.value.target].id
  role               = "roles/iam.serviceAccountUser"
  member             = google_service_account.this[each.value.account].member
}