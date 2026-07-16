app_name = "ssw_wellness"
app_title = "Ssw Wellness"
app_publisher = "SSW Clinic"
app_description = "Ssw Wellness Custom App"
app_email = "info@ssw.clinic"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "ssw_wellness",
# 		"logo": "/assets/ssw_wellness/logo.png",
# 		"title": "Ssw Wellness",
# 		"route": "/ssw_wellness",
# 		"has_permission": "ssw_wellness.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/ssw_wellness/css/ssw_wellness.css"
app_include_js = "/assets/ssw_wellness/js/patient_appointment_calendar.js"

# include js, css files in header of web template
# web_include_css = "/assets/ssw_wellness/css/ssw_wellness.css"
# web_include_js = "/assets/ssw_wellness/js/ssw_wellness.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "ssw_wellness/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
doctype_js = {"Healthcare Practitioner": "public/js/healthcare_practitioner.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "ssw_wellness/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "ssw_wellness.utils.jinja_methods",
# 	"filters": "ssw_wellness.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "ssw_wellness.install.before_install"
after_install = "ssw_wellness.ssw_wellness.setup.run_setup"

# Uninstallation
# ------------

# before_uninstall = "ssw_wellness.uninstall.before_uninstall"
# after_uninstall = "ssw_wellness.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "ssw_wellness.utils.before_app_install"
# after_app_install = "ssw_wellness.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "ssw_wellness.utils.before_app_uninstall"
# after_app_uninstall = "ssw_wellness.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "ssw_wellness.build.after_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "ssw_wellness.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

doc_events = {
	"Sales Invoice": {
		"validate": "ssw_wellness.ssw_wellness.setup.apply_patient_category_discount"
	}
}

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"ssw_wellness.tasks.all"
# 	],
# 	"daily": [
# 		"ssw_wellness.tasks.daily"
# 	],
# 	"hourly": [
# 		"ssw_wellness.tasks.hourly"
# 	],
# 	"weekly": [
# 		"ssw_wellness.tasks.weekly"
# 	],
# 	"monthly": [
# 		"ssw_wellness.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "ssw_wellness.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "ssw_wellness.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "ssw_wellness.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "ssw_wellness.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["ssw_wellness.utils.before_request"]
# after_request = ["ssw_wellness.utils.after_request"]

# Job Events
# ----------
# before_job = ["ssw_wellness.utils.before_job"]
# after_job = ["ssw_wellness.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"ssw_wellness.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

