from flask import Flask, render_template, request, redirect, url_for, flash, session
import sqlite3
import os
import uuid

app = Flask(__name__)
app.secret_key = "smartcity_secret_2024"

UPLOAD_FOLDER = "static/uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ---------- DATABASE ----------
def init_db():
    conn = sqlite3.connect("complaints.db")
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(
        userid TEXT PRIMARY KEY,
        password TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS complaints(
        id TEXT,
        userid TEXT,
        complaint TEXT,
        location TEXT,
        department TEXT,
        priority TEXT,
        image TEXT,
        status TEXT
    )
    """)

    conn.commit()
    conn.close()


init_db()


# ---------- PRIORITY ----------
def get_priority(text):
    text = text.lower()
    if any(word in text for word in [
        "fire", "gas", "leak", "burst", "danger", "live wire", "short circuit",
        "accident", "flood", "collapse", "emergency", "urgent"
    ]):
        return "High"
    elif any(word in text for word in [
        "pothole", "damage", "overflow", "blocked", "not working",
        "broken", "crack", "dirty", "smell"
    ]):
        return "Medium"
    else:
        return "Low"


# ---------- DEPARTMENT ----------
def get_department(text):
    text = text.lower()
    if "water" in text or "pipe" in text or "drain" in text:
        return "Water Department"
    elif "light" in text or "electric" in text or "power" in text or "wire" in text:
        return "Electrical Department"
    elif "garbage" in text or "waste" in text or "trash" in text or "smell" in text:
        return "Sanitation Department"
    elif "fire" in text:
        return "Fire Department"
    elif "road" in text or "pothole" in text or "pavement" in text:
        return "Roads Department"
    elif "tree" in text or "park" in text or "garden" in text:
        return "Horticulture Department"
    else:
        return "Public Works Department"


# ---------- HOME ----------
@app.route("/")
def home():
    return render_template("index.html")


# ---------- REGISTER ----------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        userid = request.form["userid"].strip()
        password = request.form["password"].strip()

        conn = sqlite3.connect("complaints.db")
        cur = conn.cursor()

        cur.execute("SELECT * FROM users WHERE userid=?", (userid,))
        existing = cur.fetchone()

        if existing:
            conn.close()
            flash("⚠️ User ID already registered. Please login.", "error")
            return render_template("register.html")

        cur.execute("INSERT INTO users VALUES (?,?)", (userid, password))
        conn.commit()
        conn.close()

        flash("✅ Registration successful! Please login to continue.", "success")
        return redirect("/")

    return render_template("register.html")


# ---------- LOGIN ----------
@app.route("/login", methods=["POST"])
def login():
    userid = request.form["userid"].strip()
    password = request.form["password"].strip()

    conn = sqlite3.connect("complaints.db")
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE userid=? AND password=?", (userid, password))
    user = cur.fetchone()
    conn.close()

    if user:
        session["userid"] = userid
        flash("✅ Login successful! Welcome back.", "success")
        return redirect("/complaint")
    else:
        flash("❌ Invalid User ID or Password.", "error")
        return redirect("/")


# ---------- LOGOUT ----------
@app.route("/logout")
def logout():
    session.pop("userid", None)
    flash("👋 You have been logged out.", "info")
    return redirect("/")


# ---------- COMPLAINT PAGE ----------
@app.route("/complaint")
def complaint_page():
    if "userid" not in session:
        flash("🔒 Please login first to file a complaint.", "error")
        return redirect("/")
    return render_template("complaint.html", userid=session["userid"])


# ---------- SUBMIT COMPLAINT ----------
@app.route("/submit", methods=["POST"])
def submit():
    if "userid" not in session:
        flash("🔒 Please login first.", "error")
        return redirect("/")

    userid = session["userid"]
    complaint = request.form["complaint"].strip()
    location = request.form["location"].strip()

    image = request.files.get("image")
    filename = ""
    if image and image.filename:
        filename = f"{uuid.uuid4().hex}_{image.filename}"
        image.save(os.path.join(UPLOAD_FOLDER, filename))

    complaint_id = str(uuid.uuid4())[:8].upper()
    department = get_department(complaint)
    priority = get_priority(complaint)

    conn = sqlite3.connect("complaints.db")
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO complaints VALUES (?,?,?,?,?,?,?,?)",
        (complaint_id, userid, complaint, location, department, priority, filename, "Pending")
    )
    conn.commit()
    conn.close()

    flash(f"✅ Complaint submitted! Your Complaint ID is: <strong>{complaint_id}</strong>. Save it for tracking.", "success")
    return redirect("/my-complaints")


# ---------- TRACK / MY COMPLAINTS ----------
@app.route("/my-complaints")
def my_complaints():
    if "userid" not in session:
        flash("🔒 Please login to view your complaints.", "error")
        return redirect("/")

    userid = session["userid"]
    conn = sqlite3.connect("complaints.db")
    cur = conn.cursor()
    cur.execute("SELECT * FROM complaints WHERE userid=? ORDER BY CASE WHEN priority='High' THEN 1 WHEN priority='Medium' THEN 2 ELSE 3 END", (userid,))
    complaints = cur.fetchall()
    conn.close()

    return render_template("my_complaints.html", complaints=complaints, userid=userid)


# ---------- EDIT COMPLAINT ----------
@app.route("/edit/<complaint_id>", methods=["GET", "POST"])
def edit_complaint(complaint_id):
    if "userid" not in session:
        flash("🔒 Please login first.", "error")
        return redirect("/")

    conn = sqlite3.connect("complaints.db")
    cur = conn.cursor()

    if request.method == "POST":
        new_complaint = request.form["complaint"].strip()
        new_location = request.form["location"].strip()

        # Recalculate priority and department
        new_priority = get_priority(new_complaint)
        new_department = get_department(new_complaint)

        # Handle image update
        image = request.files.get("image")
        cur.execute("SELECT image FROM complaints WHERE id=? AND userid=?", (complaint_id, session["userid"]))
        row = cur.fetchone()
        filename = row[0] if row else ""

        if image and image.filename:
            filename = f"{uuid.uuid4().hex}_{image.filename}"
            image.save(os.path.join(UPLOAD_FOLDER, filename))

        cur.execute("""
            UPDATE complaints SET complaint=?, location=?, department=?, priority=?, image=?
            WHERE id=? AND userid=?
        """, (new_complaint, new_location, new_department, new_priority, filename, complaint_id, session["userid"]))
        conn.commit()
        conn.close()

        flash("✅ Complaint updated successfully! Priority has been recalculated.", "success")
        return redirect("/my-complaints")

    # GET - fetch existing data
    cur.execute("SELECT * FROM complaints WHERE id=? AND userid=?", (complaint_id, session["userid"]))
    c = cur.fetchone()
    conn.close()

    if not c:
        flash("❌ Complaint not found or you don't have permission.", "error")
        return redirect("/my-complaints")

    return render_template("edit_complaint.html", complaint=c)


# ---------- ADMIN LOGIN PAGE ----------
@app.route("/admin")
def admin_login():
    return render_template("admin_login.html")


# ---------- ADMIN DASHBOARD ----------
@app.route("/dashboard", methods=["POST"])
def dashboard():
    username = request.form["username"]
    password = request.form["password"]

    if username == "admin" and password == "1234":
        session["admin"] = True
        return redirect("/admin-dashboard")

    flash("❌ Invalid admin credentials.", "error")
    return render_template("admin_login.html")


@app.route("/admin-dashboard")
def admin_dashboard():
    if not session.get("admin"):
        flash("🔒 Admin access required.", "error")
        return redirect("/admin")

    conn = sqlite3.connect("complaints.db")
    cur = conn.cursor()
    cur.execute("""
        SELECT * FROM complaints
        ORDER BY
        CASE
        WHEN priority='High' THEN 1
        WHEN priority='Medium' THEN 2
        ELSE 3
        END, status ASC
    """)
    complaints = cur.fetchall()
    conn.close()

    total = len(complaints)
    pending = sum(1 for c in complaints if c[7] == "Pending")
    solved = sum(1 for c in complaints if c[7] == "Solved")
    high = sum(1 for c in complaints if c[5] == "High")

    return render_template("admin_dashboard.html",
                           complaints=complaints,
                           total=total, pending=pending,
                           solved=solved, high=high)


# ---------- SOLVE COMPLAINT ----------
@app.route("/solve", methods=["POST"])
def solve():
    if not session.get("admin"):
        return redirect("/admin")

    complaint_id = request.form["id"]
    conn = sqlite3.connect("complaints.db")
    cur = conn.cursor()
    cur.execute("UPDATE complaints SET status='Solved' WHERE id=?", (complaint_id,))
    conn.commit()
    conn.close()

    flash("✅ Complaint marked as Solved.", "success")
    return redirect("/admin-dashboard")


# ---------- ADMIN LOGOUT ----------
@app.route("/admin-logout")
def admin_logout():
    session.pop("admin", None)
    return redirect("/admin")


if __name__ == "__main__":
    app.run(debug=True)
