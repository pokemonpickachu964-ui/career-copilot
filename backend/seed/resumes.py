"""Three sample resumes (plain text, rendered to PDF with fpdf2 at seed time)."""

# The three accounts the demo buttons sign you in as.
DEMO_ACCOUNTS = [
    {"name": "Aarav Sharma", "email": "demo.jobseeker@careercopilot.dev", "password": "Demo1234!",
     "role": "jobseeker", "target_countries": ["India", "Germany", "Remote"],
     "target_roles": ["Backend Engineer"], "exp_years": 2.0,
     "resume_files": ["aarav_sharma_backend.pdf"]},
    {"name": "Meera Iyer", "email": "demo.recruiter@careercopilot.dev", "password": "Demo1234!",
     "role": "recruiter", "target_countries": ["India"], "target_roles": [], "exp_years": 0.0,
     "resume_files": []},
    {"name": "Dev Admin", "email": "demo.admin@careercopilot.dev", "password": "Demo1234!",
     "role": "admin", "target_countries": ["India"], "target_roles": [], "exp_years": 0.0,
     "resume_files": []},
]

# Extra seeded job seekers so the recruiter portal has real candidates to rank.
SAMPLE_CANDIDATES = [
    {"name": "Priya Nair", "email": "priya.nair@example.com", "password": "Demo1234!",
     "role": "jobseeker", "target_countries": ["India", "Netherlands"], "target_roles": ["Data Analyst"],
     "exp_years": 4.0, "resume_files": ["priya_nair_data.pdf"]},
    {"name": "Rohan Mehta", "email": "rohan.mehta@example.com", "password": "Demo1234!",
     "role": "jobseeker", "target_countries": ["India"], "target_roles": ["Frontend Engineer"],
     "exp_years": 0.0, "resume_files": ["rohan_mehta_junior.pdf"]},
]

DEMO_PASSWORD = "Demo1234!"

from datetime import date

_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _label(months_back: int) -> str:
    """A month label relative to today, so the seed data never looks stale."""
    today = date.today()
    total = today.year * 12 + (today.month - 1) - months_back
    year, month_index = divmod(total, 12)
    return f"{_MONTHS[month_index]} {year}"


def build_resume_texts() -> dict[str, str]:
    """Sample resumes with dates relative to today (experience ~2 and ~4.5 years)."""
    dates = {
        "j1": _label(14), "i1": _label(24), "j2": _label(14),
        "p1": _label(20), "p2": _label(20), "p3": _label(48),
    }
    texts = dict(_TEMPLATES)
    return {name: body.format(**dates) for name, body in texts.items()}


_TEMPLATES = {
    "aarav_sharma_backend.pdf": """Aarav Sharma
Bengaluru, India | aarav.sharma@example.com | +91 98765 43210
https://github.com/aaravsharma | https://linkedin.com/in/aaravsharma

SUMMARY
Backend engineer with 2 years of experience building Python APIs and data pipelines for fintech and retail products. Comfortable owning a service from design to on-call.

SKILLS
Python, FastAPI, PostgreSQL, Docker, AWS, Redis, pytest, Git, REST API, SQL

EXPERIENCE
Backend Engineer | Nimbus Payments | {j1} - Present
- Built a payments reconciliation service in FastAPI that processes 1.2 million records per day with 99.9% uptime.
- Reduced p95 API latency by 38% by adding Redis caching and query indexes.
- Wrote 140 pytest tests, raising coverage from 51% to 86% and cutting release regressions in half.

Software Engineer Intern | Kite Health | {i1} - {j2}
- Developed a patient appointment API used by 3 clinics, handling 400 bookings per week.
- Automated weekly reporting with Python and PostgreSQL, saving the ops team 6 hours per week.

PROJECTS
OpenLedger
- Built an open-source ledger service with Python, PostgreSQL and Docker; 210 GitHub stars.
- Added GitHub Actions CI with tests, linting and a docker image build on every pull request.

EDUCATION
B.Tech in Computer Science, VIT Vellore, 2023
""",
    "priya_nair_data.pdf": """Priya Nair
Mumbai, India | priya.nair@example.com | +91 91234 56789
https://linkedin.com/in/priyanair

SUMMARY
Data analyst with 4 years of experience turning messy business data into dashboards and decisions for retail and D2C teams.

SKILLS
SQL, Python, Pandas, Power BI, Excel, Statistics, Data Visualization, Airflow, dbt

EXPERIENCE
Senior Data Analyst | Bharat Retail Group | {p1} - Present
- Built 18 Power BI dashboards used daily by 120 store managers, replacing a manual Excel process.
- Analysed a 2.4 million row sales dataset in Pandas to find a 12% revenue lift opportunity in three categories.
- Modelled a churn score with SQL and Python that identified 8,400 at-risk customers, lifting retention campaigns 9%.
- Automated nightly ETL with Airflow and dbt, removing 15 hours of manual reporting each week.

Data Analyst | MetricMinds | {p3} - {p2}
- Delivered weekly cohort analysis for 4 clients, improving campaign targeting accuracy by 21%.
- Documented the data dictionary and trained 6 analysts on the reporting stack.

PROJECTS
Mumbai Rent Tracker
- Scraped 9,000 listings with Python and published an interactive price dashboard.

EDUCATION
B.Sc in Statistics, University of Mumbai, 2020
""",
    "rohan_mehta_junior.pdf": """Rohan Mehta
Pune, India | rohan.mehta@example.com

OBJECTIVE
Looking for a job in software where I can use my skills and grow with the company.

SKILLS
HTML, CSS, JavaScript, React, Git, Java, C

EXPERIENCE
Web Developer | Freelance
- Responsible for making websites for clients.
- Worked on the company website and helped with bug fixes.
- Involved in meetings with the design team.

PROJECTS
Portfolio site
- Made a personal portfolio website using React.

EDUCATION
B.E. Computer Engineering, Pune University, 2024
""",
}

RESUME_TEXTS = build_resume_texts()
