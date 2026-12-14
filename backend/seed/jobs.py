"""60 sample jobs. Clearly labelled "Sample" in the UI; dates are relative to today.

Columns: title, company, location, country, remote, visa, salary_min, salary_max,
currency, skills, min_exp_years, education, days_ago
"""

ROWS: list[tuple] = [
    # ---------- India ----------
    ("Backend Engineer (Python)", "Nimbus Payments", "Bengaluru, India", "India", False, False, 1800000, 2800000, "INR",
     ["Python", "FastAPI", "PostgreSQL", "Docker", "REST API"], 2, "B.Tech", 2),
    ("Full Stack Developer", "Kite Health", "Pune, India", "India", False, False, 1400000, 2200000, "INR",
     ["React", "TypeScript", "Node.js", "MySQL", "REST API"], 2, "B.Tech", 4),
    ("Data Analyst", "Bharat Retail Group", "Mumbai, India", "India", False, False, 900000, 1500000, "INR",
     ["SQL", "Python", "Excel", "Power BI", "Statistics"], 1, "B.Sc", 6),
    ("Machine Learning Engineer", "Sarathi AI", "Bengaluru, India", "India", False, False, 2200000, 3500000, "INR",
     ["Python", "scikit-learn", "PyTorch", "NLP", "Docker", "AWS"], 3, "M.Tech", 3),
    ("Frontend Engineer (React)", "Craftly", "Gurugram, India", "India", True, False, 1500000, 2400000, "INR",
     ["React", "TypeScript", "Tailwind CSS", "Redux", "Accessibility"], 2, "B.Tech", 8),
    ("DevOps Engineer", "Sagar Cloud", "Hyderabad, India", "India", False, False, 1600000, 2600000, "INR",
     ["AWS", "Kubernetes", "Terraform", "Docker", "CI/CD", "Linux"], 3, "B.Tech", 5),
    ("Android Developer", "Yatra Mobility", "Chennai, India", "India", False, False, 1200000, 2000000, "INR",
     ["Kotlin", "Android", "REST API", "Git", "Unit Testing"], 2, "B.Tech", 12),
    ("Product Manager", "Vyapar SaaS", "Bengaluru, India", "India", False, False, 2500000, 4000000, "INR",
     ["Product Management", "Agile", "Analytics", "SQL", "Stakeholder Management"], 4, "MBA", 9),
    ("QA Automation Engineer", "TestBuddy", "Noida, India", "India", True, False, 1000000, 1700000, "INR",
     ["Selenium", "Python", "pytest", "End-to-End Testing", "Jira"], 2, "B.Tech", 7),
    ("Data Engineer", "Pipeline Works", "Pune, India", "India", False, False, 1700000, 2700000, "INR",
     ["Python", "SQL", "Airflow", "ETL", "Apache Spark", "AWS"], 3, "B.Tech", 10),
    ("UI/UX Designer", "Design Loop", "Mumbai, India", "India", True, False, 900000, 1600000, "INR",
     ["Figma", "UI Design", "UX Design", "Design Systems", "Accessibility"], 2, "Bachelor", 14),
    ("Technical Recruiter", "Talent Spring", "Mumbai, India", "India", False, False, 700000, 1200000, "INR",
     ["Recruitment", "ATS", "Communication", "Stakeholder Management", "HR Operations"], 2, "Bachelor", 11),
    ("Java Backend Developer", "FinCore Systems", "Hyderabad, India", "India", False, False, 1400000, 2300000, "INR",
     ["Java", "Spring Boot", "Microservices", "PostgreSQL", "Kafka"], 3, "B.Tech", 16),
    ("Business Analyst", "MetricMinds", "Gurugram, India", "India", False, False, 1000000, 1700000, "INR",
     ["SQL", "Excel", "Analytics", "Communication", "Stakeholder Management"], 2, "Bachelor", 13),
    ("Support Engineer", "HelpDesk Hero", "Kochi, India", "India", True, False, 500000, 850000, "INR",
     ["Customer Support", "SQL", "Linux", "Communication", "Documentation"], 0, "", 18),
    ("Security Engineer", "RakshaSec", "Bengaluru, India", "India", False, False, 2000000, 3200000, "INR",
     ["Security", "Penetration Testing", "OWASP", "Linux", "Python"], 3, "B.Tech", 6),
    ("React Native Developer", "AppNest", "Ahmedabad, India", "India", True, False, 1100000, 1900000, "INR",
     ["React Native", "TypeScript", "REST API", "Git", "Expo"], 2, "B.Tech", 15),
    ("Data Science Intern", "Sarathi AI", "Bengaluru, India", "India", False, False, 300000, 480000, "INR",
     ["Python", "Pandas", "NumPy", "Statistics", "Machine Learning"], 0, "B.Tech", 4),
    ("Digital Marketing Executive", "Growth Kite", "Delhi, India", "India", False, False, 500000, 900000, "INR",
     ["Digital Marketing", "SEO", "Content Marketing", "Analytics", "Excel"], 1, "Bachelor", 20),
    ("Site Reliability Engineer", "Sagar Cloud", "Bengaluru, India", "India", False, False, 2000000, 3400000, "INR",
     ["Linux", "Kubernetes", "Prometheus", "Grafana", "Go", "Terraform"], 4, "B.Tech", 8),
    ("Junior Frontend Developer", "Craftly", "Remote (India)", "India", True, False, 700000, 1200000, "INR",
     ["JavaScript", "HTML", "CSS", "React", "Git"], 0, "", 1),
    ("Sales Executive (SaaS)", "Vyapar SaaS", "Mumbai, India", "India", False, False, 600000, 1400000, "INR",
     ["Sales", "Communication", "Analytics", "Excel"], 1, "Bachelor", 22),
    # ---------- United States ----------
    ("Senior Backend Engineer", "Harbor Labs", "Austin, TX, USA", "United States", False, True, 150000, 195000, "USD",
     ["Python", "PostgreSQL", "AWS", "Docker", "REST API", "Kubernetes"], 5, "Bachelor", 3),
    ("Frontend Engineer", "Lumen Health", "San Francisco, CA, USA", "United States", False, True, 140000, 185000, "USD",
     ["React", "TypeScript", "GraphQL", "Accessibility", "Jest"], 3, "Bachelor", 5),
    ("Data Scientist", "Northwind Analytics", "New York, NY, USA", "United States", False, False, 135000, 175000, "USD",
     ["Python", "Pandas", "scikit-learn", "SQL", "Statistics", "Data Visualization"], 3, "Master", 7),
    ("ML Platform Engineer", "Vertex Robotics", "Boston, MA, USA", "United States", False, True, 160000, 210000, "USD",
     ["Python", "MLOps", "Kubernetes", "AWS", "PyTorch", "Docker"], 4, "Master", 9),
    ("Backend Engineer (Go)", "Tidal Systems", "Seattle, WA, USA", "United States", True, True, 150000, 200000, "USD",
     ["Go", "gRPC", "PostgreSQL", "Kubernetes", "Microservices"], 4, "Bachelor", 2),
    ("Mobile Engineer (iOS)", "Pine App Studio", "Denver, CO, USA", "United States", True, False, 130000, 170000, "USD",
     ["Swift", "iOS", "REST API", "Git", "Unit Testing"], 3, "Bachelor", 11),
    ("Data Engineer", "Riverbed Data", "Chicago, IL, USA", "United States", False, True, 130000, 175000, "USD",
     ["Python", "SQL", "Airflow", "Snowflake", "dbt", "AWS"], 3, "Bachelor", 6),
    ("Product Manager (Growth)", "Beacon Apps", "Remote (USA)", "United States", True, False, 145000, 190000, "USD",
     ["Product Management", "Analytics", "SQL", "Agile", "Communication"], 5, "Bachelor", 4),
    ("DevOps Engineer", "Steel Thread", "Remote (USA)", "United States", True, False, 135000, 180000, "USD",
     ["AWS", "Terraform", "Kubernetes", "CI/CD", "Linux", "Prometheus"], 3, "Bachelor", 12),
    ("QA Engineer", "Latch Testing", "Remote (USA)", "United States", True, False, 95000, 135000, "USD",
     ["Playwright", "TypeScript", "End-to-End Testing", "CI/CD", "Jest"], 2, "Bachelor", 10),
    ("Security Analyst", "Gatehouse Security", "Washington, DC, USA", "United States", False, False, 110000, 145000, "USD",
     ["Security", "OWASP", "Penetration Testing", "Communication", "Linux"], 2, "Bachelor", 17),
    ("Machine Learning Engineer", "Corvus AI", "Palo Alto, CA, USA", "United States", False, True, 175000, 230000, "USD",
     ["Python", "Deep Learning", "PyTorch", "TensorFlow", "NLP", "AWS"], 4, "PhD", 8),
    ("UX Researcher", "Ember Design", "Remote (USA)", "United States", True, False, 105000, 140000, "USD",
     ["UX Design", "Figma", "Communication", "Analytics", "Documentation"], 3, "Bachelor", 19),
    ("Full Stack Engineer", "Copper Stack", "Remote (USA)", "United States", True, True, 125000, 170000, "USD",
     ["Node.js", "React", "TypeScript", "PostgreSQL", "Docker", "AWS"], 3, "Bachelor", 5),
    # ---------- Europe ----------
    ("Backend Engineer (Python)", "Nordwind GmbH", "Berlin, Germany", "Germany", False, True, 65000, 85000, "EUR",
     ["Python", "Django", "PostgreSQL", "Docker", "REST API", "AWS"], 3, "Bachelor", 6),
    ("Frontend Engineer (Vue)", "Alpen Digital", "Munich, Germany", "Germany", False, True, 60000, 80000, "EUR",
     ["Vue", "TypeScript", "CSS", "Jest", "Accessibility", "Git"], 2, "Bachelor", 13),
    ("Data Engineer", "Amstel Data", "Amsterdam, Netherlands", "Netherlands", True, True, 62000, 82000, "EUR",
     ["Python", "SQL", "Apache Spark", "Airflow", "dbt", "Kafka"], 3, "Bachelor", 9),
    ("ML Engineer", "Lumen Paris", "Paris, France", "France", False, False, 55000, 72000, "EUR",
     ["Python", "Machine Learning", "scikit-learn", "NLP", "Docker", "MLOps"], 3, "Master", 15),
    ("DevOps Engineer", "Fjord Systems", "Stockholm, Sweden", "Sweden", True, True, 58000, 76000, "EUR",
     ["Docker", "Kubernetes", "Terraform", "AWS", "Linux", "CI/CD"], 4, "Bachelor", 7),
    ("Product Designer", "Betula", "Barcelona, Spain", "Spain", True, False, 42000, 58000, "EUR",
     ["Figma", "UI Design", "UX Design", "Design Systems", "Accessibility"], 3, "Bachelor", 21),
    ("Site Reliability Engineer", "Helios Cloud", "Dublin, Ireland", "Ireland", True, True, 70000, 92000, "EUR",
     ["Linux", "Kubernetes", "Prometheus", "Grafana", "Python", "Terraform"], 4, "Bachelor", 11),
    # ---------- Remote / other ----------
    ("Senior Full Stack Engineer", "Orbit Remote", "Remote (Worldwide)", "Remote", True, False, 90000, 130000, "USD",
     ["React", "Node.js", "TypeScript", "PostgreSQL", "AWS", "Docker"], 5, "Bachelor", 2),
    ("Python Automation Engineer", "Script Farms", "Remote (Worldwide)", "Remote", True, False, 55000, 80000, "USD",
     ["Python", "Bash", "Linux", "Docker", "pytest", "CI/CD"], 2, "Bachelor", 4),
    ("Technical Writer", "Docu Collective", "Remote (Worldwide)", "Remote", True, False, 45000, 65000, "USD",
     ["Documentation", "Communication", "Git", "OpenAPI", "Markdown"], 2, "Bachelor", 14),
    ("Open Source Maintainer (Rust)", "Ferrum Guild", "Remote (Worldwide)", "Remote", True, False, 70000, 100000, "USD",
     ["Rust", "C++", "Git", "Linux", "Documentation"], 4, "Bachelor", 8),
    ("Backend Engineer", "Sahil Gulf Tech", "Dubai, UAE", "United Arab Emirates", False, True, 180000, 260000, "AED",
     ["Python", "FastAPI", "PostgreSQL", "Docker", "AWS"], 3, "Bachelor", 5),
    ("Frontend Engineer", "Merlion Commerce", "Singapore", "Singapore", False, True, 90000, 130000, "SGD",
     ["React", "TypeScript", "Next.js", "Tailwind CSS", "GraphQL"], 3, "Bachelor", 10),
    ("Data Analyst", "Maple Insights", "Toronto, Canada", "Canada", False, True, 80000, 105000, "CAD",
     ["SQL", "Python", "Power BI", "Excel", "Statistics", "Communication"], 2, "Bachelor", 12),
    ("DevOps Engineer", "Kangaroo Cloud", "Sydney, Australia", "Australia", False, True, 120000, 155000, "AUD",
     ["AWS", "Terraform", "Kubernetes", "Docker", "Linux", "CI/CD"], 4, "Bachelor", 9),
    ("ML Engineer", "Maple AI", "Remote (Canada)", "Canada", True, True, 110000, 145000, "CAD",
     ["Python", "Machine Learning", "PyTorch", "NLP", "Docker", "AWS"], 3, "Master", 6),
    ("Engineering Manager", "Global Grid", "Remote (Worldwide)", "Remote", True, False, 120000, 160000, "USD",
     ["Leadership", "Communication", "Agile", "System Design", "Python", "Stakeholder Management"], 8, "Bachelor", 3),
    ("Junior Data Analyst", "Bright Ledger", "Manchester, United Kingdom", "United Kingdom", True, False, 32000, 42000, "GBP",
     ["Excel", "SQL", "Data Visualization", "Statistics", "Communication"], 0, "", 1),
    ("Analytics Engineer", "Cobalt Data", "Remote (Worldwide)", "Remote", True, False, 85000, 115000, "USD",
     ["dbt", "SQL", "BigQuery", "Python", "Data Warehousing", "Git"], 3, "Bachelor", 13),
    ("Customer Success Engineer", "Relay Support", "Remote (Worldwide)", "Remote", True, False, 50000, 70000, "USD",
     ["Customer Support", "SQL", "Communication", "Documentation", "Git"], 2, "Bachelor", 16),
    ("Game Developer (C++)", "Pixel Forge", "Warsaw, Poland", "Poland", False, False, 45000, 65000, "EUR",
     ["C++", "C#", "Git", "Mathematics"], 3, "Bachelor", 22),
    ("Embedded Software Engineer", "Volt Motors", "Pune, India", "India", False, False, 1200000, 1900000, "INR",
     ["C", "C++", "Embedded Systems", "Linux", "Git"], 3, "B.Tech", 19),
    ("Research Engineer (NLP)", "Bhasha Labs", "Remote (Worldwide)", "Remote", True, False, 95000, 135000, "USD",
     ["Python", "NLP", "Deep Learning", "PyTorch", "Embeddings", "LLM"], 4, "PhD", 5),
    ("Platform Engineer", "Iron Bridge", "Remote (Worldwide)", "Remote", True, False, 100000, 140000, "USD",
     ["Kubernetes", "Go", "Terraform", "AWS", "Linux", "Observability"], 5, "Bachelor", 8),
]


def _jd(title: str, company: str, location: str, skills: list[str], years: float, education: str) -> str:
    skill_line = ", ".join(skills)
    exp = f"{years:g}+ years of professional experience" if years else "0-1 years of experience (freshers welcome)"
    edu = f", {education} or equivalent" if education else ""
    return (
        f"{company} is hiring a {title} in {location}.\n\n"
        f"About the role\nYou will own features end to end, work with product and design, and keep quality high "
        f"as the team grows. We care about clear written communication and small, reviewable changes.\n\n"
        f"Requirements\n- {exp}{edu}\n- Strong hands-on experience with {skill_line}\n"
        f"- Comfortable with code review, testing and on-call basics\n- Good written English\n\n"
        f"Nice to have\n- Prior product company experience\n- Open-source contributions\n\n"
        f"What we offer\n- Competitive pay, learning budget and flexible hours\n"
        f"- Clear career ladder with twice-yearly reviews\n\n"
        f"Tech you will use: {skill_line}."
    )


def build_jobs() -> list[dict]:
    """Return plain dicts ready to merge into the jobs table."""
    from datetime import datetime, timedelta, timezone

    now = datetime.now(timezone.utc)
    jobs = []
    for index, row in enumerate(ROWS, start=1):
        (title, company, location, country, remote, visa, smin, smax, currency,
         skills, years, education, days_ago) = row
        jobs.append({
            "source": "seed",
            "source_id": f"seed-{index:03d}",
            "title": title,
            "company": company,
            "location": location,
            "country": country,
            "is_remote": bool(remote),
            "visa_sponsorship": bool(visa),
            "salary_min": float(smin),
            "salary_max": float(smax),
            "currency": currency,
            "jd_text": _jd(title, company, location, skills, years, education),
            "skills": skills,
            "min_exp_years": float(years),
            "education": education,
            "url": "",  # synthetic sample posting: there is no real listing to link to
            "posted_at": now - timedelta(days=days_ago),
            "active": True,
        })
    return jobs
