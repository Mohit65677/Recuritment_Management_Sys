from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from accounts.models import Profile
from jobs.models import JobPosting


class Command(BaseCommand):
    help = "Create safe demo job posting records (no Indeed scraping or automatic publishing)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Delete existing job postings before creating demo data.",
        )

    def handle(self, *args, **options):
        if options["clear"]:
            JobPosting.objects.all().delete()
            self.stdout.write("Cleared existing job postings.")

        # Get or create a demo recruiter user
        user, created = User.objects.get_or_create(
            username="demo_recruiter",
            defaults={"email": "demo_recruiter@example.com"},
        )
        if created:
            user.set_password("DemoPass123!")
            user.save()

        profile, created = Profile.objects.get_or_create(
            user=user,
            defaults={"role": Profile.Role.EMPLOYER, "phone": "+919876543210"},
        )

        demo_jobs = [
            {
                "title": "Python Developer",
                "description": "We are looking for a skilled Python Developer to join our backend team. You will be responsible for developing and maintaining server-side applications, integrating with third-party APIs, and collaborating with frontend developers.",
                "department": "Engineering",
                "location": "Bangalore",
                "employment_type": JobPosting.EmploymentType.FULL_TIME,
                "required_skills": "Python, Django, REST APIs, PostgreSQL, Git",
                "experience_required": 3,
                "salary_range": "10-15 LPA",
                "source": JobPosting.Source.INDEED,
                "external_reference": "INDEED-2024-001",
                "posting_url": "https://indeed.com/viewjob?q=Python+Developer&l=Bangalore",
                "posting_status": JobPosting.PostingStatus.ACTIVE,
            },
            {
                "title": "Frontend Developer",
                "description": "Join our frontend team to build responsive, accessible user interfaces using React and TypeScript. You will work closely with designers and product managers to deliver high-quality web experiences.",
                "department": "Engineering",
                "location": "Remote",
                "employment_type": JobPosting.EmploymentType.FULL_TIME,
                "required_skills": "React, TypeScript, HTML5, CSS3, Redux, Jest",
                "experience_required": 2,
                "salary_range": "8-12 LPA",
                "source": JobPosting.Source.PORTAL,
                "external_reference": "PORTAL-2024-045",
                "posting_url": "",
                "posting_status": JobPosting.PostingStatus.ACTIVE,
            },
            {
                "title": "Data Analyst",
                "description": "We need a Data Analyst to help us make data-driven decisions. You will analyze large datasets, create dashboards, and provide insights to stakeholders across the organization.",
                "department": "Analytics",
                "location": "Hyderabad",
                "employment_type": JobPosting.EmploymentType.CONTRACT,
                "required_skills": "SQL, Python, Tableau, Excel, Statistics, Power BI",
                "experience_required": 4,
                "salary_range": "12-18 LPA",
                "source": JobPosting.Source.INDEED,
                "external_reference": "INDEED-2024-012",
                "posting_url": "https://indeed.com/viewjob?q=Data+Analyst&l=Hyderabad",
                "posting_status": JobPosting.PostingStatus.DRAFT,
            },
        ]

        created_count = 0
        for job_data in demo_jobs:
            job, was_created = JobPosting.objects.get_or_create(
                external_reference=job_data["external_reference"],
                defaults={**job_data, "created_by": profile},
            )
            if was_created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Created: {job.title} ({job.external_reference})')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Skipped (already exists): {job.title} ({job.external_reference})')
                )

        self.stdout.write(
            self.style.SUCCESS(f"\nDemo data setup complete. {created_count} new job posting(s) created.")
        )
        self.stdout.write("Note: This command does not scrape Indeed or publish automatically.")
