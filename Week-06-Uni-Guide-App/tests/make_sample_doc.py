"""Generates a stand-in 'Computer Science Student Guide' matching the brief's test questions.
Replace with the official sample document supplied by your course."""
from docx import Document

d = Document()
d.add_heading("Northstar University – Computer Science Student Guide", 0)
d.add_paragraph("This guide summarises key academic rules and the study plan for Computer Science students.")

d.add_heading("1. Attendance Policy", 1)
d.add_paragraph("Students must attend at least 75% of scheduled classes in every course. "
                "Students below the minimum attendance requirement of 75% may be barred from the final examination.")
d.add_paragraph("Absences supported by medical documentation should be reported to the Academic Advising Office within 5 working days.")

d.add_heading("2. Grading and GPA Calculation", 1)
d.add_paragraph("Grade points are on a 4.0 scale. GPA is calculated as the sum of (grade points × credit hours) "
                "for all courses divided by the total credit hours.")
d.add_paragraph("Example: 3.7 in a 3-credit course and 3.0 in a 3-credit course gives (3.7×3 + 3.0×3) / 6 = 3.35.")
d.add_paragraph("A student must maintain a cumulative GPA of at least 2.0 to remain in good academic standing.")

d.add_heading("3. Course Catalog", 1)
t = d.add_table(rows=1, cols=4)
t.style = "Table Grid"
for c, h in zip(t.rows[0].cells, ["Code", "Course", "Credits", "Prerequisites"]):
    c.text = h
rows = [
    ("CS101", "Introduction to Computer Science", "3", "None"),
    ("CS102", "Python Programming", "3", "CS101"),
    ("CS201", "Data Structures", "3", "CS102"),
    ("CS210", "Database Systems", "3", "CS201"),
    ("STAT201", "Statistics", "3", "None"),
    ("CS301", "Machine Learning", "3", "CS102 (Python Programming) and STAT201 (Statistics)"),
]
for r in rows:
    cells = t.add_row().cells
    for c, v in zip(cells, r):
        c.text = v

d.add_heading("4. Registration Rules", 1)
d.add_paragraph("Students may register for a course only after passing all of its listed prerequisites. "
                "The sample study plan lists Statistics (STAT201) as a prerequisite for Machine Learning (CS301).")
d.add_paragraph("A full-time student registers for 12 to 18 credit hours per semester. Changes to registration "
                "are allowed during the first two weeks of the semester.")

d.add_heading("5. Study Plan Overview", 1)
d.add_paragraph("Year 1: CS101, CS102. Year 2: CS201, CS210, STAT201. Year 3: CS301 and electives.")

d.add_heading("6. Contact", 1)
d.add_paragraph("For questions not covered in this guide, contact the Academic Advising Office.")
d.save("sample_docs/Computer_Science_Student_Guide.docx")
print("saved")
