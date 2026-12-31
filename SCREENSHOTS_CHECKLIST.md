# Screenshots Checklist — QA Evidence

Capture the following screenshots during manual QA to verify the full workflow:

## 1. Authentication
- [ ] Login page (`/accounts/login/`) — shows login form
- [ ] Invalid credentials error message
- [ ] Logout redirect to login page
- [ ] Authenticated user redirected from login page

## 2. Job Postings (Milestone 4)
- [ ] Job list page (`/jobs/`) — shows table of jobs
- [ ] Create job form (`/jobs/create/`) — CSRF token present
- [ ] Job detail page (`/jobs/<pk>/`)
- [ ] Job update form
- [ ] Job delete confirmation
- [ ] Search and filter (status, employment type)
- [ ] Pagination (10 per page)

## 3. Applicants (Milestone 5)
- [ ] Applicant list (`/applicants/`) — search, category, location, skills, experience filters
- [ ] Register applicant form (`/applicants/register/`) — `enctype="multipart/form-data"`
- [ ] Resume file upload field
- [ ] Applicant detail page — linked applications
- [ ] Create application form — applicant+job selection
- [ ] Duplicate applicant email/phone error
- [ ] Duplicate application error (same applicant+job)
- [ ] Screening form — shortlist priority 0–10
- [ ] Category-wise counts dashboard

## 4. Calling (Milestone 6)
- [ ] Calling dashboard — shortlisted applicants with call eligibility
- [ ] Record consent form — GIVEN/NOT_GIVEN/WITHDRAWN
- [ ] Record opt-out form
- [ ] Simulate call form — call outcome, duration, operator notes
- [ ] Call log list
- [ ] Consent blocked error (without valid consent)
- [ ] Frequency limit error (3 calls/day, 2 hours between calls)

## 5. Interviews (Milestone 7)
- [ ] Interview list — status, mode, interviewer filters
- [ ] Schedule interview form — only shortlisted applications
- [ ] Interviewer conflict detection error
- [ ] Interview detail page
- [ ] Confirm/Decline/No Response actions
- [ ] Feedback and rating (1–5)
- [ ] Reschedule with history tracking
- [ ] Cancel with reason
- [ ] Hiring team schedule (calendar view)
- [ ] Interview history per applicant

## 6. Reports & Analytics (Milestone 8)
- [ ] Reports dashboard (`/reports/dashboard/`) — all 10 reports + charts
- [ ] Jobs report with filters (`/reports/jobs/`)
- [ ] Applicants report with filters (`/reports/applicants/`)
- [ ] Applications report with filters (`/reports/applications/`)
- [ ] Calling report with filters (`/reports/calling/`)
- [ ] Interviews report with filters (`/reports/interviews/`)
- [ ] Export applicants CSV (`/reports/export/applicants/`)
- [ ] Export interviews CSV (`/reports/export/interviews/`)
- [ ] Export calling CSV (`/reports/export/calling/`)
- [ ] Final recruitment summary (`/reports/summary/`)
- [ ] Chart.js charts rendering (doughnut, bar, line)

## 7. Navigation & Layout
- [ ] Base template — navbar, sidebar, mobile toggle
- [ ] Active state highlighting on current section
- [ ] Administration link visible only to ADMIN
- [ ] Messages (success/error) displayed
- [ ] Breadcrumb navigation on form pages

## 8. Security
- [ ] CSRF token on all POST forms
- [ ] Login required on all views (302 redirect when unauthenticated)
- [ ] Resume files stored under `media/resumes/`
- [ ] `.env` not committed (gitignored)
