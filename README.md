# Indeed_Recruitment

Recruitment Management System built with Django 5.2 LTS, MySQL, HTML, CSS, Bootstrap 5, and vanilla JavaScript.

## Tech Stack

- Python 3.13
- Django 5.2 LTS
- MySQL 8.0
- HTML5, CSS3, Bootstrap 5 (CDN), vanilla JavaScript

## Project Structure

```
recruitment_sys/
├── config/             # Django project settings & URLs
├── accounts/           # App: authentication, user profiles
├── jobs/               # App: Indeed job-posting tracker (manual entries)
├── applicants/         # App: applicant records, categories, duplicates
├── calling/            # App: consent-aware simulated call logs (Indian mobile)
├── interviews/         # App: interview scheduling & confirmation
├── reports/            # App: dashboard & CSV exports
├── templates/          # Shared HTML templates (Bootstrap 5)
├── static/             # CSS, JS
├── media/              # User uploads (resumes)
├── docs/             # Documentation (calling provider integration)
├── .env                # Environment variables (secrets, not committed)
├── .gitignore
├── manage.py
├── requirements.txt
└── README.md
```

## Milestone 1 — Project Foundation (Complete)

### What was set up
- Python virtual environment (`.venv`)
- Django 5.2 project named `config`
- Six Django apps: `accounts`, `jobs`, `applicants`, `calling`, `interviews`, `reports`
- MySQL database configuration (`recruitment_db`) via `.env`
- Environment variables using `python-dotenv`
- Templates, static, and media directories
- Root URL routing for all apps + Django admin
- `requirements.txt` and `.gitignore`

### Verification
```
python manage.py check   # PASSED — no issues
```

### Required setup before running
1. Ensure MySQL service is running.
2. Create database: `CREATE DATABASE recruitment_db;`
3. Edit `.env` with your real MySQL `DB_USER` and `DB_PASSWORD`.
4. Run: `python manage.py migrate`
5. Run: `python manage.py runserver`
6. Visit `http://127.0.0.1:8000/admin/` for Django admin.

## Milestone 2 — Database Models (Complete)

### What was implemented
- **User-role configuration:** Django built-in `User` + `accounts.Profile` (role: EMPLOYER/ADMIN). Custom user model NOT introduced (not safe after initial migration).
- **`jobs.JobPosting`:** title, description, department, location, employment_type, required_skills, experience_required, salary_range, source, posting_date, external_reference, posting_url, posting_status, created_by, created_at, updated_at. TextChoices for EmploymentType, Source, PostingStatus. Indexes on posting_status, department, location, external_reference. Validators on experience_required (0–30).
- **`applicants.Applicant`:** full_name, email, phone, location, education, skills, experience_years, applicant_category, resume, created_at, updated_at. TextChoices for ApplicantCategory, ApplicantStatus. Indexes on email, phone, applicant_category. Normalized duplicate detection via `clean()` (email/phone). Validators on experience_years (0–50).
- **`applicants.Application`:** applicant, job, applied_at, application_status, screening_status, screening_remarks, shortlist_priority, shortlisted_at. TextChoices for ApplicationStatus, ScreeningStatus. UniqueConstraint(applicant, job) prevents duplicate applications. Indexes on (applicant, job), application_status, screening_status. Validators on shortlist_priority (0–10).
- **`calling.CallLog`:** applicant, consent_status, consent_recorded_at, opt_out_at, call_outcome, notes, called_at, simulated_call. TextChoices for ConsentStatus, CallOutcome. Indexes on applicant, consent_status, call_outcome, called_at. Consent-aware validation in `clean()`.
- **`interviews.Interview`:** application, interview_date, interview_time, interview_mode, venue_or_meeting_link, interviewer, interview_status, confirmation_status, feedback, rating, created_at, updated_at. TextChoices for InterviewMode, InterviewStatus, ConfirmationStatus. Indexes on application, interview_date, interview_status, interviewer. Validation restricts scheduling to shortlisted applications.

### All models registered in admin
- `ProfileAdmin`, `JobPostingAdmin`, `ApplicantAdmin`, `ApplicationAdmin`, `CallLogAdmin`, `InterviewAdmin`

### Migrations
- All 7 migrations generated and applied to MySQL (`accounts`, `jobs`, `applicants`, `calling`, `interviews`).

### Tests
- 33 model tests across all 6 apps — all passing.

### Verification
```
python manage.py check   # PASSED — no issues
python manage.py test    # PASSED — 33 tests, 0 failures
```

## Milestone 3 — Authentication and Dashboard (Complete)

### What was implemented
- **Authentication:** Login (`accounts:login`) and logout (`accounts:logout`) views using Django's `authenticate`/`login`/`logout`. Authenticated users are redirected away from the login page; invalid credentials show an error message.
- **Roles:** Django built-in `User` + `accounts.Profile` (role: EMPLOYER/ADMIN via TextChoices).
- **Role-based permissions:** `recruiter_required` decorator (EMPLOYER or ADMIN), `admin_required` decorator (ADMIN only), and `RoleRequiredMixin` for class-based views. All list views and the dashboard require `@login_required`.
- **Responsive Bootstrap 5 layout:** `templates/base.html` with fixed top navbar (brand, user info, logout), collapsible sidebar navigation with mobile toggle, and main content area. Custom CSS in `static/css/style.css`.
- **Reusable base.html:** Template inheritance with `{% block content %}`, `{% block extra_css %}`, `{% block extra_js %}`, and Django messages support.
- **Sidebar navigation:** Dashboard, Jobs, Applicants, Call Logs, Interviews, plus Administration link visible only to ADMIN role users. Active state highlights the current section.
- **Top navigation:** Brand logo, authenticated user display name, logout link, mobile toggle button.
- **Dashboard statistics:** Total jobs, active jobs, total applicants, total applications, total interviews, total call logs — all computed from actual MySQL records via Django ORM.
- **Recent jobs table:** Top 5 recent job postings with title, department, location, status badge, and date.
- **Recent applicants table:** Top 5 recent applicants with name, email, category, experience, and date.
- **Dashboard charts (Chart.js):** Applications by status (doughnut), jobs by posting status (bar), applications over last 7 days (line).
- **List views:** Working list pages for Jobs, Applicants, Call Logs, and Interviews so every navigation item resolves to a live URL.

### URL routing
- `/` → `accounts:home` (redirects to dashboard)
- `/accounts/login/` → `accounts:login`
- `/accounts/logout/` → `accounts:logout`
- `/reports/dashboard/` → `reports:dashboard`
- `/jobs/` → `jobs:job_list`
- `/applicants/` → `applicants:applicant_list`
- `/calling/` → `calling:call_log_list`
- `/interviews/` → `interviews:interview_list`
- `/admin/` → Django admin

### Protection of candidate data and administrative operations
- All views require authentication via `@login_required`.
- Unauthenticated users are redirected to the login page with a `next` parameter.
- The Administration sidebar link only appears for users with `role == "ADMIN"`.
- Django admin panel requires `is_staff=True` on the User model.

### Tests
- 57 authentication, permission, dashboard access, and navigation tests across all apps — all passing.

### Verification
```
python manage.py check   # PASSED — no issues
python manage.py test    # PASSED — 57 tests, 0 failures
```

## Milestone 4 — Job Posting Management (Complete)

### What was implemented
- **CRUD operations:** Create, read, update, and delete job postings via Django ModelForms and function-based views.
- **Job details page:** Full detail view showing title, department, location, employment type, experience, salary, status, source, external reference, Indeed URL, description, required skills, and timestamps.
- **Search and filtering:** Job list supports search by title, department, location, skills, and external reference. Filtering by posting status and employment type. Results are paginated (10 per page).
- **Indeed posting URL and external reference:** Fields for Indeed/external job board URL and external reference ID on the JobPosting model.
- **Posting status:** TextChoices for DRAFT, ACTIVE, CLOSED, ARCHIVED with badge display.
- **Job description and requirements:** Rich text fields for description and comma-separated required skills.
- **Demo data:** `python manage.py demo_data` creates 3 safe demo job postings (no Indeed scraping, no automatic publishing). Supports `--clear` flag to reset existing data.

### JobPostingForm validation
- ModelForm with Bootstrap 5 widgets for all fields.
- Custom validation: title required, experience_required between 0–30 years.

### URL routing (jobs app)
- `/jobs/` → `jobs:job_list` (with search, filter, pagination)
- `/jobs/create/` → `jobs:job_create`
- `/jobs/<int:pk>/` → `jobs:job_detail`
- `/jobs/<int:pk>/update/` → `jobs:job_update`
- `/jobs/<int:pk>/delete/` → `jobs:job_delete`

### Navigation
- Sidebar "Jobs" item active on all job-related URLs (`app_name == 'jobs'`).
- All CRUD pages linked from the job list table (View, Edit, Delete buttons).

### Protection
- All job CRUD views require `@login_required`.
- Unauthenticated users redirected to login with `next` parameter.

### Demo data (no scraping)
- `python manage.py demo_data` — creates 3 job postings (Python Developer, Frontend Developer, Data Analyst) linked to a demo_recruiter user.
- Uses `get_or_create` by `external_reference` — safe to re-run without duplicating.
- `--clear` flag deletes all existing job postings before creating demo data.
- No Indeed scraping or automatic publishing.

### Tests
- 83 tests total (across all apps) including CRUD, validation, search/filtering, and demo-data command tests — all passing.

### Verification
```
python manage.py check   # PASSED — no issues
python manage.py test    # PASSED — 83 tests, 0 failures
python manage.py demo_data  # Creates 3 demo job postings
```

## Milestone 5 — Applicant Management (Complete)

### What was implemented
- **Applicant registration:** `applicants:applicant_register` view with `ApplicantForm` ModelForm for creating new applicant records.
- **Profile management:** `applicants:applicant_update` view for editing existing applicant profiles.
- **Resume upload:** `resume` FileField on `Applicant` model with secure file upload via `enctype="multipart/form-data"` form.
- **Applicant categories:** `ApplicantCategory` TextChoices (TECH, SALES, MARKETING, HR, FINANCE, OPERATIONS, OTHER) with badge display.
- **Search by name, email, phone:** Applicant list supports `search` GET parameter filtering across full_name, email, and phone fields.
- **Filter by skills, experience, location, category:** Applicant list supports `category`, `location`, `skills`, and `experience` (minimum years) GET parameters.
- **Application registration:** `applicants:application_create` view with `ApplicationForm` ModelForm for creating job applications.
- **Duplicate applicant detection:** `Applicant.clean()` validates unique email and phone (normalized, case-insensitive for email).
- **Duplicate application prevention:** `ApplicationForm.clean()` checks for existing applicant+job combinations; `UniqueConstraint` at database level.
- **Screening remarks:** `screening_remarks` field on Application model with `ApplicationScreeningForm` for recruiter input.
- **Shortlisting:** `shortlist_priority` (0–10) and `shortlisted_at` fields. Setting priority > 0 auto-sets shortlist date; setting to 0 clears it.
- **On Hold and Not Shortlisted statuses:** Added `ON_HOLD` and `NOT_SHORTLISTED` to `Application.ApplicationStatus` TextChoices.
- **Shortlist priority:** Validated 0–10 range on both forms.
- **Category-wise applicant counts:** Dashboard on applicant list shows count per category.
- **Pagination:** 10 applicants per page with query parameter preservation.

### ApplicantForm validation
- ModelForm with Bootstrap 5 widgets including file input for resume.
- Custom validation: email unique (case-insensitive), phone required, experience 0–50 years.

### ApplicationForm validation
- ModelForm with applicant, job, status, screening, remarks, and priority fields.
- Custom validation: prevents duplicate applicant+job applications, shortlist_priority 0–10.

### ApplicationScreeningForm
- For recruiters to update application_status, screening_status, screening_remarks, and shortlist_priority.

### URL routing (applicants app)
- `/applicants/` → `applicants:applicant_list` (search, filter, pagination)
- `/applicants/register/` → `applicants:applicant_register`
- `/applicants/<int:pk>/` → `applicants:applicant_detail`
- `/applicants/<int:pk>/update/` → `applicants:applicant_update`
- `/applicants/applications/create/` → `applicants:application_create`
- `/applicants/applications/<int:pk>/screening/` → `applicants:application_screening`

### Navigation
- Sidebar "Applicants" item active on all applicant-related URLs (`app_name == 'applicants'`).
- Applicant detail shows linked applications with screening action button.
- "New Application" button on detail page pre-selects the applicant.

### Protection of candidate data
- All applicant and application views require `@login_required`.
- Resume files uploaded to `media/resumes/` and served through Django media handling.
- Unauthenticated users redirected to login with `next` parameter.
- Duplicate detection at both form validation and database constraint levels.

### Demo data
- Uses synthetic applicant data only — no scraping of real candidate information.

### Migration
- `applicants/0002_alter_application_application_status` — adds ON_HOLD and NOT_SHORTLISTED to ApplicationStatus.

### Tests
- 114 tests total (across all apps) including applicant CRUD, application CRUD, validation, search/filtering, pagination, category counts, and demo-data tests — all passing.

### Verification
```
python manage.py check   # PASSED — no issues
python manage.py test    # PASSED — 114 tests, 0 failures
python manage.py demo_data  # Creates 3 demo job postings
```

## Milestone 6 — Consent-Aware Calling Prototype (Complete)

### What was implemented
- **Calling Dashboard:** Select shortlisted candidates for calling; shows consent status, last call, last outcome, and whether the applicant can be called.
- **Consent Management:** Record consent (GIVEN/NOT_GIVEN/WITHDRAWN) with timestamp per applicant.
- **Opt-Out Management:** Record opt-out timestamp; withdrawn consent blocks all future calls.
- **Simulate Call:** Simulate a call button — no actual phone calls are made. Records call outcome, duration, and operator notes.
- **Call Outcomes:** ANSWERED, NO_ANSWER, BUSY, INVALID_NUMBER, CALLBACK_REQUESTED, INTERESTED, NOT_INTERESTED.
- **Call History:** All call logs stored with applicant, consent status, outcome, timestamp, and duration.
- **Applicant-wise Call Logs:** View all calls for a specific applicant.
- **Frequency Restrictions:** Max 3 calls per day per applicant; minimum 2 hours between calls (only counts calls with outcomes).
- **Consent Validation:** Cannot record a call outcome without valid consent; blocked for NOT_GIVEN or WITHDRAWN.
- **No Actual Calls:** All calls are simulated (`simulated_call=True`). No bulk automated calling.
- **Provider Documentation:** `docs/calling_provider_integration.md` — proposed calling providers, integration architecture, approvals required for live implementation.

### CallLog Model Updates
- **CallOutcome TextChoices:** ANSWERED, NO_ANSWER, BUSY, INVALID_NUMBER, CALLBACK_REQUESTED, INTERESTED, NOT_INTERESTED.
- **New fields:** `call_duration_seconds`, `operator_notes`, `opt_out_at` index.
- **Consent-aware `clean()`:** Blocks call outcomes without valid consent.
- **Frequency `clean()`:** Blocks calls exceeding daily limit or minimum hours between calls (only counts calls with outcomes).
- **`can_be_called()` method:** Returns whether an applicant can be called right now, with reason.

### URL routing (calling app)
- `/calling/` → `calling:call_log_list` (all call history)
- `/calling/dashboard/` → `calling:calling_dashboard` (select shortlisted candidates)
- `/calling/<int:applicant_pk>/consent/` → `calling:record_consent`
- `/calling/<int:applicant_pk>/opt-out/` → `calling:record_opt_out`
- `/calling/<int:applicant_pk>/simulate-call/` → `calling:simulate_call`
- `/calling/<int:applicant_pk>/logs/` → `calling:applicant_call_logs`

### Navigation
- Sidebar "Calling" item active on all calling-related URLs (`app_name == 'calling'`).
- Dashboard shows all shortlisted applicants with call eligibility status.

### Protection
- All calling views require `@login_required`.
- Unauthenticated users redirected to login with `next` parameter.
- Consent-aware: calls blocked without valid consent or after opt-out.

### Migration
- `calling/0002_calllog_call_duration_seconds_calllog_operator_notes_and_more` — adds call_duration_seconds, operator_notes fields, updates CallOutcome choices, adds opt_out_at index.

### Tests
- 136 tests total (across all apps) including calling CRUD, consent validation, opt-out, frequency restrictions, call logging, and provider documentation — all passing.

### Verification
```
python manage.py check   # PASSED — no issues
python manage.py test    # PASSED — 136 tests, 0 failures
```

## Milestone 7 — Interview Management (Complete)

### What was implemented
- **Interview Scheduling:** Schedule interviews for shortlisted applications via `interviews:interview_create`. Candidate and job selection from shortlisted applicants only.
- **Interview Details:** Date, time, online/offline mode (IN_PERSON, VIRTUAL, PHONE), venue or meeting link, interviewer information.
- **Confirmation Tracking:** Confirmation status (PENDING, CONFIRMED, DECLINED, NO_RESPONSE) with timestamp. Confirm/decline/no-response actions per interview.
- **Interview Statuses:** SCHEDULED, CONFIRMED, RESCHEDULED, COMPLETED, CANCELLED, NO_SHOW, NO_RESPONSE, DECLINED.
- **Rescheduling:** Reschedule interviews with full history tracking (`rescheduled_from`, `reschedule_count`). Previous interview marked as RESCHEDULED.
- **Cancellation:** Cancel interviews with reason and timestamp.
- **Interview Feedback:** Rating (1-5) and text feedback per interview.
- **Interview History:** Per-applicant interview history view.
- **Hiring Team Schedule:** Calendar-style schedule view with interviewer conflict detection (same interviewer, same date/time).
- **Interviewer Conflict Detection:** Model-level validation prevents double-booking an interviewer at the same time.

### Interview Model Updates
- **InterviewStatus TextChoices:** SCHEDULED, CONFIRMED, RESCHEDULED, COMPLETED, CANCELLED, NO_SHOW, NO_RESPONSE, DECLINED.
- **ConfirmationStatus TextChoices:** PENDING, CONFIRMED, DECLINED, NO_RESPONSE.
- **New fields:** `rescheduled_from` (FK to self), `reschedule_count`, `confirmed_at`, `cancellation_reason`, `cancelled_at`.
- **Consent-aware `clean()`:** Only shortlisted applications can be scheduled; interviewer conflict detection.
- **`can_be_rescheduled()` / `can_be_cancelled()`:** State transition checks.
- **`reschedule()`, `cancel()`, `confirm()`, `decline()`, `mark_no_response()`:** State transition methods.

### URL routing (interviews app)
- `/interviews/` → `interviews:interview_list` (with status/mode/interviewer filters)
- `/interviews/schedule/` → `interviews:interview_create`
- `/interviews/<int:pk>/` → `interviews:interview_detail`
- `/interviews/<int:pk>/update/` → `interviews:interview_update`
- `/interviews/<int:pk>/cancel/` → `interviews:interview_cancel`
- `/interviews/<int:pk>/reschedule/` → `interviews:interview_reschedule`
- `/interviews/<int:pk>/confirm/` → `interviews:interview_confirm`
- `/interviews/<int:pk>/feedback/` → `interviews:interview_feedback`
- `/interviews/applicant/<int:applicant_pk>/history/` → `interviews:interview_history`
- `/interviews/schedule-view/` → `interviews:hiring_team_schedule`

### Navigation
- Sidebar "Interviews" item active on all interview-related URLs (`app_name == 'interviews'`).
- Sidebar "Calling" → "Call Logs" renamed to "Calling".

### Protection
- All interview views require `@login_required`.
- Unauthenticated users redirected to login with `next` parameter.
- Only shortlisted applications can be scheduled for interviews.
- Interviewer conflict detection at model level.

### Migration
- `interviews/0002_interview_cancellation_reason_interview_cancelled_at_and_more` — adds rescheduled_from, reschedule_count, confirmed_at, cancellation_reason, cancelled_at fields; updates InterviewStatus and ConfirmationStatus choices; adds confirmation_status index.

### Tests
- 158 tests total (across all apps) including interview scheduling, rescheduling, cancellation, confirmation, interviewer conflict detection, and form validation — all passing.

### Verification
```
python manage.py check   # PASSED — no issues
python manage.py test    # PASSED — 158 tests, 0 failures
```

## Milestone 8 — Reports and Analytics (Complete)

### What was implemented
- **All 10 reports** on the main dashboard (`reports:dashboard` at `/reports/dashboard/`):
  1. **Total jobs** — `JobPosting.objects.count()`
  2. **Active and closed jobs** — active, closed, draft, archived counts by `posting_status`
  3. **Total applicants** — `Applicant.objects.count()`
  4. **Applicant category-wise counts** — `values("applicant_category").annotate(count=Count("id"))`
  5. **Applications per job** — top 10 jobs by application count (`values("job__title").annotate(...)`)
  6. **Shortlisted candidates** — applications with `shortlist_priority > 0`
  7. **On Hold and Not Shortlisted candidates** — counts by `application_status` (ON_HOLD, NOT_SHORTLISTED)
  8. **Calling outcomes** — `CallLog` counts grouped by `call_outcome`
  9. **Interview statistics** — counts by `interview_status`, plus completed/scheduled counts and average rating
  10. **Interview confirmation statistics** — counts grouped by `confirmation_status`

- **Dashboard charts (Chart.js):** Jobs by posting status (doughnut), applications by status (doughnut), applicant categories (bar), calling outcomes (doughnut), daily applications over last 30 days (line).

- **Filters:**
  - Date range filters on jobs, applications, calling, and interviews reports.
  - Job filters on applications report (`job_id`).
  - Category filters on applicants report (`applicant_category`).
  - Status/outcome/mode/confirmation filters on respective reports.

- **CSV exports (Python `csv` module), all filtered-aware and login-required:**
  - `/reports/export/applicants/` — filtered applicant export (`export_applicants`)
  - `/reports/export/interviews/` — interview schedule export (`export_interviews`)
  - `/reports/export/calling/` — calling outcome export (`export_calling`)

- **Final recruitment summary** (`reports:recruitment_summary` at `/reports/summary/`) — conversion funnel (applied → reviewing → shortlisted → on hold → not shortlisted → withdrawn), interview conversions, calling outcomes, consent stats.

- **Calculation source:** All statistics computed from MySQL via Django ORM aggregation (`Count`, `Avg`, `values().annotate()`, `filter()`). No hardcoded values.

### URL routing (reports app)
- `/reports/dashboard/` → `reports:dashboard` (all 10 reports + charts + filters)
- `/reports/jobs/` → `reports:report_jobs` (status, department, date filters)
- `/reports/applicants/` → `reports:report_applicants` (search, category, location, experience filters)
- `/reports/applications/` → `reports:report_applications` (status, screening, job filters)
- `/reports/calling/` → `reports:report_calling` (outcome, consent, date filters)
- `/reports/interviews/` → `reports:report_interviews` (status, mode, confirmation, date filters)
- `/reports/export/applicants/` → `reports:export_applicants` (filtered applicant CSV)
- `/reports/export/interviews/` → `reports:export_interviews` (interview schedule CSV)
- `/reports/export/calling/` → `reports:export_calling` (calling outcomes CSV)
- `/reports/summary/` → `reports:recruitment_summary` (final recruitment summary)

### Protection
- All report views require `@login_required`; unauthenticated users redirect to login with `next` parameter.

### Tests
- 33 reports tests covering dashboard calculations, per-report views, filters, login protection, and all three CSV exports — all passing.

### Verification
```
python manage.py check   # PASSED — no issues
python manage.py test    # PASSED — all tests pass (reports + full suite)
```

## Next Milestone (not started)
- Calling provider live integration (Twilio/Exotel) — see docs/calling_provider_integration.md.


