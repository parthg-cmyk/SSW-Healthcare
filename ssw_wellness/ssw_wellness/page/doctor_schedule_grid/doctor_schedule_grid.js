/* ============================================================
   SSW Wellness — Doctor Schedule Grid
   One real Frappe Calendar (FullCalendar) for the selected doctor, full width —
   built for front office to see that doctor's availability at a glance and
   click an open slot to book. Pick a different doctor from the filter above.
   ============================================================ */

frappe.pages['doctor_schedule_grid'].on_page_load = function (wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Doctor Schedule Grid',
		single_column: true
	});

	frappe.dom.set_style(`
		.ssw-page-wrap { padding: 4px 4px 24px; }
		.ssw-practitioner-filter { width: 220px; margin: 18px 0 20px; }
		.ssw-practitioner-filter .frappe-control { margin-bottom: 0; }
		.ssw-doc-col {
			width: 100%; margin-top: 4px;
			border: 1px solid var(--border-color, #e2e8f0); border-radius: 10px;
			background: var(--card-bg, #fff); box-shadow: 0 1px 3px rgba(0,0,0,0.05);
			overflow: hidden;
		}
		.ssw-doc-col-header {
			padding: 14px 20px; font-weight: 700; font-size: 14px;
			background: var(--control-bg, #f8fafc); border-bottom: 1px solid var(--border-color, #e2e8f0);
			cursor: pointer; color: var(--heading-color, #1e293b);
		}
		.ssw-doc-col-header:hover { color: var(--text-color, #0d9488); }
		.ssw-doc-col .footnote-area { display: none; } /* "select/drag to create" hint + Hide Weekends button — not needed here */

		/* breathing room around FullCalendar's own toolbar + grid, which otherwise
		   butt up against the card header and edges with no padding at all */
		.ssw-doc-col .fc-header-toolbar {
			margin: 18px 20px 14px !important;
			flex-wrap: nowrap !important; /* was wrapping to 2 lines once margin ate into its width */
		}
		.ssw-doc-col .fc-toolbar-chunk { display: flex; align-items: center; white-space: nowrap; }
		.ssw-doc-col .fc-view-harness { margin: 0 20px 20px; }
		.ssw-doc-col .fc-toolbar.fc-header-toolbar { gap: 10px; }
		.ssw-doc-col .fc-button-group { gap: 2px; flex-wrap: nowrap; }
		.ssw-doc-col .fc-col-header-cell { padding: 8px 0 !important; }
		.ssw-doc-col .fc-timegrid-slot-label { padding-right: 10px !important; }
		.ssw-doc-col .fc-event { padding: 3px 6px !important; }

		/* FullCalendar re-applies its own dark "primary" button classes internally
		   whenever the active view changes, undoing the one-time btn-default class
		   swap the Calendar class does on mount — style FullCalendar's own class
		   names directly so it can't drift back to the unstyled dark look. */
		.ssw-doc-col .fc-button {
			background: var(--control-bg, #f8fafc) !important;
			border: 1px solid var(--border-color, #d1d8dd) !important;
			color: var(--text-color, #1e293b) !important;
			box-shadow: none !important;
			text-transform: capitalize;
			padding: 6px 14px !important;
		}
		.ssw-doc-col .fc-button:hover { background: var(--control-bg-hover, #eef1f5) !important; }
		.ssw-doc-col .fc-button-primary:not(:disabled).fc-button-active,
		.ssw-doc-col .fc-button-primary:not(:disabled):active {
			background: var(--primary-color, #2490ef) !important;
			border-color: var(--primary-color, #2490ef) !important;
			color: #fff !important;
		}
		.ssw-doc-col .fc-button:focus, .ssw-doc-col .fc-button-primary:focus { box-shadow: none !important; }
		.ssw-doc-col .fc-toolbar-title { font-size: 15px !important; }
		.ssw-empty-state { text-align: center; padding: 60px 20px; color: var(--text-muted, #64748b); }
		.ssw-cal-legend {
			display: flex; gap: 16px; flex-wrap: wrap; padding: 18px 6px 6px; font-size: 11px;
			color: var(--text-muted, #64748b);
		}
		.ssw-legend-dot { display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 5px; vertical-align: middle; }
	`);

	var state = { practitioner: null, calendar: null };

	if (frappe.route_options && frappe.route_options.practitioner) {
		state.practitioner = frappe.route_options.practitioner;
		frappe.route_options = null;
	}

	$(page.body).html(
		'<div class="ssw-page-wrap">' +
			'<div class="ssw-practitioner-filter"></div>' +
			'<div class="ssw-doc-col"><div class="ssw-doc-col-header"></div><div class="ssw-doc-col-body"></div></div>' +
			'<div class="ssw-cal-legend">' +
			['Open', 'Confirmed', 'Checked In', 'Checked Out', 'Closed', 'No Show'].map(function (s) {
				return '<span><span class="ssw-legend-dot" style="background:' + ssw_status_color(s) + ';"></span>' + s + '</span>';
			}).join('') +
			'</div>' +
		'</div>'
	);

	// Built straight into the page body (page.add_field's toolbar area wasn't
	// rendering visibly here) so the Doctor filter is always in view. Narrowed
	// to Doctor/Both so Therapists (who don't use this grid) don't clutter it.
	var practitioner_field = frappe.ui.form.make_control({
		parent: $(page.body).find('.ssw-practitioner-filter'),
		df: {
			fieldtype: 'Link', options: 'Healthcare Practitioner', label: 'Doctor', fieldname: 'practitioner',
			get_query: function () { return { filters: { ssw_practitioner_type: ['in', ['Doctor', 'Both']] } }; },
			// A Link control's value is set via its awesomplete dropdown, which doesn't
			// fire a native DOM "change" event — df.onchange is the callback Frappe's
			// own Control class actually invokes on set_value().
			onchange: function () {
				state.practitioner = practitioner_field.get_value();
				load_calendar(page, state);
			}
		},
		render_input: true
	});

	frappe.require('calendar.bundle.js', function () {
		if (state.practitioner) {
			practitioner_field.set_value(state.practitioner);
		} else {
			// Default to the first doctor so the page always shows one live
			// calendar on load instead of an empty "pick a doctor" state.
			frappe.db.get_list('Healthcare Practitioner', {
				filters: { ssw_practitioner_type: ['in', ['Doctor', 'Both']] },
				fields: ['name'],
				order_by: 'practitioner_name asc',
				limit: 1
			}).then(function (rows) {
				if (rows.length) practitioner_field.set_value(rows[0].name);
			});
		}
	});
};

function ssw_status_color(status) {
	var colors = {
		"Open": "#2490ef", "Scheduled": "#2490ef", "Confirmed": "#7c3aed",
		"Checked In": "#16a34a", "Checked Out": "#0d9488", "Closed": "#64748b",
		"Cancelled": "#dc2626", "No Show": "#d97706"
	};
	return colors[status] || "#2490ef";
}

function load_calendar(page, state) {
	if (!state.practitioner) return;

	frappe.db.get_value('Healthcare Practitioner', state.practitioner, 'practitioner_name').then(function (r) {
		var practitioner_name = (r.message && r.message.practitioner_name) || state.practitioner;
		var $col = $(page.body).find('.ssw-doc-col');
		$col.find('.ssw-doc-col-header')
			.text(practitioner_name)
			.off('click')
			.on('click', function () { frappe.set_route('Form', 'Healthcare Practitioner', state.practitioner); });

		if (state.calendar) {
			// same instance can be reused across doctor switches — just refetch
			state.calendar.refresh();
			return;
		}

		state.calendar = new frappe.views.Calendar({
			doctype: 'Patient Appointment',
			parent: $col.find('.ssw-doc-col-body'),
			page: page,
			fields: ['patient', 'practitioner', 'status', 'duration'],
			field_map: {
				id: 'name',
				start: 'start',
				end: 'end',
				title: 'title',
				allDay: 'allDay',
				eventColor: 'color'
			},
			get_events_method: 'ssw_wellness.ssw_wellness.setup.get_appointment_calendar_events',
			list_view: {
				filter_area: { get: function () { return [['Patient Appointment', 'practitioner', '=', state.practitioner]]; } }
			},
			options: {
				initialView: 'timeGridDay',
				height: 700,
				expandRows: true,
				slotMinTime: '08:00:00',
				slotMaxTime: '18:00:00',
				nowIndicator: true,
				allDaySlot: false, // no appointments are ever all-day; the row was just empty clutter
				headerToolbar: {
					left: 'prev,next today',
					center: 'title',
					right: 'dayGridMonth,timeGridWeek,timeGridDay'
				}
			}
		});
	});
}
