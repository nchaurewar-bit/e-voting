
from flask import Flask, request, redirect, url_for, session, flash, render_template_string
import sqlite3
import hashlib
import os
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "demo-secret-key-change-this")

DB = "voting.db"


# ---------------- DATABASE ----------------

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            has_voted INTEGER DEFAULT 0
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            party TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL,
            candidate_id INTEGER NOT NULL
        )
    """)

    count = conn.execute(
        "SELECT COUNT(*) FROM candidates"
    ).fetchone()[0]

    if count == 0:
        conn.executemany(
            "INSERT INTO candidates (name, party) VALUES (?, ?)",
            [
                ("Rahul Sharma", "Development Party"),
                ("Priya Verma", "People's Party"),
                ("Aman Singh", "National Party")
            ]
        )

    conn.commit()
    conn.close()


# ---------------- HTML DESIGN ----------------

STYLE = """
<style>
* { box-sizing: border-box; }
body {
    margin: 0;
    font-family: Arial, sans-serif;
    background: #f1f5f9;
    color: #1e293b;
}
nav {
    background: #142c52;
    color: white;
    padding: 18px 7%;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
}
nav a {
    color: white;
    text-decoration: none;
    margin-left: 15px;
}
.container {
    max-width: 850px;
    margin: 40px auto;
    padding: 25px;
}
.hero {
    background: linear-gradient(135deg,#142c52,#2563eb);
    color: white;
    padding: 35px;
    border-radius: 15px;
    text-align: center;
}
.card {
    background: white;
    padding: 25px;
    margin: 18px 0;
    border-radius: 12px;
    box-shadow: 0 3px 12px #00000012;
}
input {
    width: 100%;
    padding: 13px;
    margin: 10px 0;
    border: 1px solid #cbd5e1;
    border-radius: 7px;
}
button, .btn {
    display: inline-block;
    background: #2563eb;
    color: white;
    padding: 12px 20px;
    border: none;
    border-radius: 7px;
    cursor: pointer;
    text-decoration: none;
    margin-top: 10px;
}
button:hover, .btn:hover { background: #1d4ed8; }
.message {
    background: #dbeafe;
    padding: 12px;
    border-radius: 7px;
    margin: 10px 0;
}
.muted { color: #64748b; }
.result {
    background: #e2e8f0;
    border-radius: 7px;
    margin: 12px 0;
    overflow: hidden;
}
.bar {
    background: #2563eb;
    color: white;
    padding: 9px;
    min-width: 55px;
}
footer {
    text-align: center;
    padding: 25px;
    color: #64748b;
}
</style>
"""

BASE = """
<!DOCTYPE html>
<html>
<head>
    <title>E-Voting System</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    {{ style|safe }}
</head>
<body>
<nav>
    <b>🗳️ E-Voting System</b>
    <div>
        <a href="/">Home</a>
        <a href="/results">Results</a>
        {% if session.get('user_id') %}
            <a href="/dashboard">Dashboard</a>
            <a href="/logout">Logout</a>
        {% else %}
            <a href="/login">Login</a>
            <a href="/register">Register</a>
        {% endif %}
    </div>
</nav>
<div class="container">
    {% for msg in get_flashed_messages() %}
        <div class="message">{{ msg }}</div>
    {% endfor %}
    {{ content|safe }}
</div>
<footer>E-Voting System | College Project Demo</footer>
</body>
</html>
"""


def page(content, **kwargs):
    return render_template_string(
        BASE,
        content=render_template_string(content, **kwargs),
        style=STYLE
    )


def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login first.")
            return redirect(url_for("login"))
        return func(*args, **kwargs)
    return wrapper


# ---------------- HOME ----------------

@app.route("/")
def home():
    return page("""
    <div class="hero">
        <h1>Online Voting System</h1>
        <h3>Vote Securely, Vote Easily!</h3>
        <p>A simple digital voting platform with voter authentication.</p>
        <a class="btn" href="/register">Get Started</a>
        <a class="btn" href="/results">View Results</a>
    </div>
    <div class="card">
        <h2>Our Features</h2>
        <p>✔ Voter Registration</p>
        <p>✔ Secure Login</p>
        <p>✔ One Person One Vote</p>
        <p>✔ Candidate Selection</p>
        <p>✔ Election Results</p>
    </div>
    """)


# ---------------- REGISTER ----------------

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not name or not username or len(password) < 8:
            flash("Enter all details. Password must be at least 8 characters.")
            return redirect(url_for("register"))

        hashed = hashlib.sha256(password.encode()).hexdigest()

        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO users (name, username, password) VALUES (?, ?, ?)",
                (name, username, hashed)
            )
            conn.commit()
            flash("Registration successful! Please login.")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Username already exists.")
        finally:
            conn.close()

    return page("""
    <div class="card">
        <h2>Voter Registration</h2>
        <form method="POST">
            <input name="name" placeholder="Full Name" required>
            <input name="username" placeholder="Create Username" required>
            <input type="password" name="password"
                   placeholder="Create Password (minimum 8 characters)"
                   minlength="8" required>
            <button type="submit">Register</button>
        </form>
        <p>Already registered? <a href="/login">Login here</a></p>
    </div>
    """)


# ---------------- LOGIN ----------------

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        hashed = hashlib.sha256(password.encode()).hexdigest()

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, hashed)
        ).fetchone()
        conn.close()

        if user:
            session.clear()
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            flash("Login successful!")
            return redirect(url_for("dashboard"))

        flash("Invalid username or password.")

    return page("""
    <div class="card">
        <h2>Voter Login</h2>
        <form method="POST">
            <input name="username" placeholder="Username" required>
            <input type="password" name="password"
                   placeholder="Password" required>
            <button type="submit">Login</button>
        </form>
        <p>New voter? <a href="/register">Register here</a></p>
    </div>
    """)


# ---------------- DASHBOARD ----------------

@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db()
    user = conn.execute(
        "SELECT * FROM users WHERE id=?",
        (session["user_id"],)
    ).fetchone()
    conn.close()

    return page("""
    <div class="card">
        <h2>Welcome, {{ user['name'] }}!</h2>
        {% if user['has_voted'] %}
            <h3 style="color:green">✔ Your vote has been recorded.</h3>
            <p>You cannot vote again.</p>
        {% else %}
            <h3>You are eligible to vote.</h3>
            <a class="btn" href="/vote">Cast Your Vote</a>
        {% endif %}
    </div>
    """, user=user)


# ---------------- VOTE ----------------

@app.route("/vote", methods=["GET", "POST"])
@login_required
def vote():
    conn = get_db()

    user = conn.execute(
        "SELECT * FROM users WHERE id=?",
        (session["user_id"],)
    ).fetchone()

    if user["has_voted"]:
        conn.close()
        flash("You have already voted!")
        return redirect(url_for("dashboard"))

    candidates = conn.execute(
        "SELECT * FROM candidates"
    ).fetchall()

    if request.method == "POST":
        candidate_id = request.form.get("candidate_id", type=int)

        try:
            conn.execute("BEGIN IMMEDIATE")

            current_user = conn.execute(
                "SELECT has_voted FROM users WHERE id=?",
                (session["user_id"],)
            ).fetchone()

            valid_candidate = conn.execute(
                "SELECT id FROM candidates WHERE id=?",
                (candidate_id,)
            ).fetchone()

            if current_user["has_voted"] or not valid_candidate:
                conn.rollback()
                flash("Invalid vote or you have already voted.")
            else:
                conn.execute(
                    "INSERT INTO votes (user_id, candidate_id) VALUES (?, ?)",
                    (session["user_id"], candidate_id)
                )
                conn.execute(
                    "UPDATE users SET has_voted=1 WHERE id=?",
                    (session["user_id"],)
                )
                conn.commit()
                flash("Your vote has been submitted successfully!")
                conn.close()
                return redirect(url_for("dashboard"))

        except sqlite3.IntegrityError:
            conn.rollback()
            flash("You have already voted.")
        except Exception:
            conn.rollback()
            flash("Unable to submit vote.")
        finally:
            conn.close()

        return redirect(url_for("dashboard"))

    conn.close()

    return page("""
    <div class="card">
        <h2>Select Your Candidate</h2>
        <form method="POST">
        {% for c in candidates %}
            <div class="card">
                <label>
                    <input type="radio" name="candidate_id"
                           value="{{ c['id'] }}" required
                           style="width:auto">
                    <b>{{ c['name'] }}</b>
                    <p class="muted">{{ c['party'] }}</p>
                </label>
            </div>
        {% endfor %}
            <button type="submit">Submit Vote</button>
        </form>
    </div>
    """, candidates=candidates)


# ---------------- RESULTS ----------------

@app.route("/results")
def results():
    conn = get_db()

    data = conn.execute("""
        SELECT c.id, c.name, c.party, COUNT(v.id) AS total
        FROM candidates c
        LEFT JOIN votes v ON c.id = v.candidate_id
        GROUP BY c.id
        ORDER BY total DESC
    """).fetchall()

    total_votes = conn.execute(
        "SELECT COUNT(*) FROM votes"
    ).fetchone()[0]

    conn.close()

    return page("""
    <div class="card">
        <h2>Election Results</h2>
        <h3>Total Votes: {{ total_votes }}</h3>
        {% for c in data %}
            <div class="result">
                <div class="bar" style="width:{{ (c['total'] / total_votes * 100) if total_votes else 0 }}%">
                    {{ c['total'] }} Votes
                </div>
            </div>
            <h3>{{ c['name'] }}</h3>
            <p class="muted">{{ c['party'] }}</p>
        {% endfor %}
    </div>
    """, data=data, total_votes=total_votes)


# ---------------- ADMIN ----------------

@app.route("/admin", methods=["GET", "POST"])
def admin():
    if not session.get("is_admin"):
        if request.method == "POST":
            username = request.form.get("username")
            password = request.form.get("password")

            if (username == os.environ.get("ADMIN_USER", "admin")
                and password == os.environ.get("ADMIN_PASSWORD", "admin123")):
                session.clear()
                session["is_admin"] = True
                return redirect(url_for("admin"))
            flash("Invalid admin credentials.")

        return page("""
        <div class="card">
            <h2>Admin Login</h2>
            <form method="POST">
                <input name="username" placeholder="Admin Username" required>
                <input type="password" name="password"
                       placeholder="Admin Password" required>
                <button type="submit">Admin Login</button>
            </form>
            <p class="muted">Demo username: admin | Password: admin123</p>
        </div>
        """)

    conn = get_db()
    voters = conn.execute(
        "SELECT COUNT(*) FROM users"
    ).fetchone()[0]
    votes = conn.execute(
        "SELECT COUNT(*) FROM votes"
    ).fetchone()[0]
    conn.close()

    return page("""
    <div class="card">
        <h2>Admin Dashboard</h2>
        <h3>Total Registered Voters: {{ voters }}</h3>
        <h3>Total Votes Cast: {{ votes }}</h3>
        <a class="btn" href="/results">View Results</a>
        <a class="btn" href="/admin/logout">Admin Logout</a>
    </div>
    """, voters=voters, votes=votes)


@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("home"))


# ---------------- LOGOUT ----------------

@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out.")
    return redirect(url_for("home"))


# ---------------- RUN APP ----------------

if __name__ == "__main__":
    init_db()
    print("E-Voting System Started!")
    app.run(debug=True)