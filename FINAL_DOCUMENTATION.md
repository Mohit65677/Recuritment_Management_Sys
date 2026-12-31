# Final Project Documentation — Indeed Recruitment Management System

## Project Overview

The Indeed Recruitment Management System is a Django 5.2 LTS web application built with MySQL, HTML5, CSS3, Bootstrap 5, and vanilla JavaScript. It manages the end-to-end recruitment lifecycle: job posting, applicant registration, applications, consent-aware calling, interview scheduling, and reports/analytics.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.13, Django 5.2 LTS |
| Database | MySQL 8.0 |
| Frontend | HTML5, CSS3, Bootstrap 5 (CDN), Bootstrap Icons |
| Charts | Chart.js (CDN) |
| Environment | python-dotenv |
| MySQL Driver | mysqlclient |

## Project Structure

```
recruitment_sys/
├── config/             # Django project settings & URLs
├── accounts/           # App: authentication, user profiles, role-based access
├── jobs/               # App: job-posting CRUD, search, filtering, pagination
├── applicants/         # App: applicant records, categories, applications, duplicate detection
├── calling/            # App: consent-aware simulated call logs (Indian mobile)
├── interviews/         # App: interview scheduling, confirmation, feedback, conflict detection
├── reports/            # App: dashboard & analytics (10 reports), CSV exports
├── templates/          # Shared HTML templates (Bootstrap 5)
├── static/             # CSS, JS
├── media/              # User uploads (resumes)
├── docs/               # Documentation (calling provider integration)
├── .env                # Environment variables (secrets, not committed)
├── .env.example        # Example environment variables template
├── .gitignore
├── manage.py
├── requirements.txt
└── README.md
```

## Installed Apps

- `django.contrib.admin`
- `django.contrib.auth`
- `django.contrib.contenttypes`
- `django.contrib.sessions`
- `django.contrib.messages`
- `django.contrib.staticfiles`
- `accounts` — authentication and profiles
- `jobs` — job postings
- `applicants` — applicants and applications
- `calling` — call logs and consent
- `interviews` — interview management
- `reports` — reports and analytics

## Database Models

### accounts.Profile
- `user` (OneToOne to Django User), `role` (EMPLOYER/ADMIN), `phone`

### jobs.JobPosting
- title, description, department, location, employment_type, required_skills, experience_required, salary_range, source, posting_date, external_reference, posting_url, posting_status (DRAFT/ACTIVE/CLOSED/ARCHIVED), created_by, created_at, updated_at

### applicants.Applicant
- full_name, email, phone, location, education, skills, experience_years, applicant_category (TECH/SALES/MARKETING/HR/FINANCE/OPERATIONS/OTHER), resume, created_at, updated_at
- Duplicate detection: unique email and phone (case-insensitive email)

### applicants.Application
- applicant, job, applied_at, application_status (APPLIED/REVIEWING/ON_HOLD/NOT_SHORTLISTED/WITHDRAWN), screening_status, screening_remarks, shortlist_priority (0–10), shortlisted_at
- UniqueConstraint(applicant, job) prevents duplicate applications

### calling.CallLog
- applicant, consent_status (GIVEN/NOT_GIVEN/WITHDRAWN), consent_recorded_at, opt_out_at, call_outcome, notes, called_at, simulated_call, call_duration_seconds, operator_notes
- Consent-aware validation, frequency restrictions (max 3 calls/day, min 2 hours between calls)

### interviews.Interview
- application, interview_date, interview_time, interview_mode (IN_PERSON/VIRTUAL/PHONE), venue_or_meeting_link, interviewer, interview_status, confirmation_status, feedback, rating (1–5), created_at, updated_at, rescheduled_from, reschedule_count, confirmed_at, cancellation_reason, cancelled_at
- Interviewer conflict detection, state transition methods

## URL Routing

### accounts
| URL | View | Name |
|-----|------|------|
| /accounts/login/ | login_view | login |
| /accounts/logout/ | logout_view | logout |
| / | home_view | home |

### jobs
| URL | View | Name |
|-----|------|------|
| /jobs/ | job_list | job_list |
| /jobs/create/ | job_create | job_create |
| /jobs/<int:pk>/ | job_detail | job_detail |
| /jobs/<int:pk>/update/ | job_update | job_update |
| /jobs/<int:pk>/delete/ | job_delete | job_delete |

### applicants
| URL | View | Name |
|-----|------|------|
| /applicants/ | applicant_list | applicant_list |
| /applicants/register/ | applicant_create | applicant_register |
| /applicants/<int:pk>/ | applicant_detail | applicant_detail |
| /applicants/<int:pk>/update/ | applicant_update | applicant_update |
| /applicants/applications/create/ | application_create | application_create |
| /applicants/applications/<int:pk>/screening/ | application_screening | application_screening |

### calling
| URL | View | Name |
|-----|------|------|
| /calling/ | call_log_list | call_log_list |
| /calling/dashboard/ | calling_dashboard | calling_dashboard |
| /calling/<int:applicant_pk>/consent/ | record_consent | record_consent |
| /calling/<int:applicant_pk>/opt-out/ | record_opt_out | record_opt_out |
| /calling/<int:applicant_pk>/simulate-call/ | simulate_call | simulate_call |
| /calling/<int:applicant_pk>/logs/ | applicant_call_logs | applicant_call_logs |

### interviews
| URL | View | Name |
|-----|------|------|
| /interviews/ | interview_list | interview_list |
| /interviews/schedule/ | interview_create | interview_create |
| /interviews/<int:pk>/ | interview_detail | interview_detail |
| /interviews/<int:pk>/update/ | interview_update | interview_update |
| /interviews/<int:pk>/cancel/ | interview_cancel | interview_cancel |
| /interviews/<int:pk>/reschedule/ | interview_reschedule | interview_reschedule |
| /interviews/<int:pk>/confirm/ | interview_confirm | interview_confirm |
| /interviews/<int:pk>/feedback/ | interview_feedback | interview_feedback |
| /interviews/applicant/<int:applicant_pk>/history/ | interview_history | interview_history |
| /interviews/schedule-view/ | hiring_team_schedule | hiring_team_schedule |

### reports
| URL | View | Name |
|-----|------|------|
| /reports/dashboard/ | reports_dashboard | dashboard |
| /reports/jobs/ | report_jobs | report_jobs |
| /reports/applicants/ | report_applicants | report_applicants |
| /reports/applications/ | report_applications | report_applications |
| /reports/calling/ | report_calling | report_calling |
| /reports/interviews/ | report_interviews | report_interviews |
| /reports/export/applicants/ | export_applicants_csv | export_applicants |
| /reports/export/interviews/ | export_interviews_csv | export_interviews |
| /reports/export/calling/ | export_calling_csv | export_calling |
| /reports/summary/ | recruitment_summary | recruitment_summary |

## Reports & Analytics (Milestone 8)

### 10 Reports on Dashboard

1. **Total jobs** — `JobPosting.objects.count()`
2. **Active and closed jobs** — counts by posting_status (ACTIVE, CLOSED, DRAFT, ARCHIVED)
3. **Total applicants** — `Applicant.objects.count()`
4. **Applicant category-wise counts** — grouped by applicant_category
5. **Applications per job** — top 10 jobs by application count
6. **Shortlisted candidates** — applications with shortlist_priority > 0
7. **On Hold and Not Shortlisted candidates** — counts by application_status
8. **Calling outcomes** — CallLog counts grouped by call_outcome
9. **Interview statistics** — counts by interview_status, average rating
10. **Interview confirmation statistics** — counts grouped by confirmation_status

### Dashboard Charts (Chart.js)
- Jobs by posting status (doughnut)
- Applications by status (doughnut)
- Applicant categories (bar)
- Calling outcomes (doughnut)
- Daily applications over last 30 days (line)

### Filters
- Date range filters on jobs, applications, calling, interviews
- Job filter on applications report
- Category filter on applicants report
- Status/outcome/mode/confirmation filters on respective reports

### CSV Exports (Python csv module, login-required, filter-aware)
- `/reports/export/applicants/` — filtered applicant export
- `/reports/export/interviews/` — interview schedule export
- `/reports/export/calling/` — calling outcome export

### Final Recruitment Summary
- Conversion funnel: applied → reviewing → shortlisted → on hold → not shortlisted → withdrawn
- Interview conversions: scheduled, confirmed, completed, cancelled
- Calling outcomes: interested, not interested, no answer, busy, invalid
- Consent stats: given, withdrawn

## Authentication & Permissions

- All views require `@login_required`
- Unauthenticated users redirect to login with `next` parameter
- `recruiter_required` decorator (EMPLOYER or ADMIN)
- `admin_required` decorator (ADMIN only)
- `RoleRequiredMixin` for class-based views
- Django admin requires `is_staff=True`
- Sidebar Administration link only for ADMIN role

## Security

- CSRF protection on all POST forms (`{% csrf_token %}`)
- UniqueConstraint on (applicant, job) prevents duplicate applications
- Duplicate email/phone detection at form and model level
- Consent-aware calling: blocked without valid consent or after opt-out
- Frequency restrictions: max 3 calls/day, min 2 hours between calls
- Interviewer conflict detection prevents double-booking
- Only shortlisted applications can be scheduled for interviews
- Resume files stored in `media/resumes/` via Django media handling
- No hardcoded secrets; `.env` is gitignored

## Setup Instructions

### Prerequisites
- Python 3.13
- MySQL 8.0 service running

### Installation
```powershell
# 1. Clone repository
# 2. Create virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Copy environment template
copy .env.example .env
# Edit .env with your MySQL credentials

# 5. Create database
mysql -u root -p -e "CREATE DATABASE recruitment_db;"

# 6. Run migrations
python manage.py migrate

# 7. Create superuser (for admin access)
python manage.py createsuperuser

# 8. Run server
python manage.py runserver

# 9. Visit http://127.0.0.1:8000/
```

### Demo Data
```powershell
python manage.py demo_data
```
Creates 3 demo job postings (Python Developer, Frontend Developer, Data Analyst). Safe to re-run (uses `get_or_create` by external_reference). Supports `--clear` flag.

## Testing

```powershell
# System check
python manage.py check

# Full test suite
python manage.py test

# Reports-only tests
python manage.py test reports
```

## Next Milestone (not started)
- Calling provider live integration (Twilio/Exotel) — see docs/calling_provider_integration.md
