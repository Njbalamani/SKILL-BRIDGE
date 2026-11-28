# Demo data

Run:

```powershell
python manage.py seed_demo_data
```

The command is safe to rerun and creates or refreshes:

- 18 skills and 6 courses.
- Six accounts: admin, mentor, placement officer and three students.
- Student profiles, skill records, goals, projects, certifications, learning tasks, enrolments and assessment results.
- Jobs, internships and an internally tracked application.
- Placement eligibility for the first student.
- Four assessments with question banks and one completed attempt.
- Interview questions, mentor assignment, task, feedback and session.
- A notification, skill-gap analysis, career roadmap and resume analysis.

All demo accounts use password `Demo@12345`.

| Email | Role |
| --- | --- |
| `admin@skillbridge.local` | Administrator |
| `mentor@skillbridge.local` | Mentor |
| `placement@skillbridge.local` | Placement officer |
| `student@skillbridge.local` | Student |
| `ananya@skillbridge.local` | Student |
| `karthik@skillbridge.local` | Student |

For deterministic seeding, run with `AI_ENABLED=False` in `.env` or in the shell environment. The fallback engine still creates complete analyses and roadmaps.
