// Adds a "View Schedule Grid" button on the Healthcare Practitioner form for
// Doctors (and dual-role Doctor+Therapist practitioners) that jumps straight to
// the Doctor Schedule Grid pre-filtered to this practitioner's own calendar.
frappe.ui.form.on('Healthcare Practitioner', {
	refresh(frm) {
		if (!frm.is_new() && ['Doctor', 'Both'].includes(frm.doc.ssw_practitioner_type)) {
			frm.add_custom_button(__('View Schedule Grid'), () => {
				frappe.route_options = { practitioner: frm.doc.name };
				frappe.set_route('doctor_schedule_grid');
			});
		}
	}
});
