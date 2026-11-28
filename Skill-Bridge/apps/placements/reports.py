"""Placement reporting helpers (CSV and PDF)."""

from __future__ import annotations

import io

from django.http import HttpResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from apps.opportunities.models import JobApplication
from apps.placements.models import PlacementEligibility
from apps.students.models import StudentProfile


def placement_rows():
    rows = []
    for student in StudentProfile.objects.select_related("user").prefetch_related("student_skills"):
        eligibility = PlacementEligibility.objects.filter(student=student).first()
        attempts = student.attempts.filter(status="completed")
        average = sum(float(a.percentage) for a in attempts) / attempts.count() if attempts.exists() else 0
        skills = ", ".join(item.skill.name for item in student.student_skills.all())
        rows.append(
            {
                "student": student.user.full_name,
                "email": student.user.email,
                "department": student.department,
                "cgpa": student.cgpa or "",
                "skills": skills,
                "average_assessment": round(average, 1),
                "applications": student.applications.count(),
                "selected": student.applications.filter(status=JobApplication.Status.SELECTED).count(),
                "eligible": "Yes" if eligibility and eligibility.is_eligible else "No",
            }
        )
    return rows


def _csv_safe(value):
    if isinstance(value, str) and value[:1] in "=+-@\t\r":
        return "'" + value
    return value


def export_csv() -> HttpResponse:
    import csv

    rows = placement_rows()
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="skillbridge-placement-report.csv"'
    if rows:
        writer = csv.DictWriter(response, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows([{key: _csv_safe(value) for key, value in row.items()} for row in rows])
    return response


def export_pdf() -> HttpResponse:
    rows = placement_rows()
    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="skillbridge-placement-report.pdf"'
    buffer = io.BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = [Paragraph("SkillBridge Placement Report", styles["Title"]), Spacer(1, 12)]
    headers = ["Name", "Department", "CGPA", "Avg %", "Apps", "Selected", "Eligible"]
    data = [headers]
    for row in rows:
        data.append(
            [
                str(row["student"])[:28],
                str(row["department"])[:18],
                str(row["cgpa"]),
                str(row["average_assessment"]),
                str(row["applications"]),
                str(row["selected"]),
                row["eligible"],
            ]
        )
    table = Table(data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#3B2A7A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F0FA")]),
            ]
        )
    )
    story.append(table)
    document.build(story)
    response.write(buffer.getvalue())
    return response
