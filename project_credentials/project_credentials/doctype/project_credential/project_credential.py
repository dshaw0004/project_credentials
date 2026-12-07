import frappe
from frappe import _
from frappe.model.document import Document
from frappe.model import no_value_fields
from frappe.utils import cstr

MANAGER_ROLES = {"System Manager", "Credential Manager"}

# Fields a normal employee may change on their own credential (when allowed in settings)
EMPLOYEE_EDITABLE_FIELDS = {"password"}


class ProjectCredential(Document):
    def validate(self):
        if self.is_organisation_account:
            self.employee = None
            self.employee_name = None
        elif not self.employee:
            frappe.throw(_("Employee is mandatory for non-organisation accounts"))

        if not _is_manager(frappe.session.user):
            self._validate_employee_edit()

    def _validate_employee_edit(self):
        """Employees may only change whitelisted fields (the password) of existing credentials."""
        before = self.get_doc_before_save()
        if not before:
            frappe.throw(_("Not permitted"), frappe.PermissionError)

        for df in self.meta.fields:
            if df.fieldtype in no_value_fields or df.fieldtype == "Password":
                continue
            if df.fieldname in EMPLOYEE_EDITABLE_FIELDS:
                continue
            if cstr(self.get(df.fieldname)) != cstr(before.get(df.fieldname)):
                frappe.throw(
                    _("You can only change the password. '{0}' cannot be changed.").format(_(df.label)),
                    frappe.PermissionError,
                )


# ---------------------------------------------------------------- helpers

def _is_manager(user):
    return user == "Administrator" or bool(MANAGER_ROLES & set(frappe.get_roles(user)))


def _settings():
    return frappe.get_cached_doc("Project Credential Settings")


def _user_employee(user):
    return frappe.db.get_value("Employee", {"user_id": user, "status": "Active"}, "name")


def _user_project_access(user):
    """{project: has_organisation_access} for projects the user is listed in."""
    rows = frappe.get_all(
        "Project User",
        filters={"user": user, "parenttype": "Project"},
        fields=["parent", "has_organisation_access"],
    )
    access = {}
    for r in rows:
        access[r.parent] = bool(access.get(r.parent) or r.has_organisation_access)
    return access


def _can_see_org_credential(access, project, settings):
    if project not in access:
        return False
    return access[project] if settings.require_org_access_flag else True


def _owns_credential(doc, user, access, settings):
    """True if this is the user's own employee-level credential (project rule per settings)."""
    if doc.is_organisation_account or not doc.employee:
        return False
    if doc.employee != _user_employee(user):
        return False
    if settings.require_project_for_own_credentials and doc.project not in access:
        return False
    return True


# ------------------------------------------------------------ permissions

def get_permission_query_conditions(user=None):
    """Filters list views, reports and API queries."""
    user = user or frappe.session.user
    if _is_manager(user):
        return ""

    settings = _settings()
    access = _user_project_access(user)
    employee = _user_employee(user)
    t = "`tabProject Credential`"

    def in_list(projects):
        return ", ".join(frappe.db.escape(p) for p in projects)

    clauses = []

    # own (employee-level) credentials
    if employee:
        own = f"{t}.is_organisation_account = 0 and {t}.employee = {frappe.db.escape(employee)}"
        if settings.require_project_for_own_credentials:
            if access:
                clauses.append(f"({own} and {t}.project in ({in_list(access)}))")
        else:
            clauses.append(f"({own})")

    # organisation-level credentials
    org_projects = [p for p in access if _can_see_org_credential(access, p, settings)]
    if org_projects:
        clauses.append(f"({t}.is_organisation_account = 1 and {t}.project in ({in_list(org_projects)}))")

    if not clauses:
        return "1=0"
    return f"({t}.enabled = 1 and ({' or '.join(clauses)}))"


def has_permission(doc, ptype=None, user=None):
    """Single-document check (read, write, password reveal)."""
    user = user or frappe.session.user
    if _is_manager(user):
        return True

    # employees can never create, delete, share, etc.
    if ptype not in (None, "read", "write") or not doc.enabled:
        return False

    settings = _settings()
    access = _user_project_access(user)

    if ptype == "write":
        return bool(settings.allow_employee_edit_own_credentials) and _owns_credential(
            doc, user, access, settings
        )

    if doc.is_organisation_account:
        return _can_see_org_credential(access, doc.project, settings)
    return _owns_credential(doc, user, access, settings)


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
