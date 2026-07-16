// Overrides Healthcare's stock Patient Appointment calendar view (which titles
// events by patient name only and colors by Appointment Type). This version
// titles by patient + practitioner + status, sizes events by real duration,
// and colors by status so front office can see at a glance which appointments
// are Confirmed / Checked In / Cancelled etc.
frappe.views.calendar["Patient Appointment"] = {
	field_map: {
		start: "start",
		end: "end",
		id: "name",
		title: "title",
		allDay: "allDay",
		eventColor: "color"
	},
	order_by: "appointment_date",
	get_events_method: "ssw_wellness.ssw_wellness.setup.get_appointment_calendar_events"
};
