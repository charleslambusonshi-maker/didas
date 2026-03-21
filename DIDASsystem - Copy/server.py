from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import os
from datetime import datetime
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash
import pymysql
import sys

load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", os.urandom(24).hex())

# -----------------------------
# DATABASE CONNECTION
# -----------------------------
def get_db_connection():
    return pymysql.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", "charles12323"),
        database=os.getenv("DB_NAME", "didas"),
        cursorclass=pymysql.cursors.DictCursor
    )

# -----------------------------
# GLOBAL LATEST SCAN
# -----------------------------
latest_scan = {}

# -----------------------------
# ADMIN CONFIG
# -----------------------------
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@school.com")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "password123")

def ensure_admin_user():
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM Teachers WHERE email=%s", (ADMIN_EMAIL,))
        user = cursor.fetchone()
        if not user:
            hashed = generate_password_hash(ADMIN_PASSWORD, method="pbkdf2:sha256", salt_length=16)
            cursor.execute(
                "INSERT INTO Teachers (fullname, email, id_number, password) VALUES (%s,%s,%s,%s)",
                ("System Admin", ADMIN_EMAIL, "ADMIN001", hashed)
            )
            conn.commit()
            cursor.execute("SELECT * FROM Teachers WHERE email=%s", (ADMIN_EMAIL,))
            user = cursor.fetchone()
    finally:
        conn.close()
    return user

# -----------------------------
# ROUTES
# -----------------------------

# LANDING PAGE
@app.route("/")
def landing_page():
    return render_template("landingpage.html")

# ABOUT PAGE
@app.route("/about")
def about_page():
    return render_template("About.html")

# AUTH LOGIN / REGISTER
@app.route("/auth", methods=["GET", "POST"])
def auth_page():
    ensure_admin_user()
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT * FROM Teachers WHERE email=%s", (email,))
            user = cursor.fetchone()
        finally:
            conn.close()

        if user and check_password_hash(user["password"], password):
            session["teacher_id"] = user["id"]
            session["fullname"] = user["fullname"]
            flash("Login successful!")
            return redirect(url_for("dashboard_page"))

        # Admin fallback
        if email == ADMIN_EMAIL and password == ADMIN_PASSWORD:
            user = ensure_admin_user()
            session["teacher_id"] = user["id"]
            session["fullname"] = user["fullname"]
            flash("Login successful (admin fallback)!")
            return redirect(url_for("dashboard_page"))

        flash("Invalid email or password")
    return render_template("register-login.html")

# REGISTER TEACHER
@app.route("/register", methods=["POST"])
def register():
    fullname = request.form.get("fullname")
    email = request.form.get("email")
    id_number = request.form.get("id_number")
    password = request.form.get("password")
    hashed = generate_password_hash(password, method="pbkdf2:sha256", salt_length=16)

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM Teachers WHERE email=%s OR id_number=%s", (email, id_number))
        if cursor.fetchone():
            flash("Email or ID already exists")
            return redirect(url_for("auth_page") + "#registerForm")

        cursor.execute(
            "INSERT INTO Teachers (fullname, email, id_number, password) VALUES (%s,%s,%s,%s)",
            (fullname, email, id_number, hashed)
        )
        conn.commit()
    finally:
        conn.close()

    flash("Registration successful! Please login")
    return redirect(url_for("auth_page") + "#registerForm")

# LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully!")
    return redirect(url_for("auth_page"))

# DASHBOARD
@app.route("/dashboard")
def dashboard_page():
    if "teacher_id" not in session:
        return redirect(url_for("auth_page"))

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM Teachers WHERE id=%s", (session["teacher_id"],))
        user = cursor.fetchone()

        cursor.execute("SELECT COUNT(*) as total FROM Students WHERE teacher_id=%s", (session["teacher_id"],))
        total = cursor.fetchone()['total']

        cursor.execute("SELECT COUNT(*) as present FROM Students WHERE teacher_id=%s AND status='present'", (session["teacher_id"],))
        present = cursor.fetchone()['present']

        cursor.execute("SELECT COUNT(*) as absent FROM Students WHERE teacher_id=%s AND status='absent'", (session["teacher_id"],))
        absent = cursor.fetchone()['absent']

        cursor.execute("SELECT * FROM Students WHERE teacher_id=%s ORDER BY name LIMIT 6", (session["teacher_id"],))
        students = cursor.fetchall()
    finally:
        conn.close()

    rate = round((present / total) * 100, 1) if total else 0
    weekly_data = {
        'Monday': {'present_pct': 95, 'absent_pct': 5},
        'Tuesday': {'present_pct': 90, 'absent_pct': 10},
        'Wednesday': {'present_pct': 85, 'absent_pct': 15},
        'Thursday': {'present_pct': 92, 'absent_pct': 8},
        'Friday': {'present_pct': 98, 'absent_pct': 2}
    }

    return render_template("TeacherDashboard.html",
                           fullname=user['fullname'],
                           total_students=total,
                           present=present,
                           absent=absent,
                           rate=rate,
                           students=students,
                           weekly_data=weekly_data,
                           last_scan=latest_scan)
@app.route("/assign_rfid/<int:student_id>", methods=["POST"])
def assign_rfid(student_id):
    if "teacher_id" not in session:
        return jsonify({"error": "Not logged in"}), 403

    data = request.get_json()
    uid = data.get("rfid_uid")

    if not uid:
        return jsonify({"error": "UID required"}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE Students SET rfid_uid=%s WHERE id=%s AND teacher_id=%s",
            (uid, student_id, session["teacher_id"])
        )
        conn.commit()
    finally:
        conn.close()

    return jsonify({"message": "RFID assigned successfully"})
last_uid = None

@app.route('/api/last_scan')
def last_scan():
    return jsonify({"uid": last_uid})
@app.route("/rfid-scan", methods=["POST"])
@app.route("/api/rfid_scan", methods=["POST"])
def api_rfid_scan():
    """
    Receives an RFID scan from Arduino or Python script and updates student status.
    Expects JSON payload: {"uid": "<rfid_uid>"}
    """
    global latest_scan

    # Get JSON payload
    data = request.get_json()
    if not data or "uid" not in data:
        return jsonify({"error": "RFID UID required"}), 400

    rfid_uid = data["uid"].strip()

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Find student by RFID UID
        cursor.execute("SELECT * FROM Students WHERE rfid_uid=%s", (rfid_uid,))
        student = cursor.fetchone()

        if not student:
            # Unknown RFID
            latest_scan = {
                "uid": rfid_uid,
                "status": "unknown",
                "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            return jsonify({"error": "RFID not registered", "scan": latest_scan}), 404

        # Update student status to present
        cursor.execute(
            "UPDATE Students SET status='present', updated_at=CURRENT_TIMESTAMP WHERE id=%s",
            (student['id'],)
        )
        # Log attendance
        cursor.execute(
            "INSERT INTO AttendanceLogs (student_id, teacher_id, status) VALUES (%s, %s, 'present')",
            (student['id'], student['teacher_id'])
        )
        conn.commit()

        # Update latest scan
        latest_scan = {
            "uid": rfid_uid,
            "student_id": student['id'],
            "name": student['name'],
            "status": "present",
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

    finally:
        conn.close()

    return jsonify({"message": "Scan recorded", "student": latest_scan})

# -----------------------------
# API: LAST SCAN
# -----------------------------
@app.route("/api/last_scan", methods=["GET"])
def api_last_scan():
    """
    Returns the latest RFID scan.
    """
    if not latest_scan:
        return jsonify({"message": "No scan yet"}), 200
    return jsonify(latest_scan)

@app.route("/scanner-heartbeat", methods=["POST"])
def scanner_heartbeat():
    data = request.get_json()
    if not data or "port" not in data:
        return jsonify({"error": "Port required"}), 400
    port = data["port"]
    print(f"[HEARTBEAT {port}] Scanner online", file=sys.stderr, flush=True)
    return jsonify({"status": "ok"})
    return jsonify({"status": "ok", "message": f"Heartbeat received from {port}"})

@app.route("/scanner-offline", methods=["POST"])
def scanner_offline():
    data = request.get_json()
    if not data or "port" not in data:
        return jsonify({"error": "Port required"}), 400
    port = data["port"]
    print(f"[OFFLINE {port}] Scanner disconnected", file=sys.stderr, flush=True)
    return jsonify({"status": "ok"})



# -----------------------------
# API: STUDENT COUNTS
# -----------------------------
@app.route("/api/total_students")
def api_student_counts():
    """
    Returns real-time counts of students: total, present, absent, rate.
    """
    if "teacher_id" not in session:
        return jsonify({"error":"Not logged in"}), 403

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT COUNT(*) as total FROM Students WHERE teacher_id=%s", (session["teacher_id"],))
        total = cursor.fetchone()['total']

        cursor.execute("SELECT COUNT(*) as present FROM Students WHERE teacher_id=%s AND status='present'", (session["teacher_id"],))
        present = cursor.fetchone()['present']

        absent = max(total - present, 0)
        rate = round((present / total) * 100, 1) if total else 0
    finally:
        conn.close()

    return jsonify({"total": total, "present": present, "absent": absent, "rate": rate})



# PROFILE PAGE
@app.route("/profile", methods=["GET", "POST"])
def profile_page():
    if "teacher_id" not in session:
        return redirect(url_for("auth_page"))

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM Teachers WHERE id=%s", (session["teacher_id"],))
        user = cursor.fetchone()

        if request.method == "POST":
            fullname = request.form.get("fullname", user['fullname'])
            cursor.execute("UPDATE Teachers SET fullname=%s WHERE id=%s", (fullname, session["teacher_id"]))
            conn.commit()
            flash("Profile updated successfully!")
            user['fullname'] = fullname
    finally:
        conn.close()

    return render_template("Profile.html", user=user)

# STUDENTS PAGE
@app.route("/students")
def student_info():
    if "teacher_id" not in session:
        return redirect(url_for("auth_page"))

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM Students WHERE teacher_id=%s ORDER BY name", (session["teacher_id"],))
        students = cursor.fetchall()
    finally:
        conn.close()

    return render_template("Student.html", students=students, last_scan=latest_scan)

# ADD / EDIT STUDENT
@app.route("/add_student", methods=["POST"])
def add_student():
    if "teacher_id" not in session:
        return redirect(url_for("auth_page"))

    student_id = request.form.get("edit_index")
    name = request.form.get("name")
    course = request.form.get("course")
    year = request.form.get("year")
    email = request.form.get("email")
    rfid_uid = request.form.get("rfid_uid", "").strip()
    status = "present"

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        if student_id:
            cursor.execute(
                """UPDATE Students SET name=%s, course=%s, year=%s, email=%s, rfid_uid=%s,
                   updated_at=CURRENT_TIMESTAMP WHERE id=%s AND teacher_id=%s""",
                (name, course, year, email, rfid_uid, student_id, session["teacher_id"])
            )
            flash("Student updated successfully!")
        else:
            cursor.execute(
                "INSERT INTO Students (teacher_id, name, course, year, email, status, rfid_uid) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (session["teacher_id"], name, course, year, email, status, rfid_uid)
            )
            flash("Student added successfully!")
        conn.commit()
    finally:
        conn.close()
    return redirect(url_for("student_info"))

# DELETE STUDENT
@app.route("/delete_student/<int:student_id>")
def delete_student(student_id):
    if "teacher_id" not in session:
        return redirect(url_for("auth_page"))

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM Students WHERE id=%s AND teacher_id=%s", (student_id, session["teacher_id"]))
        conn.commit()
    finally:
        conn.close()
    flash("Student deleted successfully!")
    return redirect(url_for("student_info"))

# -----------------------------
# RUN APP
# -----------------------------
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0")