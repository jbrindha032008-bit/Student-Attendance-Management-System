
from flask import Flask, request, redirect, url_for, flash, render_template_string
import sqlite3
from datetime import date

app = Flask(__name__)
app.secret_key = "student_attendance_secret"

DB = "attendance.db"

# ---------------- DATABASE ----------------

def connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def create_database():
    con = connect()

    con.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            roll TEXT UNIQUE NOT NULL,
            department TEXT NOT NULL
        )
    """)

    con.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            att_date TEXT NOT NULL,
            status TEXT NOT NULL,
            FOREIGN KEY(student_id) REFERENCES students(id)
            ON DELETE CASCADE,
            UNIQUE(student_id, att_date)
        )
    """)

    con.commit()
    con.close()


# ---------------- WEBSITE DESIGN ----------------

STYLE = """
<style>
* {box-sizing:border-box}
body {
    margin:0;
    font-family:Arial,sans-serif;
    background:#f0f4fa;
    color:#263445;
}
nav {
    background:#183b70;
    color:white;
    padding:20px;
    display:flex;
    justify-content:space-between;
    align-items:center;
    flex-wrap:wrap;
}
nav a {
    color:white;
    text-decoration:none;
    margin:10px;
    font-weight:bold;
}
main {
    max-width:1100px;
    width:92%;
    margin:35px auto;
}
h1 {color:#183b70}
.cards {
    display:grid;
    grid-template-columns:repeat(3,1fr);
    gap:20px;
    margin:25px 0;
}
.card {
    background:white;
    padding:25px;
    border-radius:12px;
    text-align:center;
    box-shadow:0 3px 12px #0001;
}
.card h1 {font-size:35px;color:#2878d0}
input,select {
    padding:12px;
    margin:7px;
    border:1px solid #ccd5e0;
    border-radius:6px;
}
button,.btn {
    background:#2878d0;
    color:white;
    padding:12px 18px;
    border:0;
    border-radius:6px;
    cursor:pointer;
    text-decoration:none;
    display:inline-block;
}
button:hover,.btn:hover {background:#15569d}
table {
    width:100%;
    border-collapse:collapse;
    background:white;
    margin:20px 0;
}
th,td {
    padding:13px;
    border-bottom:1px solid #ddd;
    text-align:left;
}
th {background:#183b70;color:white}
.success {
    padding:12px;
    background:#d1f0dc;
    color:#17643a;
    border-radius:6px;
}
.present {color:green;font-weight:bold}
.absent {color:red;font-weight:bold}
.formbox {
    background:white;
    padding:20px;
    border-radius:10px;
    margin:20px 0;
}
@media(max-width:650px) {
    .cards {grid-template-columns:1fr}
    nav {display:block}
    nav a {display:inline-block;margin:7px}
    table {font-size:12px}
    th,td {padding:7px}
}
</style>
"""

LAYOUT = """
<!DOCTYPE html>
<html>
<head>
<title>Student Attendance System</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
""" + STYLE + """
</head>
<body>
<nav>
    <h2>🎓 Smart Attendance</h2>
    <div>
        <a href="/">Dashboard</a>
        <a href="/students">Students</a>
        <a href="/attendance">Attendance</a>
        <a href="/report">Reports</a>
    </div>
</nav>
<main>
{% with messages = get_flashed_messages() %}
{% for message in messages %}
<p class="success">{{message}}</p>
{% endfor %}
{% endwith %}
{{ content|safe }}
</main>
</body>
</html>
"""


def page(content, **data):
    return render_template_string(
        LAYOUT,
        content=render_template_string(content, **data)
    )


# ---------------- DASHBOARD ----------------

@app.route("/")
def home():
    con = connect()
    total = con.execute(
        "SELECT COUNT(*) FROM students"
    ).fetchone()[0]

    today = date.today().isoformat()

    present = con.execute("""
        SELECT COUNT(*) FROM attendance
        WHERE att_date=? AND status='Present'
    """, (today,)).fetchone()[0]

    absent = con.execute("""
        SELECT COUNT(*) FROM attendance
        WHERE att_date=? AND status='Absent'
    """, (today,)).fetchone()[0]

    con.close()

    content = """
    <h1>Student Attendance Dashboard</h1>
    <p>Welcome to the Student Attendance Management System.</p>

    <div class="cards">
        <div class="card">
            <h3>Total Students</h3>
            <h1>{{total}}</h1>
        </div>
        <div class="card">
            <h3>Present Today</h3>
            <h1>{{present}}</h1>
        </div>
        <div class="card">
            <h3>Absent Today</h3>
            <h1>{{absent}}</h1>
        </div>
    </div>

    <h3>Today's Date: {{today}}</h3>

    <a class="btn" href="/students">Manage Students</a>
    <a class="btn" href="/attendance">Mark Attendance</a>
    <a class="btn" href="/report">View Reports</a>
    """

    return page(
        content,
        total=total,
        present=present,
        absent=absent,
        today=today
    )


# ---------------- STUDENT MANAGEMENT ----------------

@app.route("/students", methods=["GET", "POST"])
def students():

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        roll = request.form.get("roll", "").strip()
        dept = request.form.get("dept", "").strip()

        if not name or not roll or not dept:
            flash("Please fill in all fields.")
        else:
            con = connect()
            try:
                con.execute("""
                    INSERT INTO students(name,roll,department)
                    VALUES(?,?,?)
                """, (name, roll, dept))
                con.commit()
                flash("Student added successfully!")
            except sqlite3.IntegrityError:
                flash("Roll number already exists!")
            finally:
                con.close()

        return redirect(url_for("students"))

    con = connect()
    records = con.execute(
        "SELECT * FROM students ORDER BY roll"
    ).fetchall()
    con.close()

    content = """
    <h1>Student Management</h1>

    <div class="formbox">
        <h3>Add New Student</h3>
        <form method="POST">
            <input name="name" placeholder="Student Name" required>
            <input name="roll" placeholder="Roll Number" required>
            <input name="dept" placeholder="Department" required>
            <button type="submit">Add Student</button>
        </form>
    </div>

    <h2>Student List</h2>

    <table>
    <tr>
        <th>Roll Number</th>
        <th>Name</th>
        <th>Department</th>
        <th>Action</th>
    </tr>

    {% for s in records %}
    <tr>
        <td>{{s.roll}}</td>
        <td>{{s.name}}</td>
        <td>{{s.department}}</td>
        <td>
            <form method="POST"
                  action="/delete/{{s.id}}"
                  onsubmit="return confirm('Delete student?')">
                <button type="submit">Delete</button>
            </form>
        </td>
    </tr>
    {% else %}
    <tr><td colspan="4">No students added.</td></tr>
    {% endfor %}
    </table>
    """

    return page(content, records=records)


# ---------------- DELETE STUDENT ----------------

@app.route("/delete/<int:sid>", methods=["POST"])
def delete_student(sid):
    con = connect()
    con.execute("DELETE FROM students WHERE id=?", (sid,))
    con.commit()
    con.close()

    flash("Student deleted successfully!")
    return redirect(url_for("students"))


# ---------------- ATTENDANCE ----------------

@app.route("/attendance", methods=["GET", "POST"])
def attendance():

    selected_date = request.values.get(
        "att_date", date.today().isoformat()
    )

    try:
        date.fromisoformat(selected_date)
    except ValueError:
        selected_date = date.today().isoformat()

    con = connect()

    if request.method == "POST":

        records = con.execute(
            "SELECT id FROM students"
        ).fetchall()

        for student in records:
            sid = student["id"]
            status = request.form.get(f"status_{sid}")

            if status in ("Present", "Absent"):
                con.execute("""
                    INSERT INTO attendance
                    (student_id,att_date,status)
                    VALUES(?,?,?)
                    ON CONFLICT(student_id,att_date)
                    DO UPDATE SET status=excluded.status
                """, (sid, selected_date, status))

        con.commit()
        con.close()

        flash("Attendance saved successfully!")
        return redirect(
            url_for("attendance", att_date=selected_date)
        )

    records = con.execute("""
        SELECT s.*, a.status
        FROM students s
        LEFT JOIN attendance a
        ON s.id=a.student_id AND a.att_date=?
        ORDER BY s.roll
    """, (selected_date,)).fetchall()

    history = con.execute("""
        SELECT s.name,s.roll,a.att_date,a.status
        FROM attendance a
        JOIN students s ON s.id=a.student_id
        ORDER BY a.att_date DESC
        LIMIT 30
    """).fetchall()

    con.close()

    content = """
    <h1>Mark Attendance</h1>

    <form method="POST">
        <label>Select Date:</label>
        <input type="date" name="att_date"
               value="{{selected_date}}" required>

        <table>
        <tr>
            <th>Roll Number</th>
            <th>Student Name</th>
            <th>Department</th>
            <th>Status</th>
        </tr>

        {% for s in records %}
        <tr>
            <td>{{s.roll}}</td>
            <td>{{s.name}}</td>
            <td>{{s.department}}</td>
            <td>
                <select name="status_{{s.id}}" required>
                    <option value="">Select</option>
                    <option value="Present"
                    {% if s.status == 'Present' %}selected{% endif %}>
                    Present</option>
                    <option value="Absent"
                    {% if s.status == 'Absent' %}selected{% endif %}>
                    Absent</option>
                </select>
            </td>
        </tr>
        {% else %}
        <tr><td colspan="4">Add students first.</td></tr>
        {% endfor %}
        </table>

        {% if records %}
        <button type="submit">Save Attendance</button>
        {% endif %}
    </form>

    <h2>Recent Attendance History</h2>
    <table>
    <tr>
        <th>Roll No.</th>
        <th>Name</th>
        <th>Date</th>
        <th>Status</th>
    </tr>
    {% for h in history %}
    <tr>
        <td>{{h.roll}}</td>
        <td>{{h.name}}</td>
        <td>{{h.att_date}}</td>
        <td class="{{'present' if h.status == 'Present' else 'absent'}}">
            {{h.status}}
        </td>
    </tr>
    {% else %}
    <tr><td colspan="4">No attendance records.</td></tr>
    {% endfor %}
    </table>
    """

    return page(
        content,
        records=records,
        history=history,
        selected_date=selected_date
    )


# ---------------- ATTENDANCE REPORT ----------------

@app.route("/report")
def report():

    con = connect()

    records = con.execute("""
        SELECT s.id,s.name,s.roll,s.department,
        COUNT(a.id) AS total,
        SUM(CASE WHEN a.status='Present' THEN 1 ELSE 0 END)
        AS present
        FROM students s
        LEFT JOIN attendance a ON s.id=a.student_id
        GROUP BY s.id
        ORDER BY s.roll
    """).fetchall()

    con.close()

    content = """
    <h1>Attendance Reports</h1>

    <table>
    <tr>
        <th>Roll Number</th>
        <th>Name</th>
        <th>Department</th>
        <th>Present Days</th>
        <th>Total Days</th>
        <th>Percentage</th>
    </tr>

    {% for s in records %}
    <tr>
        <td>{{s.roll}}</td>
        <td>{{s.name}}</td>
        <td>{{s.department}}</td>
        <td>{{s.present or 0}}</td>
        <td>{{s.total}}</td>
        <td>
        {% if s.total > 0 %}
            {{ "%.1f"|format((s.present or 0)*100/s.total) }}%
        {% else %}
            0%
        {% endif %}
        </td>
    </tr>
    {% else %}
    <tr><td colspan="6">No students found.</td></tr>
    {% endfor %}
    </table>
    """

    return page(content, records=records)


# ---------------- START APPLICATION ----------------

if __name__ == "__main__":
    create_database()
    app.run(debug=True)
