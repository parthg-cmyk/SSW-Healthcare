import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


# ============================================================================
# SECTION 0 — INFRASTRUCTURE (schema/config, never wiped): custom fields,
# custom doctypes, roles, companies/warehouses, bench-environment fixes.
# ============================================================================

def fix_contact_billing_field():
    """Bench-environment fix: installed ERPNext (16.28) queries Contact.is_billing_contact
    in get_default_contact(), but the installed Frappe (16.27) Contact doctype predates that
    field. Without it, every Sales Invoice/Purchase Order insert crashes in set_missing_values().
    Adding it as a custom field is additive/non-destructive and unblocks core billing."""
    if not frappe.db.exists("Custom Field", "Contact-is_billing_contact"):
        create_custom_fields({
            "Contact": [
                {
                    "fieldname": "is_billing_contact",
                    "label": "Is Billing Contact",
                    "fieldtype": "Check",
                    "default": "0",
                    "insert_after": "is_primary_contact"
                }
            ]
        }, update=True)
        print("Custom field Contact.is_billing_contact added (ERPNext/Frappe version-skew fix).")


def create_ssw_custom_fields():
    """Custom fields added only where Healthcare has no equivalent standard field.
    (blood_group/allergies/medical_history/gender all use Healthcare's own standard
    fields — no duplicates here; see remove_duplicate_custom_fields for the ones
    that were removed.)"""
    custom_fields = {
        "Patient": [
            {
                "fieldname": "company",
                "label": "Center / Company",
                "fieldtype": "Link",
                "options": "Company",
                "insert_after": "naming_series"
            },
            {
                "fieldname": "tariff_type",
                "label": "Tariff Type",
                "fieldtype": "Select",
                "options": "National\nInternational",
                "insert_after": "company"
            },
            {
                "fieldname": "patient_category",
                "label": "Patient Category",
                "fieldtype": "Link",
                "options": "Patient Category",
                "insert_after": "tariff_type"
            },
            {
                "fieldname": "ssw_admission_type",
                "label": "Admission Type",
                "fieldtype": "Select",
                "options": "OPD\nIPD",
                "insert_after": "patient_category"
            }
        ],
        "Healthcare Practitioner": [
            {
                "fieldname": "ssw_practitioner_type",
                "label": "SSW Practitioner Type",
                "fieldtype": "Select",
                "options": "Doctor\nTherapist\nBoth",
                "insert_after": "practitioner_type"
            },
            {
                "fieldname": "incentive_rate",
                "label": "Incentive Rate (%)",
                "fieldtype": "Percent",
                "insert_after": "ssw_practitioner_type"
            },
            {
                "fieldname": "ssw_skill_set",
                "label": "Skill Set",
                "fieldtype": "Small Text",
                "description": "Comma-separated skill tags e.g. Basic Massage, Panchakarma Specialist",
                "insert_after": "incentive_rate"
            },
            {
                "fieldname": "ssw_therapist_availability",
                "label": "Availability",
                "fieldtype": "Select",
                "options": "Full Time\nPart Time\nOn Call",
                "insert_after": "ssw_skill_set"
            },
            {
                "fieldname": "ssw_skill_table",
                "label": "Skill Map",
                "fieldtype": "Table",
                "options": "SSW Therapist Skill Map",
                "description": "Structured skill mapping with proficiency levels.",
                "insert_after": "ssw_therapist_availability"
            }
        ],
        "Therapy Type": [
            {
                "fieldname": "gender_eligibility",
                "label": "Gender Eligibility",
                "fieldtype": "Select",
                "options": "Male\nFemale\nAll",
                "insert_after": "default_duration"
            },
            {
                "fieldname": "skill_required",
                "label": "Skill Required",
                "fieldtype": "Data",
                "insert_after": "gender_eligibility"
            },
            {
                "fieldname": "rate_national",
                "label": "National Rate (Rs)",
                "fieldtype": "Currency",
                "insert_after": "skill_required"
            },
            {
                "fieldname": "rate_international",
                "label": "International Rate (Rs)",
                "fieldtype": "Currency",
                "insert_after": "rate_national"
            },
            {
                "fieldname": "max_daily_sessions",
                "label": "Max Daily Sessions",
                "fieldtype": "Int",
                "insert_after": "rate_international"
            },
            {
                "fieldname": "preparation_notes",
                "label": "Preparation Notes",
                "fieldtype": "Text",
                "insert_after": "max_daily_sessions"
            }
        ],
        "Therapy Session": [
            {
                "fieldname": "ssw_assigned_therapist",
                "label": "Assigned Therapist",
                "fieldtype": "Link",
                "options": "Healthcare Practitioner",
                "description": "Actual therapist for this session (may differ from plan prescriber).",
                "insert_after": "practitioner"
            },
            {
                "fieldname": "ssw_session_notes",
                "label": "Session Notes",
                "fieldtype": "Small Text",
                "insert_after": "ssw_assigned_therapist"
            },
            {
                "fieldname": "ssw_patient_feedback",
                "label": "Patient Feedback",
                "fieldtype": "Small Text",
                "insert_after": "ssw_session_notes"
            }
        ],
        "Healthcare Service Unit": [
            {
                "fieldname": "ssw_cost_per_day",
                "label": "Cost Per Day (Rs)",
                "fieldtype": "Currency",
                "insert_after": "service_unit_type",
                "description": "Bed/Room daily tariff used for IPD stay billing."
            }
        ],
        "Clinical Note": [
            {"fieldname": "company", "label": "Company", "fieldtype": "Link", "options": "Company", "insert_after": "practitioner"},
            {"fieldname": "ssw_follow_up_date", "label": "Follow-up Date", "fieldtype": "Date", "insert_after": "company"},
            {"fieldname": "ssw_is_confidential", "label": "Confidential", "fieldtype": "Check", "default": "0", "insert_after": "ssw_follow_up_date"}
        ]
    }
    create_custom_fields(custom_fields, update=True)
    print("Custom fields created successfully!")


def remove_duplicate_custom_fields():
    """One-time cleanup: earlier custom fields duplicated standard Healthcare fields
    (Patient already has blood_group/allergies/medical_history; Healthcare Practitioner
    already has gender). Drop the duplicate custom fields/columns."""
    stale = ["Patient-ssw_blood_group", "Patient-ssw_known_allergies", "Patient-ssw_chronic_conditions",
             "Healthcare Practitioner-ssw_gender"]
    removed_any = False
    for name in stale:
        if frappe.db.exists("Custom Field", name):
            frappe.delete_doc("Custom Field", name, ignore_permissions=True)
            removed_any = True
    if removed_any:
        frappe.clear_cache(doctype="Patient")
        frappe.clear_cache(doctype="Healthcare Practitioner")


def remove_ssw_clinical_note_doctype():
    """One-time cleanup: Healthcare already ships a standard 'Clinical Note' doctype.
    The custom 'SSW Clinical Note' duplicated it and has been retired in favour of it."""
    if frappe.db.exists("DocType", "SSW Clinical Note"):
        for name in frappe.get_all("SSW Clinical Note", pluck="name"):
            frappe.delete_doc("SSW Clinical Note", name, ignore_permissions=True, force=True)
        frappe.delete_doc("DocType", "SSW Clinical Note", ignore_permissions=True, force=True)
        print("Removed duplicate doctype 'SSW Clinical Note' (using standard Clinical Note instead).")


def create_therapist_skill_doctype():
    """SSW Therapist Skill master + SSW Therapist Skill Map child table (schema only)."""
    if not frappe.db.exists("DocType", "SSW Therapist Skill"):
        frappe.get_doc({
            "doctype": "DocType", "name": "SSW Therapist Skill", "module": "Ssw Wellness", "custom": 1,
            "autoname": "field:skill_name",
            "fields": [
                {"fieldname": "skill_name", "label": "Skill Name", "fieldtype": "Data", "reqd": 1, "unique": 1},
                {"fieldname": "skill_category", "label": "Skill Category", "fieldtype": "Select", "options": "Basic\nSpecialist\nSenior"},
                {"fieldname": "description", "label": "Description", "fieldtype": "Small Text"}
            ],
            "permissions": [
                {"role": "System Manager", "read": 1, "write": 1, "create": 1, "delete": 1},
                {"role": "Center Manager", "read": 1, "write": 1, "create": 1},
                {"role": "Front Office", "read": 1}
            ]
        }).insert(ignore_permissions=True)
        print("DocType SSW Therapist Skill created.")

    if not frappe.db.exists("DocType", "SSW Therapist Skill Map"):
        frappe.get_doc({
            "doctype": "DocType", "name": "SSW Therapist Skill Map", "module": "Ssw Wellness", "custom": 1, "istable": 1,
            "fields": [
                {"fieldname": "skill", "label": "Skill", "fieldtype": "Link", "options": "SSW Therapist Skill", "reqd": 1, "in_list_view": 1},
                {"fieldname": "proficiency", "label": "Proficiency", "fieldtype": "Select", "options": "Beginner\nIntermediate\nExpert", "in_list_view": 1}
            ],
            "permissions": []
        }).insert(ignore_permissions=True)
        print("DocType SSW Therapist Skill Map (child table) created.")


def create_treatment_master_doctype():
    """SSW Treatment Master — pricing/eligibility catalog per therapy type (schema only)."""
    if not frappe.db.exists("DocType", "SSW Treatment Master"):
        frappe.get_doc({
            "doctype": "DocType", "name": "SSW Treatment Master", "module": "Ssw Wellness", "custom": 1,
            "autoname": "field:treatment_name",
            "fields": [
                {"fieldname": "treatment_name", "label": "Treatment Name", "fieldtype": "Data", "reqd": 1, "unique": 1},
                {"fieldname": "therapy_type", "label": "Therapy Type", "fieldtype": "Link", "options": "Therapy Type", "reqd": 1, "in_list_view": 1},
                {"fieldname": "col_break_1", "fieldtype": "Column Break"},
                {"fieldname": "gender_eligibility", "label": "Gender Eligibility", "fieldtype": "Select", "options": "All\nMale\nFemale", "default": "All", "in_list_view": 1},
                {"fieldname": "min_skill_required", "label": "Min Skill Required", "fieldtype": "Link", "options": "SSW Therapist Skill"},
                {"fieldname": "section_pricing", "label": "Pricing", "fieldtype": "Section Break"},
                {"fieldname": "national_rate", "label": "National Rate (Rs)", "fieldtype": "Currency"},
                {"fieldname": "international_rate", "label": "International Rate (Rs)", "fieldtype": "Currency"},
                {"fieldname": "col_break_2", "fieldtype": "Column Break"},
                {"fieldname": "staff_rate", "label": "Staff Rate (Rs)", "fieldtype": "Currency"},
                {"fieldname": "partner_rate", "label": "Partner Rate (Rs)", "fieldtype": "Currency"},
                {"fieldname": "section_scheduling", "label": "Scheduling Constraints", "fieldtype": "Section Break"},
                {"fieldname": "default_duration_minutes", "label": "Default Duration (mins)", "fieldtype": "Int"},
                {"fieldname": "max_daily_slots", "label": "Max Daily Slots", "fieldtype": "Int"},
                {"fieldname": "col_break_3", "fieldtype": "Column Break"},
                {"fieldname": "preparation_time_minutes", "label": "Preparation Time (mins)", "fieldtype": "Int", "default": "10"},
                {"fieldname": "cooldown_time_minutes", "label": "Cooldown Time (mins)", "fieldtype": "Int", "default": "5"},
                {"fieldname": "section_notes", "label": "Notes", "fieldtype": "Section Break"},
                {"fieldname": "preparation_instructions", "label": "Preparation Instructions", "fieldtype": "Text"},
                {"fieldname": "contraindications", "label": "Contraindications", "fieldtype": "Text"}
            ],
            "permissions": [
                {"role": "System Manager", "read": 1, "write": 1, "create": 1, "delete": 1},
                {"role": "Center Manager", "read": 1, "write": 1, "create": 1},
                {"role": "Doctor", "read": 1},
                {"role": "Front Office", "read": 1}
            ]
        }).insert(ignore_permissions=True)
        print("DocType SSW Treatment Master created.")


def create_roles_and_profiles():
    roles = ["Front Office", "Doctor", "Therapist", "Pharmacist", "Diet", "Housekeeping", "Facility", "Center Manager", "Group Admin"]
    for role in roles:
        if not frappe.db.exists("Role", role):
            frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert(ignore_permissions=True)
        if not frappe.db.exists("Role Profile", role):
            frappe.get_doc({"doctype": "Role Profile", "role_profile": role, "roles": [{"role": role}]}).insert(ignore_permissions=True)


def create_companies_and_warehouses():
    companies_info = [
        {"name": "SSW Clinic Delhi", "abbr": "SCD"},
        {"name": "SSW Clinic Mumbai", "abbr": "SCM"},
        {"name": "SSW Clinic Bangalore", "abbr": "SCB"}
    ]
    for c in companies_info:
        if not frappe.db.exists("Company", c["name"]):
            frappe.get_doc({
                "doctype": "Company", "company_name": c["name"], "abbr": c["abbr"],
                "default_currency": "INR", "country": "India",
                "create_chart_of_accounts_based_on": "Standard Template"
            }).insert(ignore_permissions=True)
        for wh_name in ["Pharmacy", "Internal Store"]:
            wh_id = f"{wh_name} - {c['abbr']}"
            if not frappe.db.exists("Warehouse", wh_id):
                parent_wh = f"All Warehouses - {c['abbr']}"
                if not frappe.db.exists("Warehouse", parent_wh):
                    parent_wh = None
                frappe.get_doc({
                    "doctype": "Warehouse", "warehouse_name": wh_name, "company": c["name"],
                    "parent_warehouse": parent_wh, "is_group": 0
                }).insert(ignore_permissions=True)


def create_custom_pages():
    if not frappe.db.exists("Page", "doctor_schedule_grid"):
        frappe.get_doc({
            "doctype": "Page", "name": "doctor_schedule_grid", "page_name": "doctor_schedule_grid",
            "title": "Doctor Schedule Grid", "module": "Ssw Wellness", "standard": "Yes",
            "roles": [{"role": "System Manager"}, {"role": "Front Office"}]
        }).insert(ignore_permissions=True)

    page_name = "therapist_utilization"
    if not frappe.db.exists("Page", page_name):
        # Page.autoname() truncates self.name to 20 chars whenever frappe.flags.in_import
        # is falsy (frappe resets doc.name=None before calling autoname()), silently
        # renaming this 21-char page. in_import preserves the explicit name we pass.
        frappe.flags.in_import = True
        try:
            frappe.get_doc({
                "doctype": "Page", "name": page_name, "page_name": page_name,
                "title": "Therapist Utilization Dashboard", "module": "Ssw Wellness", "standard": "Yes",
                "roles": [{"role": "System Manager"}, {"role": "Center Manager"}, {"role": "Doctor"}]
            }).insert(ignore_permissions=True)
        finally:
            frappe.flags.in_import = False


def create_appointment_followup_notification():
    notification_name = "Appointment Follow-up Notification"
    if not frappe.db.exists("Notification", notification_name):
        frappe.get_doc({
            "doctype": "Notification", "name": notification_name,
            "subject": "SSW Clinic: Appointment Follow-up for {{ doc.patient_name }}",
            "document_type": "Patient Appointment", "event": "Days After", "date_changed": "appointment_date",
            "days_in_advance": 1, "channel": "Email", "enabled": 1, "is_standard": 1, "module": "Ssw Wellness",
            "message": """Dear {{ doc.patient_name }},

We hope you had a comfortable visit at SSW Clinic on {{ doc.appointment_date }}.

This is a gentle follow-up regarding your consultation with {{ doc.practitioner_name }}. Please let us know if you need to schedule a follow-up session or have any queries regarding your wellness plan.

You can register or book another session online at: http://healthcare.local:8006/register

Best regards,
SSW Clinic Wellness Team""",
            "recipients": [{"receiver_by_document_field": "patient"}, {"receiver_by_role": "Center Manager"}]
        }).insert(ignore_permissions=True)


def create_inpatient_workflow():
    workflow_name = "Inpatient Admission and Discharge"
    if frappe.db.exists("Workflow", workflow_name):
        return
    for state_name in ["Admitted", "Discharge Requested", "Discharge Approved", "Discharged"]:
        if not frappe.db.exists("Workflow State", state_name):
            frappe.get_doc({
                "doctype": "Workflow State", "workflow_state_name": state_name,
                "style": "Success" if state_name in ["Admitted", "Discharged"] else "Warning"
            }).insert(ignore_permissions=True)
    for action_name in ["Request Discharge", "Approve Discharge", "Complete Discharge"]:
        if not frappe.db.exists("Workflow Action Master", action_name):
            frappe.get_doc({"doctype": "Workflow Action Master", "workflow_action_name": action_name}).insert(ignore_permissions=True)

    states = [
        {"state": "Admitted", "doc_status": "0", "allow_edit": "Doctor"},
        {"state": "Discharge Requested", "doc_status": "0", "allow_edit": "Doctor"},
        {"state": "Discharge Approved", "doc_status": "0", "allow_edit": "Accounts User"},
        {"state": "Discharged", "doc_status": "1", "allow_edit": "Front Office"}
    ]
    transitions = [
        {"state": "Admitted", "action": "Request Discharge", "next_state": "Discharge Requested", "allowed": "Doctor"},
        {"state": "Discharge Requested", "action": "Approve Discharge", "next_state": "Discharge Approved", "allowed": "Accounts User"},
        {"state": "Discharge Approved", "action": "Complete Discharge", "next_state": "Discharged", "allowed": "Front Office"}
    ]
    frappe.get_doc({
        "doctype": "Workflow", "workflow_name": workflow_name, "document_type": "Inpatient Record",
        "is_active": 1, "workflow_state_field": "workflow_state", "states": states, "transitions": transitions
    }).insert(ignore_permissions=True)
    print("Inpatient Admission and Discharge Workflow created.")


# ============================================================================
# SECTION 1 — WIPE: removes all demo/transactional records so a fresh, richer
# dataset can be seeded. Infrastructure (companies, warehouses, chart of
# accounts, roles, custom fields/doctypes, workflow) is left untouched.
# ============================================================================

def _cancel_and_delete(doctype, names):
    # Commit after every single record: frappe.db.rollback() (used below to recover
    # from a failed delete before retrying with force=True) rolls back the ENTIRE
    # uncommitted transaction, not just the current statement — without a per-record
    # commit, one failure silently un-deletes every record removed earlier in the loop.
    for name in names:
        try:
            doc = frappe.get_doc(doctype, name)
            if doc.meta.is_submittable and doc.docstatus == 1:
                doc.cancel()
                frappe.db.commit()
            doc.delete(ignore_permissions=True)
            frappe.db.commit()
        except Exception:
            frappe.db.rollback()
            try:
                frappe.delete_doc(doctype, name, ignore_permissions=True, force=True)
                frappe.db.commit()
            except Exception:
                frappe.db.rollback()
                # Last resort for records orphaned by an earlier interrupted run (e.g. a
                # submitted Therapy Session whose parent Therapy Plan no longer exists —
                # .cancel() always throws DoesNotExistError trying to load it, so neither
                # path above can ever succeed). Bypass the ORM entirely.
                try:
                    frappe.db.set_value(doctype, name, "docstatus", 2)
                    frappe.db.delete(doctype, {"name": name})
                    frappe.db.commit()
                except Exception:
                    frappe.db.rollback()
                    print(f"  Could not remove {doctype} {name}, skipping.")


def delete_patient_and_related_records(patient_name):
    """Delete a single Patient and everything hanging off it — appointments,
    encounters, assessments, clinical notes, therapy plans/sessions, inpatient
    records, invoices, its linked Customer, Contact, and (if one was created via
    the webform's default invite_user=1) its portal User account."""
    if not frappe.db.exists("Patient", patient_name):
        print(f"Patient '{patient_name}' does not exist, nothing to delete.")
        return

    patient_doc = frappe.get_doc("Patient", patient_name)
    customer = patient_doc.customer
    email = patient_doc.email

    for dt, field in [
        ("Sales Invoice", "patient"), ("Therapy Session", "patient"), ("Therapy Plan", "patient"),
        ("Inpatient Record", "patient"), ("Clinical Note", "patient"), ("Patient Assessment", "patient"),
        ("Patient Encounter", "patient"), ("Patient Appointment", "patient"),
    ]:
        names = frappe.get_all(dt, filters={field: patient_name}, pluck="name")
        if names:
            _cancel_and_delete(dt, names)
            print(f"  Cleared {len(names)} {dt} record(s) for {patient_name}.")

    contacts = frappe.get_all("Dynamic Link", filters={"link_doctype": "Patient", "link_name": patient_name, "parenttype": "Contact"}, pluck="parent")
    if contacts:
        _cancel_and_delete("Contact", contacts)

    _cancel_and_delete("Patient", [patient_name])

    if customer and frappe.db.exists("Customer", customer):
        _cancel_and_delete("Customer", [customer])

    if email and frappe.db.exists("User", email) and email not in ("Administrator", "Guest"):
        _cancel_and_delete("User", [email])

    print(f"Deleted patient '{patient_name}' and all related records.")


def wipe_demo_data():
    """Delete every demo/transactional record created by earlier runs, in
    dependency-safe order (leaves/children first), then hand off to a fresh,
    richer seed. Infrastructure — Company, Warehouse, Chart of Accounts, Role,
    custom fields/doctypes, Workflow, Healthcare Settings — is preserved."""
    print("Wiping existing demo data...")

    order = [
        "Sales Invoice", "Purchase Order", "Material Request", "Stock Entry",
        "POS Profile", "Opportunity", "Lead", "Campaign",
        "Inpatient Record", "Therapy Session", "Therapy Plan",
        "Patient Assessment", "Patient Encounter", "Clinical Note",
        "Patient Appointment", "Practitioner Schedule",
    ]
    for dt in order:
        names = frappe.get_all(dt, pluck="name")
        if names:
            _cancel_and_delete(dt, names)
            print(f"  Cleared {len(names)} {dt} record(s).")

    # Healthcare Practitioner / Patient (+ every Customer and, from earlier runs
    # where Patient.invite_user was left at its default of 1, the portal Website
    # Users those runs created — @gmail.local is the synthetic-data marker every
    # demo patient email has always used, real accounts never match it). Every
    # Customer on this site is patient- or test-derived, so wipe all of them —
    # stopping at only the ones currently linked from Patient missed stray
    # duplicates left behind by earlier runs (seen as "Name - 1", "Name - 2" on
    # the next reseed, since Frappe auto-suffixes a name collision).
    stray_users = frappe.get_all("User", filters={"email": ["like", "%@gmail.local"]}, pluck="name")
    if stray_users:
        _cancel_and_delete("User", stray_users)
        print(f"  Cleared {len(stray_users)} stray demo Website User(s).")
    _cancel_and_delete("Healthcare Practitioner", frappe.get_all("Healthcare Practitioner", pluck="name"))
    _cancel_and_delete("Patient", frappe.get_all("Patient", pluck="name"))
    _cancel_and_delete("Customer", frappe.get_all("Customer", pluck="name"))

    # Service units — beds/rooms first, then group roots
    leaves = frappe.get_all("Healthcare Service Unit", filters={"is_group": 0}, pluck="name")
    _cancel_and_delete("Healthcare Service Unit", leaves)
    roots = frappe.get_all("Healthcare Service Unit", filters={"is_group": 1}, pluck="name")
    _cancel_and_delete("Healthcare Service Unit", roots)

    # Our one custom department, NOT the ~23 standard Medical Department fixtures
    # the Healthcare app ships with (Cardiology, Urology, etc.) — those are
    # infrastructure, not demo data, and must not be wiped.
    if frappe.db.exists("Medical Department", "Panchakarma & Wellness"):
        _cancel_and_delete("Medical Department", ["Panchakarma & Wellness"])

    # Therapy Type / Medication auto-create a linked Item via their own after_insert
    # hook, which only ever fires on first insert. Since seed_healthcare_masters()/
    # seed_clinical_catalog() skip re-inserting a master that already exists, that
    # hook never re-fires — so if Item gets wiped but these masters don't, they're
    # left pointing at a deleted Item on the next reseed. Wipe them together.
    for dt in ["Supplier", "Item", "Medication", "Medication Class", "Diagnosis", "Complaint",
               "Patient Assessment Template", "Patient Assessment Parameter", "Clinical Note Type",
               "Appointment Type", "Therapy Type", "SSW Treatment Master",
               "SSW Therapist Skill", "Patient Category", "Therapy Plan Template"]:
        names = frappe.get_all(dt, pluck="name")
        if names:
            _cancel_and_delete(dt, names)
            print(f"  Cleared {len(names)} {dt} record(s).")

    frappe.db.commit()
    print("Wipe complete.")


# ============================================================================
# SECTION 2 — MASTERS & CATALOG DATA
# ============================================================================

def seed_patient_categories():
    """5 categories — this is a fixed business list from the requirement doc
    (Staff / FT Teacher / PT Teacher / Partner / Other), not an arbitrary count."""
    categories = [
        {"name": "Staff", "discount": 25.0},
        {"name": "FT Teacher", "discount": 20.0},
        {"name": "PT Teacher", "discount": 15.0},
        {"name": "Partner", "discount": 10.0},
        {"name": "Other", "discount": 0.0}
    ]
    for cat in categories:
        if not frappe.db.exists("Patient Category", cat["name"]):
            frappe.get_doc({"doctype": "Patient Category", "patient_category_name": cat["name"], "discount_percent": cat["discount"]}).insert(ignore_permissions=True)
    print(f"Seeded {len(categories)} Patient Category record(s).")


def seed_healthcare_masters():
    """Appointment Types (5, varied durations/booking modes), Therapy Types (7,
    the clinic's fixed Panchakarma catalog), Medical Department (1 new)."""
    if not frappe.db.exists("Medical Department", "Panchakarma & Wellness"):
        frappe.get_doc({"doctype": "Medical Department", "department": "Panchakarma & Wellness"}).insert(ignore_permissions=True)

    appointment_types = [
        {"name": "Consultation", "duration": 15, "for": "Practitioner"},
        {"name": "Follow-up", "duration": 10, "for": "Practitioner"},
        {"name": "Panchakarma Assessment", "duration": 30, "for": "Practitioner"},
        {"name": "Video Consultation", "duration": 20, "for": "Practitioner"},
        {"name": "Therapy Session Review", "duration": 15, "for": "Practitioner"}
    ]
    for at in appointment_types:
        if not frappe.db.exists("Appointment Type", at["name"]):
            frappe.get_doc({
                "doctype": "Appointment Type", "appointment_type": at["name"],
                "default_duration": at["duration"], "allow_booking_for": at["for"]
            }).insert(ignore_permissions=True)

    therapies = [
        {"name": "Abhyanga", "duration": 60, "gender": "All", "skill": "Basic Massage",
         "rate_national": 1200.0, "rate_international": 2000.0, "max_daily": 8,
         "prep": "Patient should avoid heavy meals 2 hours before the session. Warm oil to body temperature."},
        {"name": "Shirodhara", "duration": 45, "gender": "All", "skill": "Shirodhara Specialist",
         "rate_national": 1500.0, "rate_international": 2500.0, "max_daily": 6,
         "prep": "Patient must lie still. Protect eyes with cotton pads. Prepare medicated oil (Sesame base)."},
        {"name": "Virechana", "duration": 90, "gender": "Male", "skill": "Senior Therapist",
         "rate_national": 2000.0, "rate_international": 3500.0, "max_daily": 2,
         "prep": "Snehapana (oleation) required 3 days prior. Patient must be on light diet. Male patients only."},
        {"name": "Nasya", "duration": 30, "gender": "All", "skill": "Nasya Specialist",
         "rate_national": 800.0, "rate_international": 1400.0, "max_daily": 10,
         "prep": "Patient in semi-reclined position. Warm nasal oil to 37C. Avoid cold water for 1 hour post-session."},
        {"name": "Basti", "duration": 60, "gender": "All", "skill": "Panchakarma Specialist",
         "rate_national": 1800.0, "rate_international": 3000.0, "max_daily": 4,
         "prep": "Enema bag preparation required. Patient must have empty bowels. Keep patient warm post procedure."},
        {"name": "Udvartana", "duration": 45, "gender": "All", "skill": "Basic Massage",
         "rate_national": 900.0, "rate_international": 1600.0, "max_daily": 8,
         "prep": "Prepare herbal powder (Triphala + Mustard). Apply dry before session. Shower available post-session."},
        {"name": "Kati Basti", "duration": 45, "gender": "Male", "skill": "Senior Therapist",
         "rate_national": 1600.0, "rate_international": 2800.0, "max_daily": 4,
         "prep": "Prepare dough ring (urad flour). Warm medicated oil to 42C. Patient prone on massage table."}
    ]
    for t in therapies:
        if not frappe.db.exists("Therapy Type", t["name"]):
            frappe.get_doc({
                "doctype": "Therapy Type", "therapy_type": t["name"], "default_duration": t["duration"],
                "gender_eligibility": t["gender"], "skill_required": t["skill"], "is_billable": 1,
                "item_code": t["name"], "item_name": t["name"], "item_group": "Services", "rate": t["rate_national"],
                "rate_national": t["rate_national"], "rate_international": t["rate_international"],
                "max_daily_sessions": t["max_daily"], "preparation_notes": t["prep"]
            }).insert(ignore_permissions=True)
    print(f"Seeded {len(appointment_types)} Appointment Type(s), {len(therapies)} Therapy Type(s).")


def seed_service_units():
    """10 leaf service units (rooms + beds) spread across all 3 centers —
    Delhi and Mumbai get consult rooms, treatment rooms and beds; Bangalore
    (previously empty) now gets real coverage too."""
    for sut, appts, occ in [("Room", 1, 0), ("Bed", 0, 1)]:
        if not frappe.db.exists("Healthcare Service Unit Type", sut):
            frappe.get_doc({"doctype": "Healthcare Service Unit Type", "service_unit_type": sut,
                             "allow_appointments": appts, "inpatient_occupancy": occ}).insert(ignore_permissions=True)

    roots = {
        "SSW Clinic Delhi": "SCD", "SSW Clinic Mumbai": "SCM", "SSW Clinic Bangalore": "SCB"
    }
    for company, abbr in roots.items():
        root_name = f"All Healthcare Service Units - {abbr}"
        if not frappe.db.exists("Healthcare Service Unit", root_name):
            frappe.get_doc({"doctype": "Healthcare Service Unit", "healthcare_service_unit_name": "All Healthcare Service Units",
                             "is_group": 1, "company": company}).insert(ignore_permissions=True)

    units = [
        {"name": "Delhi Consultation Room 1", "company": "SSW Clinic Delhi", "abbr": "SCD", "type": "Room", "cost": 3000.0, "capacity": 1},
        {"name": "Delhi Consultation Room 2", "company": "SSW Clinic Delhi", "abbr": "SCD", "type": "Room", "cost": 3000.0, "capacity": 1},
        {"name": "Delhi Panchakarma Suite 1", "company": "SSW Clinic Delhi", "abbr": "SCD", "type": "Room", "cost": 4500.0, "capacity": 2},
        {"name": "Delhi IPD Bed 101", "company": "SSW Clinic Delhi", "abbr": "SCD", "type": "Bed", "cost": 1800.0, "capacity": 1},
        {"name": "Delhi IPD Bed 102", "company": "SSW Clinic Delhi", "abbr": "SCD", "type": "Bed", "cost": 1800.0, "capacity": 1},
        {"name": "Mumbai Consultation Room 1", "company": "SSW Clinic Mumbai", "abbr": "SCM", "type": "Room", "cost": 3200.0, "capacity": 1},
        {"name": "Mumbai Panchakarma Suite 1", "company": "SSW Clinic Mumbai", "abbr": "SCM", "type": "Room", "cost": 4800.0, "capacity": 2},
        {"name": "Mumbai IPD Bed 201", "company": "SSW Clinic Mumbai", "abbr": "SCM", "type": "Bed", "cost": 2000.0, "capacity": 1},
        {"name": "Bangalore Consultation Room 1", "company": "SSW Clinic Bangalore", "abbr": "SCB", "type": "Room", "cost": 2800.0, "capacity": 1},
        {"name": "Bangalore IPD Bed 301", "company": "SSW Clinic Bangalore", "abbr": "SCB", "type": "Bed", "cost": 1700.0, "capacity": 1}
    ]
    for u in units:
        full_name = f"{u['name']} - {u['abbr']}"
        if not frappe.db.exists("Healthcare Service Unit", full_name):
            frappe.get_doc({
                "doctype": "Healthcare Service Unit", "healthcare_service_unit_name": u["name"], "is_group": 0,
                "company": u["company"], "parent_healthcare_service_unit": f"All Healthcare Service Units - {u['abbr']}",
                "service_unit_type": u["type"], "allow_appointments": 1 if u["type"] == "Room" else 0,
                "inpatient_occupancy": 1 if u["type"] == "Bed" else 0, "service_unit_capacity": u["capacity"],
                "ssw_cost_per_day": u["cost"]
            }).insert(ignore_permissions=True)
    print(f"Seeded {len(units)} Healthcare Service Unit(s) across 3 centers.")


def seed_therapist_skills():
    skills = [
        {"name": "Basic Massage", "category": "Basic", "description": "Foundational massage techniques including Swedish and relaxation massage."},
        {"name": "Panchakarma Specialist", "category": "Specialist", "description": "Trained in all five Panchakarma procedures: Vamana, Virechana, Basti, Nasya, Raktamokshana."},
        {"name": "Senior Therapist", "category": "Senior", "description": "Senior-level certification with 5+ years experience. Qualified for complex detox procedures."},
        {"name": "Shirodhara Specialist", "category": "Specialist", "description": "Specialist in Shirodhara and related head treatments."},
        {"name": "Nasya Specialist", "category": "Specialist", "description": "Trained in nasal administration therapies including Nasya karma."},
        {"name": "Prenatal Care", "category": "Specialist", "description": "Certified in pregnancy-safe Ayurvedic massage and care."},
        {"name": "Sports Rehabilitation", "category": "Specialist", "description": "Trained in Ayurvedic sports injury recovery techniques."}
    ]
    for s in skills:
        if not frappe.db.exists("SSW Therapist Skill", s["name"]):
            frappe.get_doc({"doctype": "SSW Therapist Skill", "skill_name": s["name"], "skill_category": s["category"], "description": s["description"]}).insert(ignore_permissions=True)
    print(f"Seeded {len(skills)} SSW Therapist Skill record(s).")


def seed_treatment_master():
    treatments = [
        {"name": "Abhyanga Treatment", "therapy_type": "Abhyanga", "gender": "All", "skill": "Basic Massage", "national": 1200.0, "international": 2000.0, "staff": 900.0, "partner": 1080.0, "duration": 60, "max_slots": 8, "prep_time": 10, "cooldown": 5, "prep": "Patient should avoid heavy meals 2 hours before. Warm oil to body temperature.", "contra": "Active skin infection, fever, pregnancy (first trimester)."},
        {"name": "Shirodhara Treatment", "therapy_type": "Shirodhara", "gender": "All", "skill": "Shirodhara Specialist", "national": 1500.0, "international": 2500.0, "staff": 1125.0, "partner": 1350.0, "duration": 45, "max_slots": 6, "prep_time": 15, "cooldown": 10, "prep": "Patient must lie still. Protect eyes with cotton pads.", "contra": "Migraine attack in progress, scalp wounds, claustrophobia."},
        {"name": "Virechana Treatment", "therapy_type": "Virechana", "gender": "Male", "skill": "Senior Therapist", "national": 2000.0, "international": 3500.0, "staff": 1500.0, "partner": 1800.0, "duration": 90, "max_slots": 2, "prep_time": 20, "cooldown": 30, "prep": "Snehapana required 3 days prior. Male patients only.", "contra": "Female patients, dehydration, active GI bleeding."},
        {"name": "Nasya Treatment", "therapy_type": "Nasya", "gender": "All", "skill": "Nasya Specialist", "national": 800.0, "international": 1400.0, "staff": 600.0, "partner": 720.0, "duration": 30, "max_slots": 10, "prep_time": 5, "cooldown": 5, "prep": "Patient in semi-reclined position. Warm nasal oil.", "contra": "Acute nasal infection, epistaxis, pregnancy."},
        {"name": "Basti Treatment", "therapy_type": "Basti", "gender": "All", "skill": "Panchakarma Specialist", "national": 1800.0, "international": 3000.0, "staff": 1350.0, "partner": 1620.0, "duration": 60, "max_slots": 4, "prep_time": 15, "cooldown": 20, "prep": "Enema bag preparation required.", "contra": "Rectal bleeding, intestinal perforation, pregnancy."},
        {"name": "Udvartana Treatment", "therapy_type": "Udvartana", "gender": "All", "skill": "Basic Massage", "national": 900.0, "international": 1600.0, "staff": 675.0, "partner": 810.0, "duration": 45, "max_slots": 8, "prep_time": 5, "cooldown": 10, "prep": "Prepare herbal powder (Triphala + Mustard).", "contra": "Open wounds, eczema, psoriasis flare-up."},
        {"name": "Kati Basti Treatment", "therapy_type": "Kati Basti", "gender": "Male", "skill": "Senior Therapist", "national": 1600.0, "international": 2800.0, "staff": 1200.0, "partner": 1440.0, "duration": 45, "max_slots": 4, "prep_time": 15, "cooldown": 10, "prep": "Prepare dough ring (urad flour).", "contra": "Active lumbar disc herniation, spinal surgery within 6 months, female patients."}
    ]
    for t in treatments:
        if not frappe.db.exists("SSW Treatment Master", t["name"]):
            frappe.get_doc({
                "doctype": "SSW Treatment Master", "treatment_name": t["name"], "therapy_type": t["therapy_type"],
                "gender_eligibility": t["gender"], "min_skill_required": t["skill"],
                "national_rate": t["national"], "international_rate": t["international"],
                "staff_rate": t["staff"], "partner_rate": t["partner"],
                "default_duration_minutes": t["duration"], "max_daily_slots": t["max_slots"],
                "preparation_time_minutes": t["prep_time"], "cooldown_time_minutes": t["cooldown"],
                "preparation_instructions": t["prep"], "contraindications": t["contra"]
            }).insert(ignore_permissions=True)
    print(f"Seeded {len(treatments)} SSW Treatment Master record(s).")


def seed_therapy_plan_templates():
    templates = [
        {"plan_name": "Abhyanga 7-Day Plan", "item_code": "TMPL-ABH-7D", "desc": "Full-body warm oil massage, 7 sessions.", "types": [("Abhyanga", 7, 1, 1200.0)]},
        {"plan_name": "Shirodhara 5-Day Plan", "item_code": "TMPL-SHI-5D", "desc": "Continuous medicated oil stream, 5 sessions.", "types": [("Shirodhara", 5, 1, 1500.0)]},
        {"plan_name": "Virechana Detox Plan", "item_code": "TMPL-VIR-DET", "desc": "Purgation therapy, 3 sessions, male only.", "types": [("Virechana", 3, 2, 2000.0)]},
        {"plan_name": "Panchakarma Combo 10-Day", "item_code": "TMPL-PKM-10D", "desc": "Abhyanga + Shirodhara + Virechana combo.", "types": [("Abhyanga", 4, 1, 1200.0), ("Shirodhara", 3, 1, 1500.0), ("Virechana", 2, 2, 2000.0)]},
        {"plan_name": "Nasya 7-Day Sinus Plan", "item_code": "TMPL-NAS-7D", "desc": "Herbal nasal therapy, 7 sessions.", "types": [("Nasya", 7, 1, 800.0)]},
        {"plan_name": "Basti Detox 5-Day", "item_code": "TMPL-BAS-5D", "desc": "Medicated enema therapy, 5 sessions.", "types": [("Basti", 5, 1, 1800.0)]},
        {"plan_name": "Complete Stress Relief 14-Day", "item_code": "TMPL-CSR-14D", "desc": "Abhyanga + Shirodhara + Nasya combo.", "types": [("Abhyanga", 7, 1, 1200.0), ("Shirodhara", 5, 1, 1500.0), ("Nasya", 2, 2, 800.0)]},
        {"plan_name": "Udvartana 6-Day Slimming Plan", "item_code": "TMPL-UDV-6D", "desc": "Herbal powder deep-tissue massage for weight management and exfoliation, 6 sessions.", "types": [("Udvartana", 6, 1, 900.0)]},
        {"plan_name": "Kati Basti 5-Day Back Relief Plan", "item_code": "TMPL-KTB-5D", "desc": "Warm medicated oil pooling therapy for chronic lower back pain, 5 sessions. Male patients only.", "types": [("Kati Basti", 5, 1, 1600.0)]}
    ]
    for t in templates:
        if not frappe.db.exists("Therapy Plan Template", t["plan_name"]):
            frappe.get_doc({
                "doctype": "Therapy Plan Template", "plan_name": t["plan_name"], "item_code": t["item_code"],
                "item_name": t["plan_name"], "item_group": "Services", "description": t["desc"],
                "therapy_types": [{"therapy_type": tt, "no_of_sessions": n, "interval": i, "rate": r} for tt, n, i, r in t["types"]]
            }).insert(ignore_permissions=True)
    print(f"Seeded {len(templates)} Therapy Plan Template(s).")


def seed_clinical_catalog():
    """Complaint, Diagnosis, Medication (+ Item), Assessment Parameter/Template,
    Clinical Note Type — enough variety to cover realistic encounter/assessment/note demos."""
    for c in ["Fever", "Headache", "Lower Back Pain", "Fatigue", "Bloating", "Insomnia", "Joint Stiffness"]:
        if not frappe.db.exists("Complaint", c):
            frappe.get_doc({"doctype": "Complaint", "complaints": c}).insert(ignore_permissions=True)

    for d in ["Migraine", "Hypertension", "Osteoarthritis", "Mechanical Low Back Pain", "Generalised Anxiety", "Irritable Bowel Syndrome"]:
        if not frappe.db.exists("Diagnosis", d):
            frappe.get_doc({"doctype": "Diagnosis", "diagnosis": d}).insert(ignore_permissions=True)

    for c in ["Analgesic", "Antibiotic", "Antacid", "Sedative"]:
        if not frappe.db.exists("Medication Class", c):
            frappe.get_doc({"doctype": "Medication Class", "medication_class": c}).insert(ignore_permissions=True)

    meds = [
        {"item_code": "Paracetamol 500mg", "generic": "Paracetamol", "strength": "500", "uom": "Milligram", "class": "Analgesic", "form": "Tablet"},
        {"item_code": "Amoxicillin 250mg", "generic": "Amoxicillin", "strength": "250", "uom": "Milligram", "class": "Antibiotic", "form": "Tablet"},
        {"item_code": "Ranitidine 150mg", "generic": "Ranitidine", "strength": "150", "uom": "Milligram", "class": "Antacid", "form": "Tablet"},
        {"item_code": "Diazepam 5mg", "generic": "Diazepam", "strength": "5", "uom": "Milligram", "class": "Sedative", "form": "Tablet"}
    ]
    for m in meds:
        auto_name = f"{m['form']} {m['generic']} {m['strength']}{m['uom']}"
        if not frappe.db.exists("Item", m["item_code"]):
            frappe.get_doc({"doctype": "Item", "item_code": m["item_code"], "item_name": m["item_code"], "item_group": "Drug", "stock_uom": "Nos", "is_stock_item": 1, "is_sales_item": 1}).insert(ignore_permissions=True)
        if not frappe.db.exists("Medication", auto_name):
            frappe.get_doc({
                "doctype": "Medication", "generic_name": m["generic"], "dosage_form": m["form"], "strength": m["strength"],
                "strength_uom": m["uom"], "medication_class": m["class"], "linked_items": [{"item_code": m["item_code"], "is_billable": 1}]
            }).insert(ignore_permissions=True)

    for p in ["Systolic BP", "Diastolic BP", "Pulse", "Weight", "Temperature", "SpO2"]:
        if not frappe.db.exists("Patient Assessment Parameter", p):
            frappe.get_doc({"doctype": "Patient Assessment Parameter", "assessment_parameter": p}).insert(ignore_permissions=True)

    if not frappe.db.exists("Patient Assessment Template", "General Vitals Template"):
        frappe.get_doc({
            "doctype": "Patient Assessment Template", "assessment_name": "General Vitals Template",
            "scale_min": 0, "scale_max": 200,
            "parameters": [{"assessment_parameter": p} for p in ["Systolic BP", "Diastolic BP", "Pulse", "Weight"]]
        }).insert(ignore_permissions=True)
    if not frappe.db.exists("Patient Assessment Template", "Panchakarma Fitness Template"):
        frappe.get_doc({
            "doctype": "Patient Assessment Template", "assessment_name": "Panchakarma Fitness Template",
            "scale_min": 0, "scale_max": 200,
            "parameters": [{"assessment_parameter": p} for p in ["Systolic BP", "Diastolic BP", "Pulse", "Temperature", "SpO2"]]
        }).insert(ignore_permissions=True)

    for note_type in ["SOAP", "Progress", "Discharge", "Referral", "Other"]:
        if not frappe.db.exists("Clinical Note Type", note_type):
            frappe.get_doc({"doctype": "Clinical Note Type", "clinical_note_type": note_type}).insert(ignore_permissions=True)
    print("Seeded clinical catalog (complaints, diagnoses, medications, assessment templates, note types).")


# ============================================================================
# SECTION 3 — PEOPLE: Practitioners (11, 3 centers, Doctor/Therapist/Both),
# Practitioner Schedules, Patients (12, full field spread)
# ============================================================================

PRACTITIONERS = [
    {"first": "Amit", "last": "Sharma", "prefix": "Dr. ", "gender": "Male", "type": "Doctor", "company": "Delhi",
     "mobile": "9810000001", "skills": "", "avail": "Full Time", "rate": 0.0},
    {"first": "Neha", "last": "Rao", "prefix": "Dr. ", "gender": "Female", "type": "Doctor", "company": "Mumbai",
     "mobile": "9810000002", "skills": "", "avail": "Full Time", "rate": 0.0},
    {"first": "Ravi", "last": "Menon", "prefix": "Dr. ", "gender": "Male", "type": "Doctor", "company": "Bangalore",
     "mobile": "9810000003", "skills": "", "avail": "Full Time", "rate": 0.0},
    {"first": "Vikram", "last": "Singh", "prefix": "", "gender": "Male", "type": "Therapist", "company": "Delhi",
     "mobile": "9810000004", "skills": "Basic Massage, Senior Therapist", "avail": "Full Time", "rate": 15.0},
    {"first": "Priya", "last": "Patel", "prefix": "", "gender": "Female", "type": "Therapist", "company": "Delhi",
     "mobile": "9810000005", "skills": "Basic Massage, Panchakarma Specialist", "avail": "Full Time", "rate": 15.0},
    {"first": "Arjun", "last": "Nair", "prefix": "", "gender": "Male", "type": "Therapist", "company": "Delhi",
     "mobile": "9810000006", "skills": "Shirodhara Specialist, Nasya Specialist", "avail": "Full Time", "rate": 18.0},
    {"first": "Rahul", "last": "Mehta", "prefix": "", "gender": "Male", "type": "Therapist", "company": "Mumbai",
     "mobile": "9810000007", "skills": "Basic Massage", "avail": "Full Time", "rate": 12.0},
    {"first": "Sneha", "last": "Kulkarni", "prefix": "", "gender": "Female", "type": "Therapist", "company": "Mumbai",
     "mobile": "9810000008", "skills": "Basic Massage, Panchakarma Specialist", "avail": "Part Time", "rate": 12.0},
    {"first": "Kavitha", "last": "Reddy", "prefix": "", "gender": "Female", "type": "Therapist", "company": "Mumbai",
     "mobile": "9810000009", "skills": "Panchakarma Specialist, Nasya Specialist", "avail": "On Call", "rate": 18.0},
    {"first": "Suresh", "last": "Iyer", "prefix": "Dr. ", "gender": "Male", "type": "Both", "company": "Bangalore",
     "mobile": "9810000010", "skills": "Senior Therapist, Sports Rehabilitation", "avail": "Full Time", "rate": 10.0},
    {"first": "Meena", "last": "Joshi", "prefix": "", "gender": "Female", "type": "Therapist", "company": "Bangalore",
     "mobile": "9810000011", "skills": "Prenatal Care, Basic Massage", "avail": "Part Time", "rate": 12.0}
]

_COMPANY_MAP = {"Delhi": "SSW Clinic Delhi", "Mumbai": "SSW Clinic Mumbai", "Bangalore": "SSW Clinic Bangalore"}
_ABBR_MAP = {"Delhi": "SCD", "Mumbai": "SCM", "Bangalore": "SCB"}
_ROOM_MAP = {
    "Delhi": ["Delhi Consultation Room 1 - SCD", "Delhi Consultation Room 2 - SCD", "Delhi Panchakarma Suite 1 - SCD"],
    "Mumbai": ["Mumbai Consultation Room 1 - SCM", "Mumbai Panchakarma Suite 1 - SCM"],
    "Bangalore": ["Bangalore Consultation Room 1 - SCB"]
}


def seed_practitioners():
    for i, p in enumerate(PRACTITIONERS):
        prac_name = f"{p['prefix']}{p['first']} {p['last']}"
        if not frappe.db.exists("Healthcare Practitioner", prac_name):
            frappe.get_doc({
                "doctype": "Healthcare Practitioner", "first_name": p["first"], "last_name": p["last"],
                "practitioner_name": prac_name, "gender": p["gender"], "mobile_phone": p["mobile"],
                "practitioner_type": "Internal", "department": "Panchakarma & Wellness",
                "ssw_practitioner_type": p["type"], "incentive_rate": p["rate"],
                "ssw_skill_set": p["skills"], "ssw_therapist_availability": p["avail"]
            }).insert(ignore_permissions=True)
    print(f"Seeded {len(PRACTITIONERS)} Healthcare Practitioner record(s) across 3 centers.")


def seed_practitioner_schedules():
    schedules = [
        {"name": "Standard Weekday Schedule", "days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
         "from_time": "09:00:00", "to_time": "17:00:00", "duration": 30, "max_appts": 16},
        {"name": "Weekend On-Call Schedule", "days": ["Saturday", "Sunday"],
         "from_time": "10:00:00", "to_time": "14:00:00", "duration": 60, "max_appts": 4}
    ]
    for s in schedules:
        if not frappe.db.exists("Practitioner Schedule", s["name"]):
            frappe.get_doc({
                "doctype": "Practitioner Schedule", "schedule_name": s["name"],
                "time_slots": [{"day": d, "from_time": s["from_time"], "to_time": s["to_time"],
                                 "duration": s["duration"], "maximum_appointments": s["max_appts"]} for d in s["days"]]
            }).insert(ignore_permissions=True)

    for i, p in enumerate(PRACTITIONERS):
        prac_name = f"{p['prefix']}{p['first']} {p['last']}"
        rooms = _ROOM_MAP[p["company"]]
        room = rooms[i % len(rooms)]
        schedule = "Weekend On-Call Schedule" if p["avail"] == "On Call" else "Standard Weekday Schedule"
        doc = frappe.get_doc("Healthcare Practitioner", prac_name)
        if not doc.get("practitioner_schedules"):
            doc.append("practitioner_schedules", {"schedule": schedule, "service_unit": room})
            doc.save(ignore_permissions=True)
    print("Linked all practitioners to a schedule + service unit.")


def add_more_therapists():
    """Kept as a stable public entrypoint name; practitioners now come from PRACTITIONERS above."""
    pass


PATIENTS = [
    {"first": "Rajesh", "last": "Kumar", "sex": "Male", "company": "Delhi", "tariff": "National", "category": "Other",
     "admission": "OPD", "blood": "O Positive", "allergies": "Pollen, dust mites", "history": "", "occ": "Software Engineer",
     "mobile": "9820000001", "email": "rajesh.kumar@gmail.local", "dob": "1985-03-14"},
    {"first": "John", "last": "Doe", "sex": "Male", "company": "Delhi", "tariff": "International", "category": "Other",
     "admission": "IPD", "blood": "AB Negative", "allergies": "Penicillin", "history": "Chronic fatigue syndrome", "occ": "Management Consultant",
     "mobile": "9820000002", "email": "john.doe@gmail.local", "dob": "1978-11-02"},
    {"first": "Meera", "last": "Sen", "sex": "Female", "company": "Mumbai", "tariff": "National", "category": "Staff",
     "admission": "OPD", "blood": "B Positive", "allergies": "", "history": "Hypothyroidism, on Levothyroxine", "occ": "Front Office Executive",
     "mobile": "9820000003", "email": "meera.sen@gmail.local", "dob": "1990-07-22"},
    {"first": "Anita", "last": "Verma", "sex": "Female", "company": "Delhi", "tariff": "National", "category": "Other",
     "admission": "IPD", "blood": "A Positive", "allergies": "Shellfish", "history": "", "occ": "Homemaker",
     "mobile": "9820000004", "email": "anita.verma@gmail.local", "dob": "1982-05-30"},
    {"first": "Priya", "last": "Nair", "sex": "Female", "company": "Mumbai", "tariff": "National", "category": "FT Teacher",
     "admission": "OPD", "blood": "O Negative", "allergies": "Dust", "history": "", "occ": "School Teacher",
     "mobile": "9820000005", "email": "priya.nair@gmail.local", "dob": "1988-01-19"},
    {"first": "Karan", "last": "Malhotra", "sex": "Male", "company": "Bangalore", "tariff": "National", "category": "Partner",
     "admission": "OPD", "blood": "B Negative", "allergies": "", "history": "Mild hypertension", "occ": "Business Partner",
     "mobile": "9820000006", "email": "karan.malhotra@gmail.local", "dob": "1975-09-08"},
    {"first": "Emily", "last": "Watson", "sex": "Female", "company": "Delhi", "tariff": "International", "category": "Other",
     "admission": "OPD", "blood": "AB Positive", "allergies": "Latex", "history": "", "occ": "Diplomat",
     "mobile": "9820000007", "email": "emily.watson@gmail.local", "dob": "1992-12-11"},
    {"first": "Suresh", "last": "Pillai", "sex": "Male", "company": "Bangalore", "tariff": "National", "category": "PT Teacher",
     "admission": "OPD", "blood": "A Negative", "allergies": "", "history": "Type 2 Diabetes Mellitus", "occ": "Part-time Yoga Instructor",
     "mobile": "9820000008", "email": "suresh.pillai@gmail.local", "dob": "1968-04-25"},
    {"first": "Fatima", "last": "Sheikh", "sex": "Female", "company": "Mumbai", "tariff": "International", "category": "Other",
     "admission": "IPD", "blood": "O Positive", "allergies": "Sulfa drugs", "history": "", "occ": "Physician",
     "mobile": "9820000009", "email": "fatima.sheikh@gmail.local", "dob": "1980-06-17"},
    {"first": "Deepak", "last": "Chopra", "sex": "Male", "company": "Delhi", "tariff": "National", "category": "Staff",
     "admission": "OPD", "blood": "B Positive", "allergies": "", "history": "", "occ": "Center Administrator",
     "mobile": "9820000010", "email": "deepak.chopra@gmail.local", "dob": "1995-02-28"},
    {"first": "Latha", "last": "Krishnan", "sex": "Female", "company": "Bangalore", "tariff": "National", "category": "Other",
     "admission": "OPD", "blood": "AB Negative", "allergies": "", "history": "Osteoarthritis, bilateral knees", "occ": "Retired Bank Manager",
     "mobile": "9820000011", "email": "latha.krishnan@gmail.local", "dob": "1958-10-05"},
    {"first": "Michael", "last": "Brown", "sex": "Male", "company": "Mumbai", "tariff": "International", "category": "Partner",
     "admission": "OPD", "blood": "O Negative", "allergies": "Peanuts", "history": "", "occ": "Business Owner",
     "mobile": "9820000012", "email": "michael.brown@gmail.local", "dob": "1972-08-14"}
]


def seed_patients():
    for pat in PATIENTS:
        p_name = f"{pat['first']} {pat['last']}"
        if not frappe.db.exists("Patient", p_name):
            frappe.get_doc({
                "doctype": "Patient", "first_name": pat["first"], "last_name": pat["last"], "sex": pat["sex"],
                "company": _COMPANY_MAP[pat["company"]], "tariff_type": pat["tariff"], "patient_category": pat["category"],
                "ssw_admission_type": pat["admission"], "blood_group": pat["blood"], "allergies": pat["allergies"],
                "medical_history": pat["history"], "occupation": pat["occ"], "mobile": pat["mobile"],
                "email": pat["email"], "dob": pat["dob"], "invite_user": 0  # skip portal Website User creation
            }).insert(ignore_permissions=True)
    print(f"Seeded {len(PATIENTS)} Patient record(s) across 3 centers.")


# ============================================================================
# SECTION 4 — APPOINTMENTS, ENCOUNTERS, ASSESSMENTS, CLINICAL NOTES
# ============================================================================

APPOINTMENTS = [
    {"patient": "Rajesh Kumar", "prac": "Dr. Amit Sharma", "company": "Delhi", "type": "Consultation", "time": "09:30:00", "days": 0, "status": "Open"},
    {"patient": "John Doe", "prac": "Dr. Amit Sharma", "company": "Delhi", "type": "Panchakarma Assessment", "time": "10:30:00", "days": 0, "status": "Confirmed"},
    {"patient": "Anita Verma", "prac": "Dr. Amit Sharma", "company": "Delhi", "type": "Follow-up", "time": "11:30:00", "days": 0, "status": "Checked In"},
    {"patient": "Emily Watson", "prac": "Dr. Amit Sharma", "company": "Delhi", "type": "Video Consultation", "time": "14:00:00", "days": 0, "status": "Scheduled"},
    {"patient": "Deepak Chopra", "prac": "Dr. Amit Sharma", "company": "Delhi", "type": "Consultation", "time": "15:00:00", "days": -1, "status": "Closed"},
    {"patient": "Meera Sen", "prac": "Dr. Neha Rao", "company": "Mumbai", "type": "Consultation", "time": "09:30:00", "days": 0, "status": "Checked Out"},
    {"patient": "Priya Nair", "prac": "Dr. Neha Rao", "company": "Mumbai", "type": "Follow-up", "time": "10:30:00", "days": 0, "status": "Open"},
    {"patient": "Fatima Sheikh", "prac": "Dr. Neha Rao", "company": "Mumbai", "type": "Panchakarma Assessment", "time": "11:30:00", "days": 0, "status": "Confirmed"},
    {"patient": "Michael Brown", "prac": "Dr. Neha Rao", "company": "Mumbai", "type": "Video Consultation", "time": "09:30:00", "days": 1, "status": "Scheduled"},
    {"patient": "Karan Malhotra", "prac": "Dr. Ravi Menon", "company": "Bangalore", "type": "Consultation", "time": "09:30:00", "days": 0, "status": "Open"},
    {"patient": "Suresh Pillai", "prac": "Dr. Suresh Iyer", "company": "Bangalore", "type": "Therapy Session Review", "time": "10:30:00", "days": 0, "status": "Checked In"},
    {"patient": "Latha Krishnan", "prac": "Dr. Ravi Menon", "company": "Bangalore", "type": "Consultation", "time": "10:00:00", "days": 1, "status": "Cancelled"}
]


def seed_appointments():
    for a in APPOINTMENTS:
        if frappe.db.exists("Patient Appointment", {"patient": a["patient"], "practitioner": a["prac"], "appointment_type": a["type"]}):
            continue
        appt = frappe.get_doc({
            "doctype": "Patient Appointment", "patient": a["patient"], "practitioner": a["prac"],
            "company": _COMPANY_MAP[a["company"]], "appointment_date": frappe.utils.add_days(frappe.utils.today(), a["days"]),
            "appointment_time": a["time"], "appointment_type": a["type"], "appointment_for": "Practitioner",
            "status": "Scheduled"
        })
        appt.insert(ignore_permissions=True)
        # Exercise the real cancel/status-transition path for the one cancelled example —
        # not just a cosmetic flag — to prove Patient Appointment functionality end-to-end.
        if a["status"] == "Cancelled":
            cancel_appointment_api(appointment_id=appt.name)
        elif a["status"] != appt.status:
            frappe.db.set_value("Patient Appointment", appt.name, "status", a["status"])
    print(f"Seeded {len(APPOINTMENTS)} Patient Appointment record(s) with varied statuses/types.")

    # Exercise reschedule on one live appointment to prove the flow works end-to-end.
    sample = frappe.db.get_value("Patient Appointment", {"patient": "Rajesh Kumar", "status": "Open"}, "name")
    if sample:
        reschedule_appointment(appointment_id=sample, new_date=frappe.utils.add_days(frappe.utils.today(), 2), new_time="16:00:00")
        print(f"Rescheduled {sample} as a functional smoke test.")


ENCOUNTERS = [
    {"patient": "Rajesh Kumar", "prac": "Dr. Amit Sharma", "company": "Delhi", "complaint": "Fever", "diagnosis": "Migraine",
     "med": "Tablet Paracetamol 500Milligram", "drug_code": "Paracetamol 500mg", "dosage": "1-0-1", "period": "5 Day",
     "comment": "Drink plenty of water and take rest.", "submit": True},
    {"patient": "John Doe", "prac": "Dr. Amit Sharma", "company": "Delhi", "complaint": "Bloating", "diagnosis": "Irritable Bowel Syndrome",
     "med": "Tablet Ranitidine 150Milligram", "drug_code": "Ranitidine 150mg", "dosage": "1-0-0", "period": "1 Week",
     "comment": "Avoid spicy food. Panchakarma detox recommended.", "submit": True},
    {"patient": "Meera Sen", "prac": "Dr. Neha Rao", "company": "Mumbai", "complaint": "Lower Back Pain", "diagnosis": "Mechanical Low Back Pain",
     "med": "Tablet Paracetamol 500Milligram", "drug_code": "Paracetamol 500mg", "dosage": "1-1-1", "period": "1 Week",
     "comment": "Continue Abhyanga therapy plan. Gentle stretches daily.", "submit": True},
    {"patient": "Anita Verma", "prac": "Dr. Amit Sharma", "company": "Delhi", "complaint": "Fatigue", "diagnosis": "Generalised Anxiety",
     "med": "Tablet Diazepam 5Milligram", "drug_code": "Diazepam 5mg", "dosage": "0-0-1", "period": "5 Day",
     "comment": "Recommend counselling alongside Shirodhara sessions.", "submit": True},
    {"patient": "Priya Nair", "prac": "Dr. Neha Rao", "company": "Mumbai", "complaint": "Joint Stiffness", "diagnosis": "Osteoarthritis",
     "med": "Tablet Paracetamol 500Milligram", "drug_code": "Paracetamol 500mg", "dosage": "1-0-1", "period": "2 Week",
     "comment": "Udvartana recommended thrice weekly.", "submit": True},
    {"patient": "Karan Malhotra", "prac": "Dr. Ravi Menon", "company": "Bangalore", "complaint": "Headache", "diagnosis": "Hypertension",
     "med": "Tablet Paracetamol 500Milligram", "drug_code": "Paracetamol 500mg", "dosage": "1-0-0", "period": "5 Day",
     "comment": "Monitor BP daily. Reduce salt intake.", "submit": True},
    {"patient": "Suresh Pillai", "prac": "Dr. Suresh Iyer", "company": "Bangalore", "complaint": "Fatigue", "diagnosis": "Osteoarthritis",
     "med": "Tablet Paracetamol 500Milligram", "drug_code": "Paracetamol 500mg", "dosage": "1-0-1", "period": "1 Week",
     "comment": "Kati Basti therapy initiated for lumbar support.", "submit": True},
    {"patient": "Fatima Sheikh", "prac": "Dr. Neha Rao", "company": "Mumbai", "complaint": "Insomnia", "diagnosis": "Generalised Anxiety",
     "med": "Tablet Diazepam 5Milligram", "drug_code": "Diazepam 5mg", "dosage": "0-0-1", "period": "3 Day",
     "comment": "Shirodhara recommended for sleep quality.", "submit": False},
    {"patient": "Emily Watson", "prac": "Dr. Amit Sharma", "company": "Delhi", "complaint": "Fever", "diagnosis": "Migraine",
     "med": "Tablet Paracetamol 500Milligram", "drug_code": "Paracetamol 500mg", "dosage": "1-0-1", "period": "5 Day",
     "comment": "International patient — reviewed travel and jet lag history.", "submit": False},
    {"patient": "Latha Krishnan", "prac": "Dr. Ravi Menon", "company": "Bangalore", "complaint": "Joint Stiffness", "diagnosis": "Osteoarthritis",
     "med": "Tablet Paracetamol 500Milligram", "drug_code": "Paracetamol 500mg", "dosage": "1-1-1", "period": "1 Week",
     "comment": "Bilateral knee assessment — recommend Kati Basti + Udvartana combo.", "submit": True}
]


def seed_clinical_records():
    for e in ENCOUNTERS:
        if frappe.db.exists("Patient Encounter", {"patient": e["patient"], "practitioner": e["prac"]}):
            continue
        encounter = frappe.get_doc({
            "doctype": "Patient Encounter", "patient": e["patient"], "encounter_date": frappe.utils.today(),
            "appointment_type": "Consultation", "practitioner": e["prac"], "company": _COMPANY_MAP[e["company"]],
            "symptoms": [{"complaint": e["complaint"]}], "diagnosis": [{"diagnosis": e["diagnosis"]}],
            "drug_prescription": [{"medication": e["med"], "drug_code": e["drug_code"], "dosage": e["dosage"], "period": e["period"]}],
            "encounter_comment": e["comment"]
        })
        encounter.insert(ignore_permissions=True)
        if e["submit"]:
            encounter.submit()
    print(f"Seeded {len(ENCOUNTERS)} Patient Encounter record(s) ({sum(1 for e in ENCOUNTERS if e['submit'])} submitted).")

    templates = ["General Vitals Template", "Panchakarma Fitness Template"]
    assessments = [
        {"patient": "Rajesh Kumar", "prac": "Dr. Amit Sharma", "company": "Delhi", "vitals": {"Systolic BP": 120, "Diastolic BP": 80, "Pulse": 72, "Weight": 70}},
        {"patient": "John Doe", "prac": "Dr. Amit Sharma", "company": "Delhi", "vitals": {"Systolic BP": 118, "Diastolic BP": 76, "Pulse": 68, "Weight": 82}},
        {"patient": "Meera Sen", "prac": "Dr. Neha Rao", "company": "Mumbai", "vitals": {"Systolic BP": 110, "Diastolic BP": 70, "Pulse": 75, "Weight": 58}},
        {"patient": "Anita Verma", "prac": "Dr. Amit Sharma", "company": "Delhi", "vitals": {"Systolic BP": 128, "Diastolic BP": 84, "Pulse": 80, "Weight": 65}},
        {"patient": "Priya Nair", "prac": "Dr. Neha Rao", "company": "Mumbai", "vitals": {"Systolic BP": 115, "Diastolic BP": 74, "Pulse": 70, "Weight": 60}},
        {"patient": "Karan Malhotra", "prac": "Dr. Ravi Menon", "company": "Bangalore", "vitals": {"Systolic BP": 145, "Diastolic BP": 92, "Pulse": 88, "Weight": 90}},
        {"patient": "Suresh Pillai", "prac": "Dr. Suresh Iyer", "company": "Bangalore", "vitals": {"Systolic BP": 132, "Diastolic BP": 86, "Pulse": 76, "Weight": 78}},
        {"patient": "Fatima Sheikh", "prac": "Dr. Neha Rao", "company": "Mumbai", "vitals": {"Systolic BP": 122, "Diastolic BP": 78, "Pulse": 90, "Weight": 55}},
        {"patient": "Emily Watson", "prac": "Dr. Amit Sharma", "company": "Delhi", "vitals": {"Systolic BP": 108, "Diastolic BP": 68, "Pulse": 66, "Weight": 57}},
        {"patient": "Latha Krishnan", "prac": "Dr. Ravi Menon", "company": "Bangalore", "vitals": {"Systolic BP": 138, "Diastolic BP": 88, "Pulse": 74, "Weight": 68}}
    ]
    for i, a in enumerate(assessments):
        if frappe.db.exists("Patient Assessment", {"patient": a["patient"], "healthcare_practitioner": a["prac"]}):
            continue
        template = templates[i % 2]
        sheet = [{"parameter": k, "score": v, "comments": "Normal"} for k, v in a["vitals"].items()]
        assessment = frappe.get_doc({
            "doctype": "Patient Assessment", "patient": a["patient"], "assessment_template": template,
            "company": _COMPANY_MAP[a["company"]], "healthcare_practitioner": a["prac"],
            "assessment_datetime": frappe.utils.now_datetime(), "assessment_sheet": sheet
        })
        assessment.insert(ignore_permissions=True)
        assessment.submit()
    print(f"Seeded {len(assessments)} Patient Assessment record(s).")


def _soap_html(subjective, objective, assessment, plan):
    return (
        f"<p><strong>Subjective (S):</strong> {subjective}</p>"
        f"<p><strong>Objective (O):</strong> {objective}</p>"
        f"<p><strong>Assessment (A):</strong> {assessment}</p>"
        f"<p><strong>Plan (P):</strong></p><p>{plan.replace(chr(10), '<br>')}</p>"
    )


CLINICAL_NOTES = [
    {"patient": "Rajesh Kumar", "prac": "Dr. Amit Sharma", "company": "Delhi", "type": "SOAP", "days_ago": 0, "confidential": 0, "follow_up": 7,
     "s": "Severe headache (7/10), sensitivity to light and noise. No aura reported.", "o": "BP 120/80, Pulse 72, Temp 98.6F. Neuro exam intact.",
     "a": "Migraine without aura. Likely stress and dehydration triggered.", "p": "1. Paracetamol 500mg 1-0-1 for 5 days.\n2. Shirodhara 5-session plan initiated.\n3. Hydration 3L/day."},
    {"patient": "Meera Sen", "prac": "Dr. Neha Rao", "company": "Mumbai", "type": "Progress", "days_ago": 5, "confidential": 0, "follow_up": 2,
     "s": "Chronic lower back stiffness (4/10), better mornings.", "o": "Lumbar ROM flexion 70deg, extension 20deg. SLR negative.",
     "a": "Mechanical lower back pain with muscle spasm.", "p": "1. Abhyanga 7-day plan 5/7 complete.\n2. Continue warm oil application.\n3. Review after plan completion."},
    {"patient": "John Doe", "prac": "Dr. Amit Sharma", "company": "Delhi", "type": "SOAP", "days_ago": 3, "confidential": 1, "follow_up": 1,
     "s": "International patient for Panchakarma detox. Chronic fatigue, bloating.", "o": "BP 118/76, BMI 26.4. Agni assessment irregular.",
     "a": "Virechana indicated for Pitta-Ama reduction. Male, no contraindications.", "p": "1. Snehapana ghee escalation 3 days.\n2. Virechana Detox Plan 3 sessions.\n3. Light diet post-procedure."},
    {"patient": "Anita Verma", "prac": "Dr. Amit Sharma", "company": "Delhi", "type": "Discharge", "days_ago": 1, "confidential": 0, "follow_up": 14,
     "s": "IPD stay for stress-related fatigue and anxiety, 7-day admission.", "o": "Vitals stable throughout stay. Weight gain 1kg.",
     "a": "Generalised anxiety with somatic fatigue — responded well to Shirodhara course.", "p": "1. Discharge with home-care oil regimen.\n2. Follow-up OPD visit in 14 days.\n3. Continue light yoga."},
    {"patient": "Karan Malhotra", "prac": "Dr. Ravi Menon", "company": "Bangalore", "type": "Referral", "days_ago": 0, "confidential": 0, "follow_up": 5,
     "s": "Persistent headaches with elevated BP readings at home.", "o": "BP 145/92 in clinic, repeat measurement 142/90.", "a": "Uncontrolled hypertension, needs cardiology co-management.",
     "p": "1. Referred to Cardiology for further workup.\n2. Continue low-salt diet.\n3. Recheck BP in 5 days."},
    {"patient": "Suresh Pillai", "prac": "Dr. Suresh Iyer", "company": "Bangalore", "type": "Progress", "days_ago": 2, "confidential": 0, "follow_up": 7,
     "s": "Diabetic patient, mild fatigue, joint stiffness improving.", "o": "Blood glucose (fasting, reported) 126 mg/dL. Gait improved.",
     "a": "Type 2 Diabetes with early osteoarthritis, stable.", "p": "1. Continue Kati Basti course.\n2. Dietary counselling reinforced.\n3. Recheck fasting glucose next visit."},
    {"patient": "Fatima Sheikh", "prac": "Dr. Neha Rao", "company": "Mumbai", "type": "SOAP", "days_ago": 4, "confidential": 1, "follow_up": 3,
     "s": "International physician-patient, insomnia and generalised anxiety.", "o": "BP 122/78, Pulse 90 (mildly elevated). Reports poor sleep quality 3/10.",
     "a": "Generalised anxiety disorder with secondary insomnia.", "p": "1. Diazepam 5mg at night for 3 days.\n2. Shirodhara course recommended.\n3. Sleep hygiene counselling."},
    {"patient": "Emily Watson", "prac": "Dr. Amit Sharma", "company": "Delhi", "type": "Other", "days_ago": 0, "confidential": 0, "follow_up": 10,
     "s": "First visit, international patient, mild jet lag and headache.", "o": "BP 108/68, Pulse 66. No red flags on exam.",
     "a": "Migraine likely triggered by travel and dehydration.", "p": "1. Rest and hydration advised.\n2. Panchakarma Assessment appointment booked.\n3. Review in 10 days."},
    {"patient": "Latha Krishnan", "prac": "Dr. Ravi Menon", "company": "Bangalore", "type": "SOAP", "days_ago": 6, "confidential": 0, "follow_up": 4,
     "s": "Bilateral knee stiffness, worse on stairs, longstanding.", "o": "Crepitus bilateral knees, reduced flexion range 100deg.",
     "a": "Bilateral knee osteoarthritis, moderate severity.", "p": "1. Kati Basti + Udvartana combo initiated.\n2. Weight management counselling.\n3. Review in 4 days."},
    {"patient": "Michael Brown", "prac": "Dr. Neha Rao", "company": "Mumbai", "type": "Referral", "days_ago": 0, "confidential": 0, "follow_up": 7,
     "s": "International business traveller, peanut allergy, mild digestive discomfort.", "o": "Abdomen soft, mildly tender epigastrium. No alarm features.",
     "a": "Likely dietary intolerance, allergy history noted prominently.", "p": "1. Avoid known allergens strictly.\n2. Referred for dietary consultation.\n3. Video follow-up in 7 days."}
]


def seed_clinical_notes():
    encounter_map = {e["patient"]: e for e in ENCOUNTERS}
    for note in CLINICAL_NOTES:
        if frappe.db.exists("Clinical Note", {"patient": note["patient"], "practitioner": note["prac"], "clinical_note_type": note["type"]}):
            continue
        encounter_id = frappe.db.get_value("Patient Encounter", {"patient": note["patient"], "practitioner": note["prac"]}, "name")
        frappe.get_doc({
            "doctype": "Clinical Note", "patient": note["patient"], "practitioner": note["prac"],
            "posting_date": frappe.utils.add_days(frappe.utils.now_datetime(), -note["days_ago"]),
            "clinical_note_type": note["type"], "company": _COMPANY_MAP[note["company"]],
            "reference_doc": "Patient Encounter" if encounter_id else None, "reference_name": encounter_id,
            "note": _soap_html(note["s"], note["o"], note["a"], note["p"]),
            "ssw_follow_up_date": frappe.utils.add_days(frappe.utils.today(), note["follow_up"]),
            "ssw_is_confidential": note["confidential"]
        }).insert(ignore_permissions=True)
    print(f"Seeded {len(CLINICAL_NOTES)} Clinical Note record(s) across all 5 note types.")


# ============================================================================
# SECTION 5 — THERAPY PLANS/SESSIONS, INPATIENT RECORDS
# ============================================================================

THERAPY_PLANS = [
    {"patient": "Rajesh Kumar", "prac": "Dr. Amit Sharma", "company": "Delhi", "template": "Shirodhara 5-Day Plan",
     "details": [("Shirodhara", 5, 1)], "done": 3, "therapist": "Arjun Nair", "submit": True, "start_offset": -2},
    {"patient": "Meera Sen", "prac": "Dr. Neha Rao", "company": "Mumbai", "template": "Abhyanga 7-Day Plan",
     "details": [("Abhyanga", 7, 1)], "done": 5, "therapist": "Priya Patel", "submit": True, "start_offset": -5},
    {"patient": "John Doe", "prac": "Dr. Amit Sharma", "company": "Delhi", "template": "Virechana Detox Plan",
     "details": [("Virechana", 3, 2)], "done": 1, "therapist": "Vikram Singh", "submit": True, "start_offset": -2},
    {"patient": "Anita Verma", "prac": "Dr. Amit Sharma", "company": "Delhi", "template": "Complete Stress Relief 14-Day",
     "details": [("Abhyanga", 7, 1), ("Shirodhara", 5, 1), ("Nasya", 2, 2)], "done": 4, "therapist": "Priya Patel", "submit": True, "start_offset": -4},
    {"patient": "Priya Nair", "prac": "Dr. Neha Rao", "company": "Mumbai", "template": "Basti Detox 5-Day",
     "details": [("Basti", 5, 1)], "done": 2, "therapist": "Sneha Kulkarni", "submit": True, "start_offset": -2},
    {"patient": "Karan Malhotra", "prac": "Dr. Ravi Menon", "company": "Bangalore", "template": "Nasya 7-Day Sinus Plan",
     "details": [("Nasya", 7, 1)], "done": 3, "therapist": "Meena Joshi", "submit": True, "start_offset": -3},
    {"patient": "Suresh Pillai", "prac": "Dr. Suresh Iyer", "company": "Bangalore", "template": "Panchakarma Combo 10-Day",
     "details": [("Abhyanga", 4, 1), ("Shirodhara", 3, 1), ("Virechana", 2, 2)], "done": 4, "therapist": "Dr. Suresh Iyer", "submit": True, "start_offset": -6},
    {"patient": "Fatima Sheikh", "prac": "Dr. Neha Rao", "company": "Mumbai", "template": "Shirodhara 5-Day Plan",
     "details": [("Shirodhara", 5, 1)], "done": 0, "therapist": "Kavitha Reddy", "submit": True, "start_offset": 0},
    {"patient": "Emily Watson", "prac": "Dr. Amit Sharma", "company": "Delhi", "template": "Abhyanga 7-Day Plan",
     "details": [("Abhyanga", 7, 1)], "done": 0, "therapist": "Vikram Singh", "submit": False, "start_offset": 1},
    {"patient": "Latha Krishnan", "prac": "Dr. Ravi Menon", "company": "Bangalore", "template": "Basti Detox 5-Day",
     "details": [("Basti", 5, 1)], "done": 5, "therapist": "Dr. Suresh Iyer", "submit": True, "start_offset": -6},
    {"patient": "Deepak Chopra", "prac": "Dr. Amit Sharma", "company": "Delhi", "template": "Udvartana 6-Day Slimming Plan",
     "details": [("Udvartana", 6, 1)], "done": 3, "therapist": "Vikram Singh", "submit": True, "start_offset": -3},
    {"patient": "Michael Brown", "prac": "Dr. Neha Rao", "company": "Mumbai", "template": "Kati Basti 5-Day Back Relief Plan",
     "details": [("Kati Basti", 5, 1)], "done": 2, "therapist": "Rahul Mehta", "submit": True, "start_offset": -2}
]


def seed_therapy_plans_and_sessions():
    session_count = 0
    # Several plans intentionally reuse the same therapist (a small clinic only has
    # 1-2 therapists per skill) — track booked (therapist, date, time) slots so two
    # patients' sessions never collide on the same therapist's calendar.
    booked_slots = set()
    day_hours = [9, 10, 11, 13, 14, 15, 16]

    def next_free_slot(therapist, date):
        for h in day_hours:
            key = (therapist, str(date), h)
            if key not in booked_slots:
                booked_slots.add(key)
                return f"{h}:00:00"
        # fall back to the next day if every slot on this date is taken
        return next_free_slot(therapist, frappe.utils.add_days(date, 1))

    for plan in THERAPY_PLANS:
        if frappe.db.exists("Therapy Plan", {"patient": plan["patient"], "therapy_plan_template": plan["template"]}):
            continue
        start_date = frappe.utils.add_days(frappe.utils.today(), plan["start_offset"])
        tp = frappe.get_doc({
            "doctype": "Therapy Plan", "patient": plan["patient"], "company": _COMPANY_MAP[plan["company"]],
            "start_date": start_date, "practitioner": plan["prac"], "therapy_plan_template": plan["template"],
            "therapy_plan_details": [{"therapy_type": tt, "no_of_sessions": n, "interval": i} for tt, n, i in plan["details"]]
        })
        tp.insert(ignore_permissions=True)
        if plan["submit"]:
            tp.submit()

        sessions_created = 0
        for tt, n, i in plan["details"]:
            for s in range(min(plan["done"] - sessions_created, n)):
                sdate = frappe.utils.add_days(start_date, s * i)
                session = frappe.get_doc({
                    "doctype": "Therapy Session", "therapy_plan": tp.name, "patient": plan["patient"],
                    "company": _COMPANY_MAP[plan["company"]], "therapy_type": tt, "practitioner": plan["therapist"],
                    "ssw_assigned_therapist": plan["therapist"], "duration": 45,
                    "start_date": sdate, "start_time": next_free_slot(plan["therapist"], sdate),
                    "ssw_session_notes": f"{tt} session {s + 1} completed without complications.",
                    "ssw_patient_feedback": "Comfortable, reported mild relaxation." if s % 2 == 0 else "Good response, requested continuation."
                })
                session.insert(ignore_permissions=True)
                session.submit()
                session_count += 1
                sessions_created += 1
            if sessions_created >= plan["done"]:
                break
    print(f"Seeded {len(THERAPY_PLANS)} Therapy Plan(s) and {session_count} Therapy Session(s).")


INPATIENT_RECORDS = [
    # historical (already discharged) — frees the bed before the "current" admission below
    {"patient": "Rajesh Kumar", "bed": "Delhi IPD Bed 101 - SCD", "company": "Delhi", "prac": "Dr. Amit Sharma", "checkin_days_ago": 10, "checkout_days_ago": 7, "status": "Discharged"},
    {"patient": "Deepak Chopra", "bed": "Delhi IPD Bed 102 - SCD", "company": "Delhi", "prac": "Dr. Amit Sharma", "checkin_days_ago": 8, "checkout_days_ago": 5, "status": "Discharged"},
    {"patient": "Meera Sen", "bed": "Mumbai IPD Bed 201 - SCM", "company": "Mumbai", "prac": "Dr. Neha Rao", "checkin_days_ago": 9, "checkout_days_ago": 6, "status": "Discharged"},
    {"patient": "Karan Malhotra", "bed": "Bangalore IPD Bed 301 - SCB", "company": "Bangalore", "prac": "Dr. Ravi Menon", "checkin_days_ago": 7, "checkout_days_ago": 4, "status": "Discharged"},
    # currently admitted (occupying the now-vacant beds above)
    {"patient": "John Doe", "bed": "Delhi IPD Bed 101 - SCD", "company": "Delhi", "prac": "Dr. Amit Sharma", "checkin_days_ago": 2, "checkout_days_ago": None, "status": "Admitted"},
    {"patient": "Anita Verma", "bed": "Delhi IPD Bed 102 - SCD", "company": "Delhi", "prac": "Dr. Amit Sharma", "checkin_days_ago": 1, "checkout_days_ago": None, "status": "Admitted"},
    {"patient": "Fatima Sheikh", "bed": "Mumbai IPD Bed 201 - SCM", "company": "Mumbai", "prac": "Dr. Neha Rao", "checkin_days_ago": 0, "checkout_days_ago": None, "status": "Admitted"},
    {"patient": "Suresh Pillai", "bed": "Bangalore IPD Bed 301 - SCB", "company": "Bangalore", "prac": "Dr. Suresh Iyer", "checkin_days_ago": 3, "checkout_days_ago": None, "status": "Admitted"},
    # scheduled, not yet admitted
    {"patient": "Emily Watson", "bed": None, "company": "Delhi", "prac": "Dr. Amit Sharma", "checkin_days_ago": None, "checkout_days_ago": None, "status": "Admission Scheduled", "schedule_in_days": 1},
    {"patient": "Priya Nair", "bed": None, "company": "Mumbai", "prac": "Dr. Neha Rao", "checkin_days_ago": None, "checkout_days_ago": None, "status": "Admission Scheduled", "schedule_in_days": 2}
]


def seed_inpatient_records():
    if not frappe.db.exists("Medical Department", "Panchakarma & Wellness"):
        frappe.get_doc({"doctype": "Medical Department", "department": "Panchakarma & Wellness"}).insert(ignore_permissions=True)

    for rec in INPATIENT_RECORDS:
        if frappe.db.exists("Inpatient Record", {"patient": rec["patient"], "primary_practitioner": rec["prac"]}):
            continue
        scheduled_date = frappe.utils.add_days(frappe.utils.today(), rec.get("schedule_in_days", -(rec["checkin_days_ago"] or 0)))
        ip = frappe.get_doc({
            "doctype": "Inpatient Record", "patient": rec["patient"], "scheduled_date": scheduled_date,
            "company": _COMPANY_MAP[rec["company"]], "medical_department": "Panchakarma & Wellness",
            "admission_service_unit_type": "Bed", "expected_length_of_stay": 5, "primary_practitioner": rec["prac"],
            # getdate(None) defaults to *today*, which is earlier than a future-scheduled
            # admission and fails validate_dates() unless both fields are set explicitly
            "expected_discharge": frappe.utils.add_days(scheduled_date, 5),
            "discharge_ordered_date": frappe.utils.add_days(scheduled_date, 5)
        })
        ip.insert(ignore_permissions=True)
        frappe.db.commit()

        if rec["status"] in ("Admitted", "Discharged") and rec["bed"]:
            if frappe.db.get_value("Healthcare Service Unit", rec["bed"], "occupancy_status") == "Vacant":
                check_in = frappe.utils.add_days(frappe.utils.now_datetime(), -rec["checkin_days_ago"])
                try:
                    ip.admit(rec["bed"], check_in)
                    frappe.db.commit()  # a later record's failed discharge() rolls back the WHOLE
                    # uncommitted transaction, not just its own statement — without committing here,
                    # that rollback silently un-admits patients processed earlier in this same loop
                except Exception:
                    frappe.db.rollback()
                    print(f"  Could not admit {rec['patient']} to {rec['bed']}, skipping.")
                    continue
                if rec["status"] == "Discharged":
                    try:
                        from healthcare.healthcare.doctype.inpatient_record.inpatient_record import check_out_inpatient
                        ip.reload()
                        # discharge() only flips status + discharge_datetime — it never frees the
                        # bed. check_out_inpatient() is the actual occupancy release (sets
                        # inpatient_occupancies.left/check_out and the service unit back to Vacant);
                        # it mutates the child rows in place so ip.save() must follow to persist them.
                        check_out_inpatient(ip)
                        ip.discharge_datetime = frappe.utils.add_days(frappe.utils.now_datetime(), -rec["checkout_days_ago"])
                        ip.save(ignore_permissions=True)
                        ip.discharge()
                        frappe.db.commit()
                    except Exception:
                        frappe.db.rollback()
                        frappe.db.set_value("Inpatient Record", ip.name, "status", "Discharged")
                        frappe.db.set_value("Healthcare Service Unit", rec["bed"], "occupancy_status", "Vacant")
                        frappe.db.commit()
    print(f"Seeded {len(INPATIENT_RECORDS)} Inpatient Record(s) — Admitted/Discharged/Admission Scheduled mix.")


# ============================================================================
# SECTION 6 — INVENTORY: Items, Stock Entries, Suppliers, Material Requests,
# Purchase Orders
# ============================================================================

PHARMACY_ITEMS = [
    {"code": "Sesame Oil (Til Tailam)", "group": "Oils & Herbal Products", "rate": 350.0, "uom": "Litre"},
    {"code": "Herbal Medicated Oil (Dhanwantharam)", "group": "Oils & Herbal Products", "rate": 650.0, "uom": "Litre"},
    {"code": "Coconut Oil - Cold Pressed", "group": "Oils & Herbal Products", "rate": 280.0, "uom": "Litre"},
    {"code": "Triphala Churna", "group": "Oils & Herbal Products", "rate": 220.0, "uom": "Kg"},
    {"code": "Ashwagandha Powder", "group": "Oils & Herbal Products", "rate": 300.0, "uom": "Kg"},
    {"code": "Mustard Powder (Udvartana Base)", "group": "Oils & Herbal Products", "rate": 180.0, "uom": "Kg"},
    {"code": "Cotton Rolls", "group": "Consumable", "rate": 60.0, "uom": "Nos"},
    {"code": "Latex Gloves (Pair)", "group": "Consumable", "rate": 15.0, "uom": "Nos"},
    {"code": "Disposable Bed Sheets", "group": "Consumable", "rate": 40.0, "uom": "Nos"},
    {"code": "Surgical Face Masks (Box of 50)", "group": "Consumable", "rate": 250.0, "uom": "Nos"}
]


def seed_item_masters():
    if not frappe.db.exists("Item Group", "Oils & Herbal Products"):
        frappe.get_doc({"doctype": "Item Group", "item_group_name": "Oils & Herbal Products", "parent_item_group": "All Item Groups", "is_group": 0}).insert(ignore_permissions=True)

    for it in PHARMACY_ITEMS:
        if not frappe.db.exists("Item", it["code"]):
            frappe.get_doc({
                "doctype": "Item", "item_code": it["code"], "item_name": it["code"], "item_group": it["group"],
                "stock_uom": it["uom"], "is_stock_item": 1, "is_sales_item": 1, "is_purchase_item": 1, "standard_rate": it["rate"]
            }).insert(ignore_permissions=True)

    if not frappe.db.exists("Item", "Consultation Fee"):
        frappe.get_doc({"doctype": "Item", "item_code": "Consultation Fee", "item_name": "Consultation Fee", "item_group": "Services",
                         "stock_uom": "Nos", "is_stock_item": 0, "is_sales_item": 1, "standard_rate": 500.0}).insert(ignore_permissions=True)
    if not frappe.db.exists("Item", "IPD Bed Charge (Per Day)"):
        frappe.get_doc({"doctype": "Item", "item_code": "IPD Bed Charge (Per Day)", "item_name": "IPD Bed Charge (Per Day)", "item_group": "Services",
                         "stock_uom": "Nos", "is_stock_item": 0, "is_sales_item": 1, "standard_rate": 2000.0}).insert(ignore_permissions=True)

    for code in ["Sesame Oil (Til Tailam)", "Cotton Rolls"]:
        item = frappe.get_doc("Item", code)
        for abbr in ["SCD", "SCM"]:
            wh = f"Pharmacy - {abbr}"
            if not any(r.warehouse == wh for r in item.reorder_levels):
                item.append("reorder_levels", {"warehouse": wh, "warehouse_reorder_level": 10, "warehouse_reorder_qty": 50, "material_request_type": "Purchase"})
        item.save(ignore_permissions=True)
    print(f"Seeded {len(PHARMACY_ITEMS)} pharmacy item(s) + 2 billing service items + reorder levels.")


def attach_item_images():
    """Set a category icon on every Item — oils, herbal powders, consumables,
    drugs, therapy services, and billing items each get their own — so item
    lists, POS, and the pharmacy screens don't show blank placeholders."""
    def icon_for(item_code, item_group):
        base = "/assets/ssw_wellness/images/"
        if "oil" in item_code.lower():
            return base + "item-oil.svg"
        if item_group == "Oils & Herbal Products":
            return base + "item-herbal.svg"
        if item_group == "Consumable":
            return base + "item-consumable.svg"
        if item_group == "Drug":
            return base + "item-drug.svg"
        if item_code in ("Consultation Fee", "IPD Bed Charge (Per Day)"):
            return base + "item-billing.svg"
        if item_group == "Services":
            return base + "item-therapy.svg"
        return None

    updated = 0
    for row in frappe.get_all("Item", fields=["name", "item_group", "image"]):
        icon = icon_for(row.name, row.item_group)
        if icon and row.image != icon:
            frappe.db.set_value("Item", row.name, "image", icon)
            updated += 1
    print(f"Set a category image on {updated} Item record(s).")


DRUG_ITEMS = ["Paracetamol 500mg", "Amoxicillin 250mg", "Ranitidine 150mg", "Diazepam 5mg"]


def seed_stock_entries():
    """Material Receipt (opening stock, all 3 centers), Material Issue (consumption),
    and Material Transfer (inter-warehouse) — covers all 3 real-world stock movement types."""
    stock_items = PHARMACY_ITEMS + [{"code": c, "rate": 5.0 if "Paracetamol" in c else 12.0} for c in DRUG_ITEMS]
    entries = []

    for abbr, company in [("SCD", "SSW Clinic Delhi"), ("SCM", "SSW Clinic Mumbai"), ("SCB", "SSW Clinic Bangalore")]:
        entries.append({
            "type": "Material Receipt", "company": company, "days_ago": 20,
            "items": [{"item_code": it["code"], "qty": 50, "t_warehouse": f"Pharmacy - {abbr}", "rate": it["rate"] * 0.6} for it in stock_items]
        })

    entries += [
        {"type": "Material Issue", "company": "SSW Clinic Delhi", "days_ago": 5,
         "items": [{"item_code": "Cotton Rolls", "qty": 20, "s_warehouse": "Pharmacy - SCD", "rate": 36.0},
                   {"item_code": "Latex Gloves (Pair)", "qty": 10, "s_warehouse": "Pharmacy - SCD", "rate": 9.0}]},
        {"type": "Material Transfer", "company": "SSW Clinic Delhi", "days_ago": 4,
         "items": [{"item_code": "Sesame Oil (Til Tailam)", "qty": 5, "s_warehouse": "Pharmacy - SCD", "t_warehouse": "Internal Store - SCD", "rate": 210.0}]},
        {"type": "Material Issue", "company": "SSW Clinic Mumbai", "days_ago": 3,
         "items": [{"item_code": "Paracetamol 500mg", "qty": 15, "s_warehouse": "Pharmacy - SCM", "rate": 3.0}]},
        {"type": "Material Transfer", "company": "SSW Clinic Mumbai", "days_ago": 2,
         "items": [{"item_code": "Coconut Oil - Cold Pressed", "qty": 3, "s_warehouse": "Pharmacy - SCM", "t_warehouse": "Internal Store - SCM", "rate": 168.0}]},
        {"type": "Material Receipt", "company": "SSW Clinic Delhi", "days_ago": 1,
         "items": [{"item_code": "Ashwagandha Powder", "qty": 20, "t_warehouse": "Pharmacy - SCD", "rate": 180.0}]},
        {"type": "Material Issue", "company": "SSW Clinic Bangalore", "days_ago": 1,
         "items": [{"item_code": "Disposable Bed Sheets", "qty": 8, "s_warehouse": "Pharmacy - SCB", "rate": 24.0}]}
    ]

    created = 0
    for e in entries:
        if frappe.db.exists("Stock Entry", {"stock_entry_type": e["type"], "company": e["company"], "posting_date": frappe.utils.add_days(frappe.utils.today(), -e["days_ago"])}):
            continue
        se = frappe.get_doc({
            "doctype": "Stock Entry", "stock_entry_type": e["type"], "company": e["company"],
            "posting_date": frappe.utils.add_days(frappe.utils.today(), -e["days_ago"]),
            "items": [{"item_code": i["item_code"], "qty": i["qty"], "uom": "Nos", "conversion_factor": 1,
                       "s_warehouse": i.get("s_warehouse"), "t_warehouse": i.get("t_warehouse"), "basic_rate": i["rate"]}
                      for i in e["items"]]
        })
        se.insert(ignore_permissions=True)
        se.submit()
        created += 1
    print(f"Seeded {created} Stock Entry record(s) (Material Receipt/Issue/Transfer across 3 centers).")


SUPPLIERS = [
    {"name": "Kerala Ayurveda Suppliers Pvt Ltd", "group": "Pharmaceutical", "type": "Company", "country": "India"},
    {"name": "Himalaya Herbal Distributors", "group": "Pharmaceutical", "type": "Company", "country": "India"},
    {"name": "Patanjali Wellness Wholesale", "group": "Distributor", "type": "Company", "country": "India"},
    {"name": "Dabur Ayurvedic Supplies", "group": "Pharmaceutical", "type": "Company", "country": "India"},
    {"name": "Sri Sri Tattva Trading Co.", "group": "Distributor", "type": "Company", "country": "India"},
    {"name": "MedPlus Pharma Distributors", "group": "Pharmaceutical", "type": "Company", "country": "India"},
    {"name": "Ramesh Oils & Naturals (Individual)", "group": "Local", "type": "Individual", "country": "India"},
    {"name": "Vaidya Herbal Exports", "group": "Distributor", "type": "Company", "country": "India"},
    {"name": "Consumables India Pvt Ltd", "group": "Local", "type": "Company", "country": "India"},
    {"name": "Global Surgical Supplies", "group": "Distributor", "type": "Company", "country": "India"}
]


def seed_suppliers():
    for s in SUPPLIERS:
        if not frappe.db.exists("Supplier", s["name"]):
            group = s["group"] if frappe.db.exists("Supplier Group", s["group"]) else "All Supplier Groups"
            frappe.get_doc({"doctype": "Supplier", "supplier_name": s["name"], "supplier_group": group, "supplier_type": s["type"], "country": s["country"]}).insert(ignore_permissions=True)
    print(f"Seeded {len(SUPPLIERS)} Supplier record(s).")


def seed_procurement():
    """10 Material Requests + 10 Purchase Orders across all 3 centers and multiple suppliers."""
    procurement_rows = [
        {"item": "Sesame Oil (Til Tailam)", "qty": 30, "rate": 210.0}, {"item": "Cotton Rolls", "qty": 200, "rate": 36.0},
        {"item": "Herbal Medicated Oil (Dhanwantharam)", "qty": 15, "rate": 390.0}, {"item": "Triphala Churna", "qty": 25, "rate": 132.0},
        {"item": "Latex Gloves (Pair)", "qty": 150, "rate": 9.0}, {"item": "Ashwagandha Powder", "qty": 20, "rate": 180.0},
        {"item": "Disposable Bed Sheets", "qty": 100, "rate": 24.0}, {"item": "Coconut Oil - Cold Pressed", "qty": 20, "rate": 168.0},
        {"item": "Paracetamol 500mg", "qty": 500, "rate": 3.0}, {"item": "Surgical Face Masks (Box of 50)", "qty": 30, "rate": 150.0}
    ]
    companies = [("SSW Clinic Delhi", "SCD"), ("SSW Clinic Mumbai", "SCM"), ("SSW Clinic Bangalore", "SCB")]
    suppliers = [s["name"] for s in SUPPLIERS]

    mr_count, po_count = 0, 0
    for i, row in enumerate(procurement_rows):
        company, abbr = companies[i % len(companies)]
        wh = f"Pharmacy - {abbr}"
        supplier = suppliers[i % len(suppliers)]
        schedule_date = frappe.utils.add_days(frappe.utils.today(), 7 + i)

        if not frappe.db.exists("Material Request", {"company": company, "schedule_date": schedule_date}):
            mr = frappe.get_doc({
                "doctype": "Material Request", "material_request_type": "Purchase", "company": company,
                "schedule_date": schedule_date,
                "items": [{"item_code": row["item"], "qty": row["qty"], "uom": "Nos", "schedule_date": schedule_date, "warehouse": wh}]
            })
            mr.insert(ignore_permissions=True)
            mr.submit()
            mr_count += 1
            mr_name = mr.name
        else:
            mr_name = None

        if not frappe.db.exists("Purchase Order", {"supplier": supplier, "company": company, "schedule_date": schedule_date}):
            po = frappe.get_doc({
                "doctype": "Purchase Order", "supplier": supplier, "company": company, "schedule_date": schedule_date,
                "items": [{"item_code": row["item"], "qty": row["qty"], "rate": row["rate"], "uom": "Nos",
                           "schedule_date": schedule_date, "warehouse": wh, "material_request": mr_name}]
            })
            po.insert(ignore_permissions=True)
            po.submit()
            po_count += 1
    print(f"Seeded {mr_count} Material Request(s) and {po_count} Purchase Order(s) across 3 centers.")


# ============================================================================
# SECTION 7 — POS, BILLING, CRM
# ============================================================================

def seed_pos_profiles():
    """One POS Profile per physical center (3) — a small clinic realistically runs
    one pharmacy counter per branch, not a double-digit count of POS terminals."""
    profiles = [
        {"name": "Delhi Pharmacy POS", "company": "SSW Clinic Delhi", "abbr": "SCD"},
        {"name": "Mumbai Pharmacy POS", "company": "SSW Clinic Mumbai", "abbr": "SCM"},
        {"name": "Bangalore Pharmacy POS", "company": "SSW Clinic Bangalore", "abbr": "SCB"}
    ]
    for p in profiles:
        if not frappe.db.exists("POS Profile", p["name"]):
            frappe.get_doc({
                "doctype": "POS Profile", "name": p["name"], "company": p["company"], "currency": "INR",
                "warehouse": f"Pharmacy - {p['abbr']}", "write_off_account": f"Write Off - {p['abbr']}",
                "write_off_cost_center": f"Main - {p['abbr']}", "write_off_limit": 0,
                "payments": [{"mode_of_payment": "Cash", "default": 1}]
            }).insert(ignore_permissions=True)
    print(f"Seeded {len(profiles)} POS Profile(s) (one per center).")


def seed_billing():
    """11 Sales Invoices: consultation (national/staff-discount/partner-discount/
    international tariff), therapy-session billing (3 centers), POS retail (2),
    IPD bed charge, and one deliberately-cancelled invoice for functional coverage."""
    from healthcare.healthcare.doctype.therapy_session.therapy_session import invoice_therapy_session

    def make_invoice(customer, company, items, posting_date=None, is_pos=0, pos_profile=None, patient=None, practitioner=None):
        posting_date = posting_date or frappe.utils.today()
        si = frappe.get_doc({
            "doctype": "Sales Invoice", "customer": customer, "company": company, "posting_date": posting_date,
            "due_date": posting_date, "set_posting_time": 1, "patient": patient, "ref_practitioner": practitioner,
            "is_pos": is_pos, "pos_profile": pos_profile, "items": items
        })
        si.set_missing_values()
        si.due_date = posting_date
        if is_pos:
            si.payments = []
            si.append("payments", {"mode_of_payment": "Cash", "amount": si.grand_total})
        si.insert(ignore_permissions=True)
        si.submit()
        return si

    created = 0

    consultations = [
        {"patient": "Rajesh Kumar", "prac": "Dr. Amit Sharma", "company": "SSW Clinic Delhi", "rate": 500.0},
        {"patient": "Meera Sen", "prac": "Dr. Neha Rao", "company": "SSW Clinic Mumbai", "rate": 500.0},
        {"patient": "Karan Malhotra", "prac": "Dr. Ravi Menon", "company": "SSW Clinic Bangalore", "rate": 500.0},
        {"patient": "Emily Watson", "prac": "Dr. Amit Sharma", "company": "SSW Clinic Delhi", "rate": 1000.0}
    ]
    for c in consultations:
        customer = frappe.db.get_value("Patient", c["patient"], "customer")
        if customer and not frappe.db.exists("Sales Invoice", {"customer": customer, "company": c["company"], "patient": c["patient"]}):
            make_invoice(customer, c["company"], [{"item_code": "Consultation Fee", "qty": 1, "rate": c["rate"]}], patient=c["patient"], practitioner=c["prac"])
            created += 1

    for session_patient in ["Rajesh Kumar", "Meera Sen", "Suresh Pillai"]:
        session_name = frappe.db.get_value("Therapy Session", {"patient": session_patient, "invoiced": 0}, "name")
        if session_name:
            try:
                si = invoice_therapy_session(source_name=session_name)
                si.insert(ignore_permissions=True)
                si.submit()
                created += 1
            except Exception:
                frappe.log_error(message=frappe.get_traceback(), title="Therapy Session Invoicing Error")

    pos_sales = [
        {"patient": "Rajesh Kumar", "company": "SSW Clinic Delhi", "profile": "Delhi Pharmacy POS",
         "items": [{"item_code": "Paracetamol 500mg", "qty": 2, "rate": 5.0}, {"item_code": "Cotton Rolls", "qty": 1, "rate": 60.0}]},
        {"patient": "Karan Malhotra", "company": "SSW Clinic Bangalore", "profile": "Bangalore Pharmacy POS",
         "items": [{"item_code": "Coconut Oil - Cold Pressed", "qty": 1, "rate": 280.0}, {"item_code": "Triphala Churna", "qty": 1, "rate": 220.0}]}
    ]
    for p in pos_sales:
        customer = frappe.db.get_value("Patient", p["patient"], "customer")
        if customer and not frappe.db.exists("Sales Invoice", {"customer": customer, "pos_profile": p["profile"]}):
            make_invoice(customer, p["company"], p["items"], is_pos=1, pos_profile=p["profile"])
            created += 1

    john_customer = frappe.db.get_value("Patient", "John Doe", "customer")
    if john_customer and not frappe.db.exists("Sales Invoice", {"customer": john_customer, "company": "SSW Clinic Delhi", "patient": "John Doe"}):
        make_invoice(john_customer, "SSW Clinic Delhi", [{"item_code": "IPD Bed Charge (Per Day)", "qty": 2, "rate": 1800.0}], patient="John Doe", practitioner="Dr. Amit Sharma")
        created += 1

    # A deliberately cancelled invoice — demonstrates the cancel/void flow, e.g. a
    # duplicate billing entry that was voided during front-office reconciliation.
    deepak_customer = frappe.db.get_value("Patient", "Deepak Chopra", "customer")
    if deepak_customer and not frappe.db.exists("Sales Invoice", {"customer": deepak_customer, "docstatus": 2}):
        stray = make_invoice(deepak_customer, "SSW Clinic Delhi", [{"item_code": "Consultation Fee", "qty": 1, "rate": 500.0}], patient="Deepak Chopra", practitioner="Dr. Amit Sharma")
        stray.cancel()
        created += 1

    print(f"Seeded {created} Sales Invoice record(s) (consultation/therapy/POS/IPD/cancelled).")


LEADS = [
    {"name": "Ananya Iyer", "email": "ananya.iyer@gmail.local", "mobile": "9812345670", "status": "Open", "company": "SSW Clinic Delhi"},
    {"name": "Vikas Malhotra", "email": "vikas.malhotra@gmail.local", "mobile": "9812345671", "status": "Replied", "company": "SSW Clinic Mumbai"},
    {"name": "Divya Menon", "email": "divya.menon@gmail.local", "mobile": "9812345672", "status": "Interested", "company": "SSW Clinic Bangalore"},
    {"name": "Rohit Kapoor", "email": "rohit.kapoor@gmail.local", "mobile": "9812345673", "status": "Lead", "company": "SSW Clinic Delhi"},
    {"name": "Sunita Rao", "email": "sunita.rao@gmail.local", "mobile": "9812345674", "status": "Converted", "company": "SSW Clinic Mumbai"},
    {"name": "Farhan Ali", "email": "farhan.ali@gmail.local", "mobile": "9812345675", "status": "Quotation", "company": "SSW Clinic Delhi"},
    {"name": "Neha Gupta", "email": "neha.gupta@gmail.local", "mobile": "9812345676", "status": "Lost Quotation", "company": "SSW Clinic Bangalore"},
    {"name": "Arvind Rajan", "email": "arvind.rajan@gmail.local", "mobile": "9812345677", "status": "Do Not Contact", "company": "SSW Clinic Mumbai"},
    {"name": "Kavya Shetty", "email": "kavya.shetty@gmail.local", "mobile": "9812345678", "status": "Open", "company": "SSW Clinic Bangalore"},
    {"name": "Manoj Tiwari", "email": "manoj.tiwari@gmail.local", "mobile": "9812345679", "status": "Interested", "company": "SSW Clinic Delhi"}
]


def seed_crm():
    lead_names = {}
    for lead in LEADS:
        if not frappe.db.exists("Lead", {"lead_name": lead["name"]}):
            doc = frappe.get_doc({
                "doctype": "Lead", "lead_name": lead["name"], "email_id": lead["email"], "mobile_no": lead["mobile"],
                "status": lead["status"], "company_name": lead["company"]
            })
            doc.insert(ignore_permissions=True)
            lead_names[lead["name"]] = doc.name
        else:
            lead_names[lead["name"]] = frappe.db.get_value("Lead", {"lead_name": lead["name"]}, "name")
    print(f"Seeded {len(LEADS)} Lead record(s) across all status stages.")

    opp_statuses = ["Open", "Quotation", "Converted", "Lost", "Replied", "Closed", "Open", "Quotation", "Converted", "Open"]
    opp_count = 0
    for i, lead in enumerate(LEADS):
        if frappe.db.exists("Opportunity", {"party_name": lead_names[lead["name"]]}):
            continue
        frappe.get_doc({
            "doctype": "Opportunity", "opportunity_from": "Lead", "party_name": lead_names[lead["name"]],
            "opportunity_type": "Sales", "company": lead["company"], "contact_email": lead["email"],
            "status": opp_statuses[i], "transaction_date": frappe.utils.today()
        }).insert(ignore_permissions=True)
        opp_count += 1
    print(f"Seeded {opp_count} Opportunity record(s) across all pipeline stages.")

    campaigns = [
        {"name": "SSW Monsoon Wellness Camp 2026", "desc": "Seasonal Panchakarma detox and wellness outreach camp across all 3 centers."},
        {"name": "Corporate Employee Wellness Tie-up", "desc": "Discounted Panchakarma packages for partner-company employees."},
        {"name": "Winter Immunity Boost Package", "desc": "Seasonal immunity-focused Ayurvedic package promotion."},
        {"name": "Referral Rewards Program 2026", "desc": "Existing patients referring new patients receive a treatment credit."},
        {"name": "International Patient Outreach", "desc": "Targeted outreach to international wellness tourists via travel partners."},
        {"name": "Social Media Awareness Drive", "desc": "Instagram/Facebook campaign highlighting Panchakarma success stories."},
        {"name": "Senior Citizen Joint Care Camp", "desc": "Free joint-health screening camp for senior citizens, upsell to Kati Basti/Udvartana."},
        {"name": "Teacher's Day Wellness Offer", "desc": "Special discounted consultations for FT/PT Teacher patient category."},
        {"name": "New Center Launch — Bangalore", "desc": "Local outreach campaign to build initial patient base for the Bangalore center."},
        {"name": "Print & Radio Ad Campaign Q3", "desc": "Local print and radio advertising push across all 3 cities."}
    ]
    for c in campaigns:
        if not frappe.db.exists("Campaign", c["name"]):
            frappe.get_doc({"doctype": "Campaign", "campaign_name": c["name"], "description": c["desc"]}).insert(ignore_permissions=True)
    print(f"Seeded {len(campaigns)} Campaign record(s).")


# ============================================================================
# SECTION 8 — DASHBOARD, WHITELISTED APIs (webform / doctor grid / tests)
# ============================================================================

@frappe.whitelist()
def get_therapist_capacity_data(from_date, to_date, company=None):
    """Return therapist utilization data for the dashboard page."""
    import datetime as _dt
    company_filter = "AND ts.company = %(company)s" if company else ""

    per_therapist = frappe.db.sql("""
        SELECT
            ts.practitioner,
            hp.practitioner_name,
            hp.ssw_therapist_availability,
            hp.gender,
            hp.ssw_skill_set,
            hp.incentive_rate,
            COUNT(*)                                     AS total_sessions,
            ROUND(SUM(ts.duration) / 60.0, 1)           AS total_hours,
            GROUP_CONCAT(DISTINCT ts.therapy_type)       AS therapy_types_list
        FROM `tabTherapy Session` ts
        INNER JOIN `tabHealthcare Practitioner` hp ON hp.name = ts.practitioner
        WHERE ts.docstatus = 1
          AND ts.start_date BETWEEN %(from_date)s AND %(to_date)s
          {company_filter}
        GROUP BY ts.practitioner
        ORDER BY total_sessions DESC
    """.format(company_filter=company_filter), {
        "from_date": from_date, "to_date": to_date, "company": company or ""
    }, as_dict=True)

    by_therapy_type = frappe.db.sql("""
        SELECT
            ts.therapy_type,
            COUNT(*)                           AS total_sessions,
            ROUND(SUM(ts.duration) / 60.0, 1) AS total_hours
        FROM `tabTherapy Session` ts
        WHERE ts.docstatus = 1
          AND ts.start_date BETWEEN %(from_date)s AND %(to_date)s
          {company_filter}
        GROUP BY ts.therapy_type
        ORDER BY total_sessions DESC
    """.format(company_filter=company_filter), {
        "from_date": from_date, "to_date": to_date, "company": company or ""
    }, as_dict=True)

    daily_trend = frappe.db.sql("""
        SELECT
            ts.start_date  AS date,
            COUNT(*)       AS sessions
        FROM `tabTherapy Session` ts
        WHERE ts.docstatus = 1
          AND ts.start_date BETWEEN %(from_date)s AND %(to_date)s
          {company_filter}
        GROUP BY ts.start_date
        ORDER BY ts.start_date
    """.format(company_filter=company_filter), {
        "from_date": from_date, "to_date": to_date, "company": company or ""
    }, as_dict=True)

    from_dt = frappe.utils.getdate(from_date)
    to_dt = frappe.utils.getdate(to_date)
    work_days = sum(1 for i in range((to_dt - from_dt).days + 1) if (from_dt + _dt.timedelta(i)).weekday() < 5)

    capacity_map = {"Full Time": 8, "Part Time": 4, "On Call": 4}
    for row in per_therapist:
        daily_cap = capacity_map.get(row.ssw_therapist_availability, 8)
        total_cap = work_days * daily_cap
        row.capacity_hours = total_cap
        row.utilization_pct = round((row.total_hours / total_cap) * 100, 1) if total_cap else 0.0

    return {
        "per_therapist": per_therapist,
        "by_therapy_type": by_therapy_type,
        "daily_trend": [{"date": str(r.date), "sessions": r.sessions} for r in daily_trend],
        "work_days": work_days,
        "meta": {
            "from_date": from_date, "to_date": to_date,
            "total_sessions": sum(r.total_sessions for r in per_therapist),
            "total_hours": round(sum(r.total_hours for r in per_therapist), 1),
            "active_therapists": len(per_therapist)
        }
    }


def create_therapist_capacity_dashboard():
    """Native Frappe Dashboard with Number Cards and Charts for therapist utilization."""
    import json

    number_cards = [
        {"name": "SSW Total Therapy Sessions", "label": "Total Therapy Sessions", "document_type": "Therapy Session",
         "function": "Count", "filters_json": json.dumps([["Therapy Session", "docstatus", "=", 1]]), "color": "#5e64ff"},
        {"name": "SSW Active Therapists", "label": "Active Therapists", "document_type": "Healthcare Practitioner",
         "function": "Count", "filters_json": json.dumps([["Healthcare Practitioner", "ssw_practitioner_type", "in", ["Therapist", "Both"]]]), "color": "#0891b2"},
        {"name": "SSW Therapy Plans Active", "label": "Active Therapy Plans", "document_type": "Therapy Plan",
         "function": "Count", "filters_json": json.dumps([["Therapy Plan", "docstatus", "=", 1]]), "color": "#7c3aed"}
    ]
    for card in number_cards:
        if not frappe.db.exists("Number Card", card["name"]):
            frappe.get_doc({"doctype": "Number Card", "name": card["name"], "label": card["label"], "document_type": card["document_type"],
                             "function": card["function"], "filters_json": card["filters_json"], "color": card["color"], "is_public": 1}).insert(ignore_permissions=True)

    dashboard_charts = [
        {"chart_name": "SSW Sessions by Therapist", "chart_type": "Group By", "document_type": "Therapy Session", "group_by_type": "Count",
         "group_by_based_on": "practitioner", "number_of_groups": 10, "filters_json": json.dumps([["Therapy Session", "docstatus", "=", 1]]),
         "type": "Bar", "color": "#5e64ff", "is_public": 1},
        {"chart_name": "SSW Sessions by Therapy Type", "chart_type": "Group By", "document_type": "Therapy Session", "group_by_type": "Count",
         "group_by_based_on": "therapy_type", "number_of_groups": 10, "filters_json": json.dumps([["Therapy Session", "docstatus", "=", 1]]),
         "type": "Donut", "color": "#7c3aed", "is_public": 1},
        {"chart_name": "SSW Daily Session Trend", "chart_type": "Sum", "document_type": "Therapy Session", "based_on": "start_date",
         "value_based_on": "duration", "filters_json": json.dumps([["Therapy Session", "docstatus", "=", 1]]), "type": "Line", "color": "#0891b2", "is_public": 1}
    ]
    for chart in dashboard_charts:
        if not frappe.db.exists("Dashboard Chart", chart["chart_name"]):
            frappe.get_doc({"doctype": "Dashboard Chart", **chart}).insert(ignore_permissions=True)

    frappe.db.commit()

    nc_total = frappe.db.get_value("Number Card", {"label": "Total Therapy Sessions"}, "name")
    nc_active = frappe.db.get_value("Number Card", {"label": "Active Therapists"}, "name")
    nc_plans = frappe.db.get_value("Number Card", {"label": "Active Therapy Plans"}, "name")
    dashboard_cards = [{"card": nc} for nc in [nc_total, nc_active, nc_plans] if nc]

    if not frappe.db.exists("Dashboard", "Therapist Utilization"):
        frappe.get_doc({
            "doctype": "Dashboard", "dashboard_name": "Therapist Utilization", "is_default": 0, "is_public": 1,
            "charts": [{"chart": "SSW Sessions by Therapist", "width": "Half"}, {"chart": "SSW Sessions by Therapy Type", "width": "Half"},
                       {"chart": "SSW Daily Session Trend", "width": "Full"}],
            "cards": dashboard_cards
        }).insert(ignore_permissions=True)


def apply_patient_category_discount(doc, method=None):
    if getattr(doc, "patient", None):
        patient_category = frappe.db.get_value("Patient", doc.patient, "patient_category")
        if patient_category:
            discount_percent = frappe.db.get_value("Patient Category", patient_category, "discount_percent")
            if discount_percent:
                for item in doc.items:
                    item.discount_percentage = discount_percent


@frappe.whitelist(allow_guest=True)
def get_available_doctors(company):
    """Doctors actually scheduled at the given center — same Practitioner ->
    Schedule -> Service Unit -> Company chain used by the Doctor Schedule Grid,
    so the registration form only ever offers a doctor who's really there."""
    doctor_names = frappe.get_all("Healthcare Practitioner", filters={"ssw_practitioner_type": ["in", ["Doctor", "Both"]]}, pluck="name")
    if not doctor_names:
        return []
    return frappe.db.sql("""
        SELECT DISTINCT hp.name, hp.practitioner_name
        FROM `tabHealthcare Practitioner` hp
        INNER JOIN `tabPractitioner Service Unit Schedule` pss ON pss.parent = hp.name
        INNER JOIN `tabHealthcare Service Unit` hsu ON hsu.name = pss.service_unit
        WHERE hp.name IN %(doctors)s AND hsu.company = %(company)s
        ORDER BY hp.practitioner_name
    """, {"doctors": doctor_names, "company": company}, as_dict=True)


@frappe.whitelist(allow_guest=True)
def register_patient(**kwargs):
    try:
        args = frappe.local.form_dict
        first_name = args.get("first_name") or kwargs.get("first_name")
        last_name = args.get("last_name") or kwargs.get("last_name")
        sex = args.get("sex") or kwargs.get("sex")
        email = args.get("email") or kwargs.get("email")
        mobile_no = args.get("mobile_no") or kwargs.get("mobile_no")
        patient_category = args.get("patient_category") or kwargs.get("patient_category") or "Other"
        tariff_type = args.get("tariff_type") or kwargs.get("tariff_type") or "National"
        admission_type = args.get("admission_type") or kwargs.get("admission_type") or "OPD"
        appointment_date = args.get("appointment_date") or kwargs.get("appointment_date")
        appointment_time = args.get("appointment_time") or kwargs.get("appointment_time")
        company = args.get("company") or kwargs.get("company")
        practitioner = args.get("practitioner") or kwargs.get("practitioner")

        if not (first_name and last_name and sex and email):
            return {"status": "error", "message": "Missing required fields: first_name, last_name, sex, and email are mandatory."}

        if not company or not frappe.db.exists("Company", company):
            return {"status": "error", "message": "Please choose a valid center."}

        # An appointment is created the moment an OPD patient registers, so the slot
        # and doctor they picked are mandatory here too — the form only requires/
        # sends these for OPD, but re-validate server-side rather than trusting the client.
        if admission_type == "OPD":
            if not (appointment_date and appointment_time):
                return {"status": "error", "message": "Please choose a preferred appointment date and time."}
            if frappe.utils.getdate(appointment_date) < frappe.utils.getdate(frappe.utils.today()):
                return {"status": "error", "message": "Appointment date cannot be in the past."}
            if not practitioner or not frappe.db.exists("Healthcare Practitioner", practitioner):
                return {"status": "error", "message": "Please choose a doctor."}
            if not any(d.name == practitioner for d in get_available_doctors(company)):
                return {"status": "error", "message": "That doctor is not available at the selected center. Please pick again."}

        if frappe.db.exists("Patient", {"email": email}):
            return {"status": "error", "message": f"Patient with email {email} already exists."}

        patient = frappe.get_doc({
            "doctype": "Patient", "first_name": first_name, "last_name": last_name, "sex": sex, "email": email,
            "mobile": mobile_no, "patient_category": patient_category, "tariff_type": tariff_type,
            "ssw_admission_type": admission_type, "company": company
        })
        patient.insert(ignore_permissions=True)

        if admission_type == "OPD":
            practitioner_name = frappe.db.get_value("Healthcare Practitioner", practitioner, "practitioner_name")
            appointment = frappe.get_doc({
                "doctype": "Patient Appointment", "patient": patient.name, "appointment_date": appointment_date,
                "appointment_time": appointment_time,
                "appointment_type": "Consultation", "appointment_for": "Practitioner", "practitioner": practitioner,
                "status": "Scheduled", "company": company
            })
            appointment.insert(ignore_permissions=True)
            return {"status": "success", "message": f"Patient registered successfully for OPD. Appointment scheduled with {practitioner_name} on {appointment_date} at {appointment_time}."}
        else:
            inpatient = frappe.get_doc({"doctype": "Inpatient Record", "patient": patient.name, "scheduled_date": frappe.utils.today(),
                                         "status": "Admitted", "company": company})
            inpatient.insert(ignore_permissions=True)
            return {"status": "success", "message": "Patient registered and admitted to IPD successfully. Inpatient record created."}

    except Exception as e:
        frappe.log_error(message=frappe.get_traceback(), title="Patient Web Registration Error")
        return {"status": "error", "message": str(e)}


@frappe.whitelist(allow_guest=True)
def book_appointment(patient, practitioner, appointment_date, appointment_time, company, appointment_type="Consultation"):
    try:
        appointment = frappe.get_doc({
            "doctype": "Patient Appointment", "patient": patient, "practitioner": practitioner, "company": company,
            "appointment_date": appointment_date, "appointment_time": appointment_time, "appointment_type": appointment_type,
            "appointment_for": "Practitioner", "status": "Scheduled"
        })
        appointment.insert(ignore_permissions=True)
        return {"status": "success", "message": f"Appointment {appointment.name} booked successfully.", "appointment_id": appointment.name}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@frappe.whitelist(allow_guest=True)
def reschedule_appointment(appointment_id, new_date, new_time):
    try:
        appointment = frappe.get_doc("Patient Appointment", appointment_id)
        if appointment.status == "Cancelled":
            return {"status": "error", "message": "Cannot reschedule a cancelled appointment."}
        appointment.appointment_date = new_date
        appointment.appointment_time = new_time
        appointment.save(ignore_permissions=True)
        return {"status": "success", "message": f"Appointment {appointment_id} rescheduled to {new_date} at {new_time} successfully."}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@frappe.whitelist(allow_guest=True)
def cancel_appointment_api(appointment_id):
    try:
        from healthcare.healthcare.doctype.patient_appointment.patient_appointment import cancel_appointment
        frappe.db.set_value("Patient Appointment", appointment_id, "status", "Cancelled")
        cancel_appointment(appointment_id)
        return {"status": "success", "message": f"Appointment {appointment_id} cancelled successfully."}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def test_appointments():
    print("Verifying appointment book, reschedule, and cancel workflows...")
    patient = frappe.db.get_value("Patient", {"patient_name": "Rajesh Kumar"}, "name")
    practitioner = frappe.db.get_value("Healthcare Practitioner", {"practitioner_name": "Amit Sharma"}, "name")

    book_res = book_appointment(patient=patient, practitioner=practitioner,
                                 appointment_date=frappe.utils.add_days(frappe.utils.today(), 3), appointment_time="17:00:00", company="SSW Clinic Delhi")
    assert book_res["status"] == "success", f"Booking failed: {book_res['message']}"
    app_id = book_res["appointment_id"]

    resch_res = reschedule_appointment(appointment_id=app_id, new_date=frappe.utils.add_days(frappe.utils.today(), 4), new_time="17:30:00")
    assert resch_res["status"] == "success", f"Rescheduling failed: {resch_res['message']}"

    cancel_res = cancel_appointment_api(appointment_id=app_id)
    assert cancel_res["status"] == "success", f"Cancellation failed: {cancel_res['message']}"
    print("Programmatic appointment workflows verification SUCCESS!")


def test_discount():
    patient = frappe.db.get_value("Patient", {"patient_name": "Meera Sen"}, "name")
    assert patient, "Meera Sen patient not found!"
    doc = frappe.get_doc({
        "doctype": "Sales Invoice", "company": "SSW Clinic Mumbai", "patient": patient, "posting_date": frappe.utils.today(),
        "items": [{"item_code": "Abhyanga", "qty": 1, "rate": 1000.0}]
    })
    if not doc.customer:
        doc.customer = frappe.db.get_value("Customer", {"company": "SSW Clinic Mumbai"}) or frappe.get_doc({
            "doctype": "Customer", "customer_name": "Mumbai Mock Customer", "customer_group": "Individual", "territory": "India"
        }).insert(ignore_permissions=True).name
    apply_patient_category_discount(doc)
    assert doc.items[0].discount_percentage == 25.0, "Discount was not applied correctly!"
    print("Programmatic discount verification SUCCESS!")


# Shared status → color mapping so the Patient Appointment calendar view and the
# Doctor Schedule Grid page render appointments consistently.
APPOINTMENT_STATUS_COLORS = {
    "Open": "#2490ef", "Scheduled": "#2490ef", "Confirmed": "#7c3aed",
    "Checked In": "#16a34a", "Checked Out": "#0d9488", "Closed": "#64748b",
    "Cancelled": "#dc2626", "No Show": "#d97706"
}


@frappe.whitelist()
def get_appointment_calendar_events(start, end, filters=None, **kwargs):
    # frappe.views.Calendar's get_args() also sends field_map/fields/doctype — accept
    # and ignore them via **kwargs rather than erroring on unexpected arguments.
    """Calendar-view events for Patient Appointment, overriding Healthcare's
    stock get_events(): adds a real end-time (start + duration, so events are
    sized correctly on the calendar instead of collapsing to a point), a richer
    title (patient + practitioner + status), and colors by status rather than
    by Appointment Type (front office cares more about Confirmed/Checked-In/
    Cancelled than which appointment type it is)."""
    from frappe.desk.calendar import get_event_conditions
    from frappe.desk.reportview import build_match_conditions

    conditions = get_event_conditions("Patient Appointment", filters)
    match_conditions = build_match_conditions("Patient Appointment")
    if match_conditions:
        conditions += " and " + match_conditions

    # get_event_conditions() qualifies columns with the full table name
    # ("tabPatient Appointment.fieldname"), so this query must NOT alias the
    # table — an alias like "pa" makes those conditions reference a table name
    # that isn't in the FROM clause ("Unknown column" error).
    rows = frappe.db.sql(f"""
        SELECT
            `tabPatient Appointment`.name, `tabPatient Appointment`.patient_name,
            `tabPatient Appointment`.practitioner_name, `tabPatient Appointment`.status,
            `tabPatient Appointment`.duration,
            TIMESTAMP(`tabPatient Appointment`.appointment_date, `tabPatient Appointment`.appointment_time) AS start_dt
        FROM `tabPatient Appointment`
        WHERE `tabPatient Appointment`.appointment_date BETWEEN %(start)s AND %(end)s
          AND `tabPatient Appointment`.docstatus < 2
          {conditions}
    """, {"start": start, "end": end}, as_dict=True)

    events = []
    for r in rows:
        duration = r.duration or 30
        events.append({
            "name": r.name,
            "title": f"{r.patient_name} — {r.practitioner_name or 'Unassigned'} ({r.status})",
            "start": r.start_dt,
            "end": frappe.utils.add_to_date(r.start_dt, minutes=duration) if r.start_dt else None,
            "status": r.status,
            "color": APPOINTMENT_STATUS_COLORS.get(r.status, "#2490ef"),
            # Frappe's calendar.js prepare_events() falls back to the *string*
            # field_map.allDay ("allDay") when this key is missing, which is
            # truthy in JS — every event silently becomes an all-day event and
            # gets dumped in the all-day row instead of the actual time slot.
            "allDay": 0
        })
    return events


@frappe.whitelist()
def get_grid_data(date, company=None, practitioner=None):
    import datetime

    # Healthcare Practitioner has no direct "company" field — a doctor belongs to a
    # center through their Practitioner Schedule -> Healthcare Service Unit -> Company
    # chain. Three modes: a specific practitioner (ignores company — shows just that
    # doctor regardless of center), a specific company (all its doctors), or neither
    # (every doctor system-wide) — so the page is never limited to whichever center
    # happens to have the most doctors.
    if practitioner:
        doctors = frappe.db.sql("""
            SELECT hp.name, hp.practitioner_name, MIN(hsu.company) AS company
            FROM `tabHealthcare Practitioner` hp
            LEFT JOIN `tabPractitioner Service Unit Schedule` pss ON pss.parent = hp.name
            LEFT JOIN `tabHealthcare Service Unit` hsu ON hsu.name = pss.service_unit
            WHERE hp.name = %(practitioner)s
            GROUP BY hp.name
        """, {"practitioner": practitioner}, as_dict=True)
    else:
        doctor_names = frappe.get_all("Healthcare Practitioner", filters={"ssw_practitioner_type": ["in", ["Doctor", "Both"]]}, pluck="name")
        doctors = []
        if doctor_names:
            company_filter = "AND hsu.company = %(company)s" if company else ""
            doctors = frappe.db.sql(f"""
                SELECT hp.name, hp.practitioner_name, MIN(hsu.company) AS company
                FROM `tabHealthcare Practitioner` hp
                INNER JOIN `tabPractitioner Service Unit Schedule` pss ON pss.parent = hp.name
                INNER JOIN `tabHealthcare Service Unit` hsu ON hsu.name = pss.service_unit
                WHERE hp.name IN %(doctors)s {company_filter}
                GROUP BY hp.name
                ORDER BY hp.practitioner_name
            """, {"doctors": doctor_names, "company": company}, as_dict=True)

    appt_filters = {"appointment_date": date, "status": ["not in", ["Cancelled"]]}
    if practitioner:
        appt_filters["practitioner"] = practitioner
    elif company:
        appt_filters["company"] = company
    appointments = frappe.get_all("Patient Appointment",
        filters=appt_filters,
        fields=["name", "patient", "patient_name", "practitioner", "appointment_time", "duration", "status"]
    )
    for a in appointments:
        a["color"] = APPOINTMENT_STATUS_COLORS.get(a["status"], "#2490ef")

    slots = []
    current_time = datetime.datetime.strptime("09:00:00", "%H:%M:%S")
    end_time = datetime.datetime.strptime("17:00:00", "%H:%M:%S")
    while current_time <= end_time:
        slots.append(current_time.strftime("%H:%M:%S"))
        current_time += datetime.timedelta(minutes=30)

    return {"doctors": doctors, "appointments": appointments, "slots": slots, "day_start": "09:00:00", "day_end": "17:00:00"}


SSW_WORKSPACE_SHORTCUTS = [
    ("Patient", "DocType", "Patient", "users"),
    ("Patient Appointment", "DocType", "Patient Appointment", "calendar"),
    ("Doctor Schedule Grid", "Page", "doctor_schedule_grid", "calendar"),
    ("Therapist Utilization Dashboard", "Page", "therapist_utilization", "dashboard"),
    ("Sales Invoice", "DocType", "Sales Invoice", "small-file"),
    ("Inpatient Record", "DocType", "Inpatient Record", "hospital"),
]

SSW_WORKSPACE_CARDS = [
    ("Patient Management", [
        ("Patient", "DocType", "Patient"),
        ("Patient Category", "DocType", "Patient Category"),
        ("Patient Appointment", "DocType", "Patient Appointment"),
        ("Patient Encounter", "DocType", "Patient Encounter"),
        ("Patient Assessment", "DocType", "Patient Assessment"),
        ("Clinical Note", "DocType", "Clinical Note"),
    ]),
    ("Therapy & Panchakarma", [
        ("Therapy Type", "DocType", "Therapy Type"),
        ("Therapy Plan Template", "DocType", "Therapy Plan Template"),
        ("Therapy Plan", "DocType", "Therapy Plan"),
        ("Therapy Session", "DocType", "Therapy Session"),
        ("SSW Treatment Master", "DocType", "SSW Treatment Master"),
        ("SSW Therapist Skill", "DocType", "SSW Therapist Skill"),
    ]),
    ("Practitioners & Facility", [
        ("Healthcare Practitioner", "DocType", "Healthcare Practitioner"),
        ("Practitioner Schedule", "DocType", "Practitioner Schedule"),
        ("Healthcare Service Unit", "DocType", "Healthcare Service Unit"),
        ("Inpatient Record", "DocType", "Inpatient Record"),
        ("Medical Department", "DocType", "Medical Department"),
    ]),
    ("Inventory & Pharmacy", [
        ("Item", "DocType", "Item"),
        ("Stock Entry", "DocType", "Stock Entry"),
        ("Supplier", "DocType", "Supplier"),
        ("Material Request", "DocType", "Material Request"),
        ("Purchase Order", "DocType", "Purchase Order"),
    ]),
    ("Finance & POS", [
        ("Sales Invoice", "DocType", "Sales Invoice"),
        ("POS Profile", "DocType", "POS Profile"),
        ("Customer", "DocType", "Customer"),
    ]),
    ("CRM & Outreach", [
        ("Lead", "DocType", "Lead"),
        ("Opportunity", "DocType", "Opportunity"),
        ("Campaign", "DocType", "Campaign"),
    ]),
    ("Dashboards & Tools", [
        ("Doctor Schedule Grid", "Page", "doctor_schedule_grid"),
        ("Therapist Utilization Dashboard", "Page", "therapist_utilization"),
    ]),
]


def create_ssw_workspace():
    """One workspace consolidating every doctype/page built across this project —
    replaces Frappe's bare auto-generated module sidebar with organized shortcuts
    + cards, matching the standard Workspace layout convention (see the built-in
    'Healthcare' workspace for the same content-block structure)."""
    import json

    if frappe.db.exists("Workspace", "Ssw Wellness"):
        frappe.delete_doc("Workspace", "Ssw Wellness", ignore_permissions=True, force=True)

    blocks = []
    idx = [0]

    def next_id():
        idx[0] += 1
        return f"ssw-blk-{idx[0]}"

    def add_block(block_type, data):
        blocks.append({"id": next_id(), "type": block_type, "data": data})

    add_block("header", {"text": '<span class="h4">Your Shortcuts</span>', "col": 12})
    for label, _type, _target, _icon in SSW_WORKSPACE_SHORTCUTS:
        add_block("shortcut", {"shortcut_name": label, "col": 4})

    add_block("spacer", {"col": 12})
    add_block("header", {"text": '<span class="h4">Modules</span>', "col": 12})
    for card_name, _rows in SSW_WORKSPACE_CARDS:
        add_block("card", {"card_name": card_name, "col": 4})

    shortcuts = [
        {"label": label, "type": _type, "link_to": target, "icon": icon}
        for label, _type, target, icon in SSW_WORKSPACE_SHORTCUTS
    ]

    links = []
    for card_name, rows in SSW_WORKSPACE_CARDS:
        links.append({"type": "Card Break", "label": card_name})
        for label, link_type, target in rows:
            links.append({"type": "Link", "label": label, "link_type": link_type, "link_to": target})

    frappe.get_doc({
        "doctype": "Workspace",
        "name": "Ssw Wellness",
        "label": "Ssw Wellness",
        "title": "Ssw Wellness",
        "module": "Ssw Wellness",
        "type": "Workspace",
        "public": 1,
        "is_hidden": 0,
        "icon": "hospital",
        "content": json.dumps(blocks),
        "shortcuts": shortcuts,
        "links": links
    }).insert(ignore_permissions=True)
    print("Created 'Ssw Wellness' workspace with shortcuts and module cards.")


def seed_users_and_permissions():
    users_config = [
        {"email": "delhi.fo@ssw.clinic", "first": "Delhi", "last": "Front Office", "role": "Front Office", "company": "SSW Clinic Delhi"},
        {"email": "mumbai.fo@ssw.clinic", "first": "Mumbai", "last": "Front Office", "role": "Front Office", "company": "SSW Clinic Mumbai"},
        {"email": "bangalore.fo@ssw.clinic", "first": "Bangalore", "last": "Front Office", "role": "Front Office", "company": "SSW Clinic Bangalore"},
        {"email": "amit.doctor@ssw.clinic", "first": "Amit", "last": "Doctor", "role": "Doctor", "company": "SSW Clinic Delhi"},
        {"email": "neha.doctor@ssw.clinic", "first": "Neha", "last": "Doctor", "role": "Doctor", "company": "SSW Clinic Mumbai"},
        {"email": "ravi.doctor@ssw.clinic", "first": "Ravi", "last": "Doctor", "role": "Doctor", "company": "SSW Clinic Bangalore"},
        {"email": "vikram.therapist@ssw.clinic", "first": "Vikram", "last": "Therapist", "role": "Therapist", "company": "SSW Clinic Delhi"},
        {"email": "rahul.therapist@ssw.clinic", "first": "Rahul", "last": "Therapist", "role": "Therapist", "company": "SSW Clinic Mumbai"},
        {"email": "meena.therapist@ssw.clinic", "first": "Meena", "last": "Therapist", "role": "Therapist", "company": "SSW Clinic Bangalore"}
    ]
    for uc in users_config:
        if not frappe.db.exists("User", uc["email"]):
            frappe.get_doc({"doctype": "User", "email": uc["email"], "first_name": uc["first"], "last_name": uc["last"],
                             "send_welcome_email": 0, "role_profile_name": uc["role"]}).insert(ignore_permissions=True)
        else:
            user = frappe.get_doc("User", uc["email"])
            user.role_profile_name = uc["role"]
            user.save(ignore_permissions=True)
        if not frappe.db.exists("User Permission", {"user": uc["email"], "allow": "Company", "for_value": uc["company"]}):
            frappe.get_doc({"doctype": "User Permission", "user": uc["email"], "allow": "Company", "for_value": uc["company"], "apply_to_all_doctypes": 1}).insert(ignore_permissions=True)
    print(f"Seeded {len(users_config)} demo login user(s) with center-wise User Permissions.")


def run_setup():
    print("Starting setup execution...")
    frappe.db.set_single_value("Healthcare Settings", "link_customer_to_patient", 1)  # Patient.customer auto-links for billing/POS demos

    # --- infrastructure (schema/config — never wiped) ---
    fix_contact_billing_field()
    remove_duplicate_custom_fields()
    remove_ssw_clinical_note_doctype()
    create_ssw_custom_fields()
    create_therapist_skill_doctype()
    create_treatment_master_doctype()
    create_roles_and_profiles()
    create_companies_and_warehouses()
    create_custom_pages()
    create_appointment_followup_notification()
    create_inpatient_workflow()
    create_ssw_workspace()          # consolidated workspace — recreated fresh every run

    # --- full wipe + fresh reseed ---
    wipe_demo_data()

    seed_patient_categories()
    seed_healthcare_masters()
    seed_service_units()
    seed_therapist_skills()
    seed_treatment_master()
    seed_therapy_plan_templates()
    seed_clinical_catalog()
    seed_item_masters()

    seed_practitioners()
    seed_practitioner_schedules()
    seed_users_and_permissions()
    seed_patients()

    seed_appointments()
    seed_clinical_records()
    seed_clinical_notes()
    seed_therapy_plans_and_sessions()
    seed_inpatient_records()

    seed_stock_entries()
    seed_suppliers()
    seed_procurement()

    seed_pos_profiles()
    seed_billing()
    seed_crm()

    create_therapist_capacity_dashboard()
    attach_item_images()  # runs last — after every Item-creating step above

    frappe.db.commit()
    print("Setup execution completed and committed!")

