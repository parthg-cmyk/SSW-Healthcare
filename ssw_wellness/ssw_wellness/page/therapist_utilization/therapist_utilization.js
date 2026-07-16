/* ============================================================
   SSW Wellness — Therapist Utilization & Capacity Dashboard
   ============================================================ */

frappe.pages['therapist_utilization'].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Therapist Utilization & Capacity',
		single_column: true
	});

	// ── Inject CSS ─────────────────────────────────────────────
	frappe.dom.set_style(`
		.ssw-util-container { padding: 20px 4px; }

		/* KPI row */
		.ssw-kpi-row {
			display: grid;
			grid-template-columns: repeat(4, 1fr);
			gap: 16px;
			margin-bottom: 20px;
		}
		.ssw-kpi-card {
			background: var(--card-bg, #fff);
			border-radius: 12px;
			padding: 20px 22px;
			box-shadow: 0 2px 8px rgba(0,0,0,0.07);
			border-left: 4px solid var(--kpi-color, #5e64ff);
			transition: transform 0.18s, box-shadow 0.18s;
		}
		.ssw-kpi-card:hover { transform: translateY(-3px); box-shadow: 0 6px 18px rgba(0,0,0,0.11); }
		.ssw-kpi-icon { font-size: 22px; margin-bottom: 10px; }
		.ssw-kpi-value {
			font-size: 2rem;
			font-weight: 700;
			line-height: 1;
			color: var(--kpi-color, #5e64ff);
		}
		.ssw-kpi-label {
			font-size: 0.72rem;
			color: var(--text-muted, #6c757d);
			margin-top: 6px;
			text-transform: uppercase;
			letter-spacing: 0.06em;
			font-weight: 600;
		}
		.ssw-kpi-sub {
			font-size: 0.8rem;
			color: var(--text-muted, #6c757d);
			margin-top: 8px;
		}

		/* Chart cards */
		.ssw-charts-row {
			display: grid;
			grid-template-columns: 3fr 2fr;
			gap: 16px;
			margin-bottom: 16px;
		}
		.ssw-card {
			position: relative;
			background: var(--card-bg, #fff);
			border-radius: 12px;
			padding: 20px 22px;
			box-shadow: 0 2px 8px rgba(0,0,0,0.07);
			margin-bottom: 16px;
			overflow: hidden;
		}
		.ssw-card canvas, .ssw-card svg { max-width: 100%; }
		.ssw-card-hdr {
			display: flex;
			align-items: center;
			justify-content: space-between;
			margin-bottom: 14px;
			padding-bottom: 12px;
			border-bottom: 1px solid var(--border-color, #e2e8f0);
		}
		.ssw-card-title {
			font-size: 0.85rem;
			font-weight: 700;
			color: var(--heading-color, #1e293b);
			text-transform: uppercase;
			letter-spacing: 0.04em;
		}
		.ssw-badge {
			font-size: 0.72rem;
			padding: 3px 8px;
			border-radius: 20px;
			background: var(--control-bg, #f1f5f9);
			color: var(--text-muted, #6c757d);
			font-weight: 600;
		}

		/* Capacity table */
		.ssw-table { width: 100%; border-collapse: collapse; }
		.ssw-table thead th {
			background: var(--control-bg, #f8fafc);
			padding: 10px 14px;
			text-align: left;
			font-size: 0.72rem;
			text-transform: uppercase;
			letter-spacing: 0.05em;
			color: var(--text-muted, #6c757d);
			font-weight: 700;
			border-bottom: 2px solid var(--border-color, #e2e8f0);
		}
		.ssw-table tbody tr:hover { background: var(--control-bg, #f8fafc); }
		.ssw-table tbody td {
			padding: 11px 14px;
			border-bottom: 1px solid var(--border-color, #e2e8f0);
			font-size: 0.845rem;
			vertical-align: middle;
		}
		.ssw-avail-pill {
			display: inline-block;
			padding: 2px 9px;
			border-radius: 20px;
			font-size: 0.72rem;
			font-weight: 600;
		}
		.ssw-avail-full  { background: #dcfce7; color: #166534; }
		.ssw-avail-part  { background: #fef9c3; color: #854d0e; }
		.ssw-avail-call  { background: #dbeafe; color: #1e40af; }

		/* Utilization bar */
		.ssw-util-bar-wrap {
			display: flex;
			align-items: center;
			gap: 8px;
		}
		.ssw-util-bar {
			flex: 1;
			height: 7px;
			background: var(--border-color, #e2e8f0);
			border-radius: 4px;
			overflow: hidden;
		}
		.ssw-util-fill {
			height: 100%;
			border-radius: 4px;
			transition: width 0.9s cubic-bezier(.4,0,.2,1);
		}
		.ssw-util-pct { font-size: 0.78rem; font-weight: 700; min-width: 38px; color: var(--heading-color, #1e293b); }

		/* Skill chips */
		.ssw-skill-chip {
			display: inline-block;
			margin: 2px;
			padding: 2px 8px;
			border-radius: 10px;
			font-size: 0.68rem;
			font-weight: 600;
			background: #ede9fe;
			color: #5b21b6;
		}

		/* Empty / loading states */
		.ssw-empty {
			text-align: center;
			padding: 40px 20px;
			color: var(--text-muted, #6c757d);
			font-size: 0.9rem;
		}
		.ssw-loading {
			text-align: center;
			padding: 60px 20px;
			color: var(--text-muted, #6c757d);
		}

		@media (max-width: 900px) {
			.ssw-kpi-row { grid-template-columns: repeat(2, 1fr); }
			.ssw-charts-row { grid-template-columns: 1fr; }
		}
	`);

	// ── Toolbar filters ────────────────────────────────────────
	const today       = frappe.datetime.get_today();
	const month_start = today.slice(0, 8) + '01';

	page.add_field({ fieldname: 'from_date', label: __('From Date'), fieldtype: 'Date',
		default: month_start, change: () => load_data() });
	page.add_field({ fieldname: 'to_date',   label: __('To Date'),   fieldtype: 'Date',
		default: today,       change: () => load_data() });
	page.add_field({ fieldname: 'company',   label: __('Company'),   fieldtype: 'Link',
		options: 'Company',   change: () => load_data() });

	page.add_action_item(__('↻ Refresh'), () => load_data());

	// ── Page skeleton ──────────────────────────────────────────
	$(page.body).html(`
		<div class="ssw-util-container">
			<div id="ssw-kpi-row"     class="ssw-kpi-row"></div>
			<div class="ssw-charts-row">
				<div id="ssw-bar-card"   class="ssw-card"></div>
				<div id="ssw-pie-card"   class="ssw-card"></div>
			</div>
			<div id="ssw-line-card"   class="ssw-card"></div>
			<div id="ssw-table-card"  class="ssw-card"></div>
		</div>
	`);

	let _bar_chart = null, _pie_chart = null, _line_chart = null;

	// ── Data load ──────────────────────────────────────────────
	function load_data() {
		const from_date = page.fields_dict.from_date.get_value();
		const to_date   = page.fields_dict.to_date.get_value();
		const company   = page.fields_dict.company.get_value();
		if (!from_date || !to_date) return;

		$('#ssw-kpi-row').html(loading_html('Loading KPIs…'));
		$('#ssw-bar-card, #ssw-pie-card, #ssw-line-card, #ssw-table-card').html('');

		frappe.call({
			method: 'ssw_wellness.ssw_wellness.setup.get_therapist_capacity_data',
			args: { from_date, to_date, company: company || '' },
			callback(r) {
				if (r.message) render_all(r.message);
				else $('#ssw-kpi-row').html(empty_html('No session data found for the selected range.'));
			}
		});
	}

	// ── Master render ──────────────────────────────────────────
	function render_all(d) {
		render_kpis(d.meta, d.per_therapist);
		render_bar_chart(d.per_therapist);
		render_pie_chart(d.by_therapy_type);
		render_line_chart(d.daily_trend, d.meta.from_date, d.meta.to_date);
		render_table(d.per_therapist, d.work_days);
	}

	// ── KPI cards ──────────────────────────────────────────────
	function render_kpis(meta, therapists) {
		const avg_util = therapists.length
			? (therapists.reduce((s, t) => s + (t.utilization_pct || 0), 0) / therapists.length).toFixed(1)
			: 0;
		const util_color = avg_util >= 75 ? '#16a34a' : avg_util >= 50 ? '#d97706' : '#dc2626';

		const cards = [
			{ icon: '📋', value: meta.total_sessions,   label: 'Total Sessions',       color: '#5e64ff', sub: `${meta.from_date} → ${meta.to_date}` },
			{ icon: '👩‍⚕️', value: meta.active_therapists, label: 'Active Therapists',    color: '#0891b2', sub: 'With ≥1 session in range' },
			{ icon: '⏱️', value: meta.total_hours + ' h', label: 'Total Session Hours', color: '#7c3aed', sub: 'Across all therapists' },
			{ icon: '📊', value: avg_util + '%',         label: 'Avg Utilisation',       color: util_color, sub: 'vs. scheduled capacity' }
		];

		$('#ssw-kpi-row').html(cards.map(c => `
			<div class="ssw-kpi-card" style="--kpi-color:${c.color}">
				<div class="ssw-kpi-icon">${c.icon}</div>
				<div class="ssw-kpi-value">${c.value}</div>
				<div class="ssw-kpi-label">${c.label}</div>
				<div class="ssw-kpi-sub">${c.sub}</div>
			</div>
		`).join(''));
	}

	// ── Bar chart: Sessions per Therapist ──────────────────────
	function render_bar_chart(therapists) {
		const $card = $('#ssw-bar-card');
		if (!therapists || !therapists.length) {
			$card.html(card_html('Sessions by Therapist', empty_html('No sessions found')));
			return;
		}
		const labels = therapists.map(t => t.practitioner_name || t.practitioner);
		const values = therapists.map(t => t.total_sessions);
		const hours  = therapists.map(t => t.total_hours);

		$card.html(card_html('Sessions by Therapist',
			`<div id="ssw-bar-inner" style="width:100%;"></div>`,
			`${therapists.length} therapist${therapists.length > 1 ? 's' : ''}`
		));

		if (_bar_chart) { try { _bar_chart.destroy(); } catch(e) {} }
		// frappe.Chart measures the container's rendered width on init — creating it in
		// the same tick as the innerHTML assignment above can catch the container before
		// layout settles, producing a 0-width chart with clipped/missing x-axis labels.
		setTimeout(() => {
			_bar_chart = new frappe.Chart('#ssw-bar-inner', {
				data: {
					labels,
					datasets: [
						{ name: 'Sessions', values },
						{ name: 'Hours',    values: hours }
					]
				},
				type: 'bar',
				height: 240,
				colors: ['#5e64ff', '#7c3aed'],
				axisOptions: { xIsSeries: false },
				barOptions: { spaceRatio: 0.5 },
				tooltipOptions: { formatTooltipX: d => d, formatTooltipY: d => d }
			});
		}, 0);
	}

	// ── Pie chart: Sessions by Therapy Type ────────────────────
	function render_pie_chart(by_type) {
		const $card = $('#ssw-pie-card');
		if (!by_type || !by_type.length) {
			$card.html(card_html('By Therapy Type', empty_html('No data')));
			return;
		}

		$card.html(card_html('By Therapy Type',
			`<div id="ssw-pie-inner"></div>`,
			`${by_type.length} types`
		));

		const COLORS = ['#5e64ff','#7c3aed','#0891b2','#059669','#d97706','#dc2626','#8b5cf6'];

		if (_pie_chart) { try { _pie_chart.destroy(); } catch(e) {} }
		setTimeout(() => {
			_pie_chart = new frappe.Chart('#ssw-pie-inner', {
				data: {
					labels: by_type.map(t => t.therapy_type),
					datasets: [{ values: by_type.map(t => t.total_sessions) }]
				},
				type: 'donut',
				height: 240,
				colors: COLORS.slice(0, by_type.length)
			});
		}, 0);
	}

	// ── Line chart: Daily session trend ────────────────────────
	function render_line_chart(trend, from_date, to_date) {
		const $card = $('#ssw-line-card');
		if (!trend || !trend.length) {
			$card.html(card_html('Daily Session Trend', empty_html('Not enough data for trend')));
			return;
		}

		$card.html(card_html('Daily Session Trend',
			`<div id="ssw-line-inner"></div>`,
			`${trend.length} days with sessions`
		));

		if (_line_chart) { try { _line_chart.destroy(); } catch(e) {} }
		setTimeout(() => {
			_line_chart = new frappe.Chart('#ssw-line-inner', {
				data: {
					labels: trend.map(t => t.date),
					datasets: [{ name: 'Sessions', values: trend.map(t => t.sessions), chartType: 'line' }]
				},
				type: 'axis-mixed',
				height: 200,
				colors: ['#0891b2'],
				lineOptions: { regionFill: 1, hideDots: 0, dotSize: 4 },
				axisOptions: { xIsSeries: true }
			});
		}, 0);
	}

	// ── Capacity detail table ──────────────────────────────────
	function render_table(therapists, work_days) {
		const $card = $('#ssw-table-card');

		if (!therapists || !therapists.length) {
			$card.html(card_html('Therapist Capacity Detail', empty_html('No therapist sessions in range')));
			return;
		}

		const rows = therapists.map(t => {
			const pct   = t.utilization_pct || 0;
			const fill_color = pct >= 80 ? '#16a34a' : pct >= 50 ? '#d97706' : '#dc2626';
			const pct_bar = `
				<div class="ssw-util-bar-wrap">
					<div class="ssw-util-bar">
						<div class="ssw-util-fill" style="width:${Math.min(pct,100)}%;background:${fill_color};"></div>
					</div>
					<span class="ssw-util-pct" style="color:${fill_color}">${pct}%</span>
				</div>`;

			const avail_class = t.ssw_therapist_availability === 'Full Time' ? 'ssw-avail-full'
				: t.ssw_therapist_availability === 'Part Time' ? 'ssw-avail-part' : 'ssw-avail-call';

			const skills = (t.ssw_skill_set || '').split(',').filter(Boolean)
				.map(s => `<span class="ssw-skill-chip">${s.trim()}</span>`).join('');

			const revenue_est = ((t.total_sessions || 0) * 1200).toLocaleString('en-IN');

			return `
				<tr>
					<td><strong style="cursor:pointer;color:#5e64ff;"
						onclick="frappe.set_route('Form','Healthcare Practitioner','${t.practitioner}')"
					>${t.practitioner_name || t.practitioner}</strong></td>
					<td><span class="ssw-avail-pill ${avail_class}">${t.ssw_therapist_availability || '—'}</span></td>
					<td style="text-align:center;font-weight:700;">${t.total_sessions}</td>
					<td style="text-align:center;">${t.total_hours} h</td>
					<td style="text-align:center;">${t.capacity_hours || 0} h</td>
					<td style="min-width:160px;">${pct_bar}</td>
					<td>₹${revenue_est}</td>
					<td>${skills || '<span style="color:var(--text-muted)">—</span>'}</td>
				</tr>`;
		}).join('');

		const thead = `
			<thead>
				<tr>
					<th>Therapist</th>
					<th>Availability</th>
					<th>Sessions</th>
					<th>Actual hrs</th>
					<th>Capacity (${work_days} d)</th>
					<th>Utilisation</th>
					<th>Est. Revenue</th>
					<th>Skills</th>
				</tr>
			</thead>`;

		$card.html(card_html('Therapist Capacity Detail',
			`<div style="overflow-x:auto;"><table class="ssw-table">${thead}<tbody>${rows}</tbody></table></div>`,
			`${therapists.length} therapist${therapists.length > 1 ? 's' : ''} · ${work_days} work days`
		));
	}

	// ── Helpers ────────────────────────────────────────────────
	function card_html(title, body, badge) {
		return `
			<div class="ssw-card-hdr">
				<span class="ssw-card-title">${__(title)}</span>
				${badge ? `<span class="ssw-badge">${badge}</span>` : ''}
			</div>
			${body}`;
	}

	function loading_html(msg) {
		return `<div class="ssw-loading"><div class="spinner-border" role="status"></div><br>${__(msg)}</div>`;
	}

	function empty_html(msg) {
		return `<div class="ssw-empty">🔍 ${__(msg)}</div>`;
	}

	// ── Initial load ───────────────────────────────────────────
	load_data();
};

frappe.pages['therapist_utilization'].on_page_show = function (wrapper) {
	// re-render when navigating back to the page
};
