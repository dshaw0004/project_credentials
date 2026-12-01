import frappe


def ensure_roles():
    if not frappe.db.exists("Role", "Credential Manager"):
        frappe.get_doc(
            {"doctype": "Role", "role_name": "Credential Manager", "desk_access": 1}
        ).insert(ignore_permissions=True)
