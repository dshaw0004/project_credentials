frappe.ui.form.on("Project Credential", {
	refresh(frm) {
		if (frm.is_new()) return;

		// Normal employees: everything read-only except the password
		const is_manager =
			frappe.user_roles.includes("System Manager") ||
			frappe.user_roles.includes("Credential Manager");
		if (!is_manager) {
			Object.keys(frm.fields_dict).forEach((fieldname) => {
				if (fieldname !== "password") {
					frm.set_df_property(fieldname, "read_only", 1);
				}
			});
		}

		const fetch_password = () =>
			frappe.call({
				method: "project_credentials.project_credentials.doctype.project_credential.project_credential.reveal_password",
				args: { name: frm.doc.name },
			});

		frm.add_custom_button(__("Show Password"), () => {
			fetch_password().then((r) => {
				if (!r.message) return frappe.msgprint(__("No password stored"));
				frappe.msgprint({
					title: __("Password"),
					message: `<div style="font-family:monospace;font-size:16px;word-break:break-all;user-select:all">${frappe.utils.escape_html(r.message)}</div>`,
				});
			});
		});

		frm.add_custom_button(__("Copy Password"), () => {
			fetch_password().then((r) => {
				if (!r.message) return frappe.msgprint(__("No password stored"));
				frappe.utils.copy_to_clipboard(r.message);
			});
		});
	},
});
