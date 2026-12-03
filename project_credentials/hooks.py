app_name = "project_credentials"
app_title = "Project Credentials"
app_publisher = "dshaw0004"
app_description = "Share project-wise credentials securely with assigned employees"
app_email = "dipankar@dshaw.dev"
app_license = "MIT"

required_apps = ["erpnext"]

# Role must exist BEFORE the doctype (which references it) is synced
before_install = "project_credentials.install.ensure_roles"
before_migrate = "project_credentials.install.ensure_roles"
after_install = "project_credentials.install.create_project_user_field"
after_migrate = "project_credentials.install.create_project_user_field"

permission_query_conditions = {
    "Project Credential": "project_credentials.project_credentials.doctype.project_credential.project_credential.get_permission_query_conditions",
}

has_permission = {
    "Project Credential": "project_credentials.project_credentials.doctype.project_credential.project_credential.has_permission",
}
