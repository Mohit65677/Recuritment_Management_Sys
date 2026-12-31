# Sample Data Instructions — Indeed Recruitment Management System

## Overview

This document describes how to populate the Recruitment Management System with sample data for testing and demonstration purposes. All data is synthetic — no real candidate or company information is used.

## Demo Data Command

```powershell
python manage.py demo_data
```

### What it creates
- 3 demo job postings:
  1. **Python Developer** — Engineering, Bangalore, Full Time, ACTIVE, Indeed source
  2. **Frontend Developer** — Engineering, Remote, Part Time, DRAFT, Portal source
  3. **Data Analyst** — (department/location vary), Full Time, ACTIVE, Indeed source

### Safety features
- Uses `get_or_create` by `external_reference` — safe to re-run without duplicating
- `--clear` flag deletes all existing job postings before creating demo data
- No Indeed scraping or automatic publishing

### Options
```powershell
python manage.py demo_data           # Create demo jobs (skip existing)
python manage.py demo_data --clear   # Clear existing jobs, then create demo jobs
```

## Manual Sample Data Creation

For complete workflow testing, manually create the following records via the web UI or Django admin:

### Step 1: Create Users (via Django Admin or createsuperuser)
- **Recruiter** (EMPLOYER role) — can access all recruitment features
- **Admin** (ADMIN role) — can access Django admin panel

### Step 2: Create Job Postings (3 minimum)
Create 3 job postings via `/jobs/create/`:
1. Python Developer — ACTIVE status
2. Frontend Developer — DRAFT status  
3. Data Analyst — CLOSED status

### Step 3: Register Applicants (3 minimum)
Create 3 applicants via `/applicants/register/`:
| Name | Email | Phone | Category | Experience |
|------|-------|-------|----------|------------|
| Ravi Kumar | ravi@example.com | +919876543210 | TECH | 3 years |
| Priya Sharma | priya@example.com | +919876543211 | SALES | 5 years |
| Amit Patel | amit@example.com | +919876543212 | TECH | 2 years |

Optional: Upload resume files (PDF/DOC format)

### Step 4: Create Applications
Create applications linking applicants to jobs via `/applicants/applications/create/`:
- Ravi Kumar → Python Developer (shortlist_priority=5, shortlisted)
- Priya Sharma → Frontend Developer (shortlist_priority=0, on hold)
- Amit Patel → Python Developer (shortlist_priority=3, shortlisted)
- Ravi Kumar → Data Analyst (shortlist_priority=0, not shortlisted)

### Step 5: Test Duplicate Detection
- Attempt to register an applicant with an existing email → should fail
- Attempt to create a second application for the same applicant+job → should fail

### Step 6: Record Calling Consent
- Select shortlisted applicants on Calling Dashboard
- Record consent (GIVEN) for each
- Record opt-out (WITHDRAWN) for one applicant to test blocking

### Step 7: Simulate Calls
- Simulate calls to consent-given applicants
- Record call outcomes: INTERESTED, NOT_INTERESTED, NO_ANSWER, BUSY
- Test frequency limits (max 3 calls/day, 2 hours between calls)

### Step 8: Schedule Interviews
- Schedule interviews only for shortlisted applications
- Set interview date, time, mode, venue/link, interviewer
- Test interviewer conflict detection (same interviewer, same time)
- Update confirmation status: CONFIRMED, DECLINED, NO_RESPONSE
- Add feedback and rating (1–5)

### Step 9: Generate Reports
- Visit `/reports/dashboard/` — verify all 10 reports display correctly
- Apply date, job, category filters on individual report pages
- Download CSV exports:
  - `/reports/export/applicants/?category=TECH`
  - `/reports/export/interviews/`
  - `/reports/export/calling/`
- Visit `/reports/summary/` — verify final recruitment summary

## Test Data Checklist

- [ ] 3+ job postings with mixed statuses (ACTIVE, DRAFT, CLOSED)
- [ ] 3+ applicants with mixed categories (TECH, SALES, etc.)
- [ ] 3+ applications linking applicants to jobs
- [ ] 1 duplicate email attempt (should be blocked)
- [ ] 1 duplicate application attempt (should be blocked)
- [ ] 1 consent GIVEN, 1 consent WITHDRAWN
- [ ] 3+ simulated calls with mixed outcomes
- [ ] 2+ interviews scheduled (test conflict detection)
- [ ] 1 interview confirmed, 1 declined
- [ ] All 10 reports visible on dashboard
- [ ] All 3 CSV exports downloadable

## Data Cleanup (Non-Destructive)

To reset sample data without deleting the database:
```powershell
# Clear demo jobs only
python manage.py demo_data --clear

# Or delete specific records via Django admin
# http://127.0.0.1:8000/admin/
```

**WARNING:** Never run `flush`, `migrate --run-syncdb --delete-orphan-migrations`, or other destructive database commands. The `.gitignore` excludes `media/` and `staticfiles/` but NOT the database.
