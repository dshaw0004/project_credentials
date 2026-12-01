# Project Credentials

Frappe/ERPNext app for sharing project-wise logins with assigned employees.

## Install
```
cd ~/frappe-bench
bench get-app https://github.com/<your-org>/project_credentials.git
bench --site <yoursite> install-app project_credentials
bench --site <yoursite> migrate
bench restart
```
Private repo: use `https://<token>@github.com/<your-org>/project_credentials.git` or an SSH URL.

## Setup
1. Give the system administrator the **Credential Manager** role.
2. Add employees to **Project > Users** (their User must be linked on the Employee record, User ID field).
3. Add credentials under **Project Credential**. Tick *Organisation Level Account* for shared accounts.

## Access rules
- Credential Manager / System Manager: everything.
- Employee: read-only; only enabled credentials of projects they are assigned to, that are either organisation-level or linked to them.

## Update later
```
bench update --apps project_credentials   # or: cd apps/project_credentials && git pull; bench --site <site> migrate
```
