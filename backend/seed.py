"""Initial resume content (created on first run only). Entries that were commented out
in the original LaTeX are imported as hidden entries so nothing is lost."""
from uuid import uuid4


def E(**k):
    return {"id": uuid4().hex[:8], "visible": True, **k}


def P(title, dates, bullets, tech="", visible=True):
    return E(title=title, tech=tech, dates=dates, bullets=bullets, visible=visible)



def make_seed():
    return {
        "schema": 1,
        "settings": {
            "section_heading_color": "#00FFFF"
        },
        "profile": {
            "name": "Alex Example",
            "subtitle": "Computer Science Student",
            "email": "alex.example@example.com",
            "phone": "+1 555 010 1234",
            "linkedin": "linkedin.com/in/example",
            "github": "github.com/example"
        },
        "sections": [
            {
                "id": "education",
                "title": "EDUCATION",
                "type": "education",
                "visible": True,
                "entries": [
                    E(
                        title="B.Sc. in Computer Science",
                        dates="September 2022 -- May 2026",
                        institution="Example University",
                        score="GPA: 3.8/4.0"
                    )
                ]
            },
            {
                "id": "skills",
                "title": "TECHNICAL SKILLS",
                "type": "skills",
                "visible": True,
                "entries": [
                    E(
                        label="Programming",
                        items="Python, Java, C++, SQL"
                    ),
                    E(
                        label="Tools",
                        items="Git, Docker, Linux"
                    ),
                    E(
                        label="Frameworks",
                        items="Flask, React"
                    )
                ]
            },
            {
                "id": "experience",
                "title": "PROFESSIONAL EXPERIENCE",
                "type": "experience",
                "visible": True,
                "entries": [
                    E(
                        title="Software Engineering Intern",
                        company="Example Technologies",
                        location="Example City",
                        dates="June 2025 -- August 2025",
                        bullets=[
                            "Developed and tested software features.",
                            "Improved application reliability through debugging.",
                            "Collaborated with a development team."
                        ]
                    )
                ]
            },
            {
                "id": "projects",
                "title": "PROJECTS",
                "type": "projects",
                "visible": True,
                "entries": [
                    P(
                        "Task Management Application",
                        "January 2025",
                        [
                            "Built a web application for managing tasks.",
                            "Implemented user authentication and CRUD operations."
                        ],
                        tech="Python, Flask, SQLite"
                    ),
                    P(
                        "Data Analysis Dashboard",
                        "March 2025",
                        [
                            "Created a dashboard to visualize sample datasets.",
                            "Implemented filtering and interactive charts."
                        ],
                        tech="Python, Pandas, JavaScript"
                    )
                ]
            },
            {
                "id": "positions",
                "title": "POSITIONS OF RESPONSIBILITY",
                "type": "positions",
                "visible": True,
                "entries": [
                    E(
                        title="Technical Club Member",
                        org="Example Computer Society",
                        location="Example University",
                        dates="September 2023 -- May 2024",
                        bullets=[
                            "Helped organize technical workshops.",
                            "Supported student programming activities."
                        ]
                    )
                ]
            },
            {
                "id": "certs",
                "title": "CERTIFICATIONS AND COURSES",
                "type": "certs",
                "visible": True,
                "entries": [
                    E(
                        title="Introduction to Python",
                        dates="January 2025"
                    ),
                    E(
                        title="Fundamentals of Cybersecurity",
                        dates="February 2025"
                    )
                ]
            }
        ]
    }
