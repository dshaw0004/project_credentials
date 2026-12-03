import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def ensure_roles():
    if not frappe.db.exists("Role", "Credential Manager"):
        frappe.get_doc(
            {"doctype": "Role", "role_name": "Credential Manager", "desk_access": 1}
        ).insert(ignore_permissions=True)


def create_project_user_field():
    create_custom_fields(
        {
            "Project User": [
                {
                    "fieldname": "has_organisation_access",
                    "fieldtype": "Check",
                    "label": "Have organisation account access",
                    "default": "0",
                    "in_list_view": 1,
                    "insert_after": "user",
                }
            ]
        },
        update=True,
    )
