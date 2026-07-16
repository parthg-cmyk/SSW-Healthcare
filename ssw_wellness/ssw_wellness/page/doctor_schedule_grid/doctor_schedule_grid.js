/* ============================================================
   SSW Wellness — Doctor Schedule Grid
   One real Frappe Calendar (FullCalendar) per doctor, side by side, all
   locked to the same day and navigated together — built for front office to
   see every doctor's availability at a glance and click an open slot to book.
   ============================================================ */

frappe.pages['doctor_schedule_grid'].on_page_load = function (wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Doctor Schedule Grid',
		single_column: true
	});

	frappe.dom.set_style(`
		.ssw-doc-columns { display: flex; gap: 14px; flex-wrap: wrap; margin-top: 12px; align-items: flex-start; }
		.ssw-doc-col {
			flex: 1 1 360px; min-width: 340px; max-width: 480px;
			border: 1px solid var(--border-color, #e2e8f0); border-radius: 10px;
			background: var(--card-bg, #fff); box-shadow: 0 1px 3px rgba(0,0,0,0.05);
			overflow: hidden;
		}
		.ssw-doc-col-header {
			padding: 10px 14px; font-weight: 700; font-size: 14px;
			background: var(--control-bg, #f8fafc); border-bottom: 1px solid var(--border-color, #e2e8f0);
			cursor: pointer; color: var(--heading-color, #1e293b);
		}
		.ssw-doc-col-header:hover { color: var(--text-color, #0d9488); }
		.ssw-doc-col .fc-toolbar.fc-header-toolbar { margin: 8px 10px !important; }
		.ssw-doc-col .fc-event { font-size: 11px; }
		.ssw-doc-col .footnote-area { display: none; } /* "select/drag to create" hint + Hide Weekends button — repeated 4x otherwise, pure clutter here */
		.ssw-empty-state { text-align: center; padding: 60px 20px; color: var(--text-muted, #64748b); }
		.ssw-cal-legend {
			display: flex; gap: 14px; flex-wrap: wrap; padding: 12px 4px 0; font-size: 11px;
			color: var(--text-muted, #64748b);
		}
		.ssw-legend-dot { display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 5px; vertical-align: middle; }
	`);

	var state = { company: null, practitioner: null, calendars: [] };

	page.add_field({
		fieldname: 'company', label: 'Center / Company (optional)', fieldtype: 'Link', options: 'Company',
		change: function () {
			state.company = page.fields_dict.company.get_value();
			load_columns(page, state);
		}
	});

	// Narrowed to Doctor/Both so Therapists (who don't use this grid) don't clutter it.
	page.add_field({
		fieldname: 'practitioner', label: 'Doctor (optional — leave blank to see everyone)',
		fieldtype: 'Link', options: 'Healthcare Practitioner',
		get_query: function () {
			return { filters: { ssw_practitioner_type: ['in', ['Doctor', 'Both']] } };
		},
		change: function () {
			state.practitioner = page.fields_dict.practitioner.get_value();
			load_columns(page, state);
		}
	});

	// A doctor can jump straight here from their own Practitioner form via a
	// "View Schedule Grid" button, which sets frappe.route_options.practitioner.
	if (frappe.route_options && frappe.route_options.practitioner) {
		state.practitioner = frappe.route_options.practitioner;
		page.fields_dict.practitioner.set_value(state.practitioner);
		frappe.route_options = null;
	}

	$(page.body).html(
		'<div class="ssw-doc-columns"></div>' +
		'<div class="ssw-cal-legend">' +
		['Open', 'Confirmed', 'Checked In', 'Checked Out', 'Closed', 'No Show'].map(function (s) {
			return '<span><span class="ssw-legend-dot" style="background:' + ssw_status_color(s) + ';"></span>' + s + '</span>';
		}).join('') +
		'</div>'
	);

	frappe.require('calendar.bundle.js', function () {
		load_columns(page, state);
	});

	$(window).on('resize.ssw_doctor_grid', frappe.utils.debounce(function () {
		update_calendar_heights(page, state);
	}, 200));
};

function ssw_available_height(page) {
	// Fill the rest of the browser viewport below the columns instead of a fixed
	// height that leaves dead space on tall screens.
	var $columns = $(page.body).find('.ssw-doc-columns');
	var top = $columns.length ? $columns.offset().top : 300;
	return Math.max(480, $(window).height() - top - 60);
}

function update_calendar_heights(page, state) {
	var h = ssw_available_height(page);
	(state.calendars || []).forEach(function (cal) {
		if (cal.fullCalendar) cal.fullCalendar.setOption('height', h);
	});
}

function ssw_status_color(status) {
	var colors = {
		"Open": "#2490ef", "Scheduled": "#2490ef", "Confirmed": "#7c3aed",
		"Checked In": "#16a34a", "Checked Out": "#0d9488", "Closed": "#64748b",
		"Cancelled": "#dc2626", "No Show": "#d97706"
	};
	return colors[status] || "#2490ef";
}

function load_columns(page, state) {
	if (!frappe.views.Calendar) return; // calendar bundle not ready yet, initial call below will run it

	var $columns = $(page.body).find('.ssw-doc-columns');
	$columns.html('<div class="ssw-empty-state">Loading doctors…</div>');
	state.calendars = [];

	frappe.call({
		method: 'ssw_wellness.ssw_wellness.setup.get_grid_data',
		args: { date: frappe.datetime.get_today(), company: state.company || null, practitioner: state.practitioner || null },
		callback: function (r) {
			var doctors = (r.message && r.message.doctors) || [];
			render_columns(page, state, doctors);
		}
	});
}

function render_columns(page, state, doctors) {
	var $columns = $(page.body).find('.ssw-doc-columns');

	if (!doctors.length) {
		$columns.html('<div class="ssw-empty-state">No Practitioners (Doctors) found' + (state.company ? ' for this center' : '') + '.</div>');
		return;
	}

	$columns.empty();
	var col_height = ssw_available_height(page);

	doctors.forEach(function (doc, i) {
		var $col = $(
			'<div class="ssw-doc-col">' +
				'<div class="ssw-doc-col-header">' + frappe.utils.escape_html(doc.practitioner_name) + '</div>' +
				'<div class="ssw-doc-col-body"></div>' +
			'</div>'
		).appendTo($columns);

		$col.find('.ssw-doc-col-header').on('click', function () {
			frappe.set_route('Form', 'Healthcare Practitioner', doc.name);
		});

		var is_leader = i === 0; // only the first column shows nav controls; the rest follow it
		var cal = new frappe.views.Calendar({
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
			// Each column is already scoped to one doctor — the filter just needs
			// to say which one, ignoring the page-level Company/Doctor filters.
			list_view: {
				filter_area: { get: function () { return [['Patient Appointment', 'practitioner', '=', doc.name]]; } }
			},
			options: {
				initialView: 'timeGridDay',
				height: col_height,
				expandRows: true, // stretch the clinic-hours grid to fill `height` exactly —
				// combined with a fixed slotMinTime/slotMaxTime below, every column shows the
				// whole business day with no internal scrollbar, so they can't drift out of sync
				slotMinTime: '08:00:00',
				slotMaxTime: '18:00:00',
				nowIndicator: true,
				allDaySlot: false, // no appointments are ever all-day; the row was just empty clutter
				// Followers keep a title-only toolbar (no buttons) rather than none at all —
				// same vertical height as the leader's, so the day-header/time rows line up
				// across every column instead of the leader's nav bar pushing its grid down.
				headerToolbar: is_leader
					? { left: 'prev,next today', center: 'title', right: '' }
					: { left: '', center: 'title', right: '' },
				datesSet: is_leader
					? function (info) {
						// keep every other doctor's column on the same day as this one
						state.calendars.forEach(function (other, idx) {
							if (idx !== 0 && other.fullCalendar) other.fullCalendar.gotoDate(info.start);
						});
					}
					: undefined
			}
		});

		state.calendars.push(cal);
	});
}
