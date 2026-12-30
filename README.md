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

## Next Milestone (not started)
- CRUD operations (create, update, delete) for CallLog, Interview.
- Detailed detail pages for each model.
- CSV exports in reports app.
