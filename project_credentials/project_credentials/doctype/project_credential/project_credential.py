import frappe
from frappe import _
from frappe.model.document import Document

MANAGER_ROLES = {"System Manager", "Credential Manager"}


class ProjectCredential(Document):
    def validate(self):
        if self.is_organisation_account:
            self.employee = None
            self.employee_name = None
        elif not self.employee:
            frappe.throw(_("Employee is mandatory for non-organisation accounts"))


def _is_manager(user):
    return user == "Administrator" or bool(MANAGER_ROLES & set(frappe.get_roles(user)))


def _user_projects(user):
    # Employees are "assigned" to a project through the standard Project > Users table
    return frappe.get_all(
        "Project User",
        filters={"user": user, "parenttype": "Project"},
        pluck="parent",
    )


def _user_employee(user):
    return frappe.db.get_value("Employee", {"user_id": user, "status": "Active"}, "name")


def get_permission_query_conditions(user=None):
    """Restricts list views / reports / API queries."""
    user = user or frappe.session.user
    if _is_manager(user):
        return ""

    projects = _user_projects(user)
    if not projects:
        return "1=0"

    employee = _user_employee(user)
    project_list = ", ".join(frappe.db.escape(p) for p in projects)
    cond = f"`tabProject Credential`.enabled = 1 and `tabProject Credential`.project in ({project_list})"

    owner_cond = "`tabProject Credential`.is_organisation_account = 1"
    if employee:
        owner_cond += f" or `tabProject Credential`.employee = {frappe.db.escape(employee)}"
    return f"({cond} and ({owner_cond}))"


def has_permission(doc, ptype=None, user=None):
    """Restricts single-document access (including password reveal)."""
    user = user or frappe.session.user
    if _is_manager(user):
        return True
    if ptype not in (None, "read"):
        return False
    if not doc.enabled or doc.project not in _user_projects(user):
        return False
    if doc.is_organisation_account:
        return True
    return bool(doc.employee) and doc.employee == _user_employee(user)


@frappe.whitelist()
def reveal_password(name):
    """Return the plain password if the caller may read this credential, and log the view."""
    doc = frappe.get_doc("Project Credential", name)
    if not frappe.has_permission("Project Credential", "read", doc=doc):
        frappe.throw(_("Not permitted"), frappe.PermissionError)

    password = doc.get_password("password", raise_exception=False)

    frappe.get_doc(
        {
            "doctype": "Comment",
            "comment_type": "Info",
            "reference_doctype": "Project Credential",
            "reference_name": name,
            "content": _("{0} viewed the password").format(frappe.session.user),
        }
    ).insert(ignore_permissions=True)

    return password
