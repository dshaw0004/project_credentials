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


def _user_project_access(user):
    """Returns {project: has_organisation_access} for the projects this user is assigned to."""
    rows = frappe.get_all(
        "Project User",
        filters={"user": user, "parenttype": "Project"},
        fields=["parent", "has_organisation_access"],
    )
    access = {}
    for r in rows:
        # if the user appears twice, keep the more permissive value
        access[r.parent] = bool(access.get(r.parent) or r.has_organisation_access)
    return access


def _user_employee(user):
    return frappe.db.get_value("Employee", {"user_id": user, "status": "Active"}, "name")


def get_permission_query_conditions(user=None):
    user = user or frappe.session.user
    if _is_manager(user):
        return ""

    access = _user_project_access(user)
    if not access:
        return "1=0"

    employee = _user_employee(user)
    all_projects = list(access)
    org_projects = [p for p, has_org in access.items() if has_org]
    t = "`tabProject Credential`"

    def in_list(projects):
        return ", ".join(frappe.db.escape(p) for p in projects)

    clauses = []
    if employee:
        clauses.append(
            f"({t}.is_organisation_account = 0 and {t}.employee = {frappe.db.escape(employee)} "
            f"and {t}.project in ({in_list(all_projects)}))"
        )
    if org_projects:
        clauses.append(
            f"({t}.is_organisation_account = 1 and {t}.project in ({in_list(org_projects)}))"
        )
    if not clauses:
        return "1=0"

    return f"({t}.enabled = 1 and ({' or '.join(clauses)}))"


def has_permission(doc, ptype=None, user=None):
    user = user or frappe.session.user
    if _is_manager(user):
        return True
    if ptype not in (None, "read") or not doc.enabled:
        return False

    access = _user_project_access(user)
    if doc.project not in access:
        return False

    if doc.is_organisation_account:
        return access[doc.project]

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
