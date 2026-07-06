from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
import smtplib
from email.mime.text import MIMEText
import random
import time
import sqlite3
import os

app = Flask(__name__)
CORS(app)  # allows requests from Live Server (a different port)

# ==========================================================
#  EMAIL CREDENTIALS
#  (the address the OTP will be sent FROM)
# ==========================================================
SENDER_EMAIL = os.getenv("SENDER_EMAIL", "ayushsethi1605@gmail.com")
SENDER_APP_PASSWORD = os.getenv("SENDER_APP_PASSWORD", "zgpoddzqkjugrtav")
# ==========================================================

# In-memory store: { email: {"otp": "123456", "expires": 1234567.0} }
# OTPs are short-lived on purpose, so keeping these in memory is fine —
# they don't need to survive a server restart.
otp_store = {}
OTP_EXPIRY_SECONDS = 300  # OTP valid for 5 minutes

# ----------------------------------------------------------------------
# User accounts are stored in a SQLite database file (users.db) so they
# persist across server restarts, until you delete them yourself.
# ----------------------------------------------------------------------
default_db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "users.db")
if os.getenv("DB_PATH"):
    DB_PATH = os.getenv("DB_PATH")
elif os.getenv("VERCEL"):
    DB_PATH = os.path.join("/tmp", "users.db")
else:
    DB_PATH = default_db_path


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            email TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            created_at REAL NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def get_user(email):
    conn = get_db()
    row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()
    return row


def create_user(email, name, password_hash):
    conn = get_db()
    conn.execute(
        "INSERT INTO users (email, name, password_hash, created_at) VALUES (?, ?, ?, ?)",
        (email, name, password_hash, time.time()),
    )
    conn.commit()
    conn.close()


init_db()


def send_otp_email(receiver_email, otp):
    subject = "Your OTP Verification Code"
    body = f"Your OTP code is: {otp}\nIt is valid for 5 minutes.\n\nIf you did not request this, ignore this email."

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = SENDER_EMAIL
    msg["To"] = receiver_email

    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_APP_PASSWORD)
        server.sendmail(SENDER_EMAIL, receiver_email, msg.as_string())


@app.route("/signup", methods=["POST"])
@app.route("/api/signup", methods=["POST"])
def signup():
    data = request.get_json(silent=True) or {}
    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "").strip()

    if not name or not email or not password:
        return jsonify({"success": False, "message": "Name, email and password are required"}), 400

    if len(password) < 6:
        return jsonify({"success": False, "message": "Password must be at least 6 characters"}), 400

    if get_user(email) is not None:
        return jsonify({"success": False, "message": "An account with this email already exists"}), 409

    create_user(email, name, generate_password_hash(password))

    return jsonify({"success": True, "message": "Account created. You can now log in."})


@app.route("/login", methods=["POST"])
@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = data.get("email", "").strip().lower()
    password = data.get("password", "").strip()

    if not email or not password:
        return jsonify({"success": False, "message": "Email and password are required"}), 400

    user = get_user(email)
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"success": False, "message": "Invalid email or password"}), 401

    otp = str(random.randint(100000, 999999))
    otp_store[email] = {"otp": otp, "expires": time.time() + OTP_EXPIRY_SECONDS}

    try:
        send_otp_email(email, otp)
    except Exception as e:
        return jsonify({"success": False, "message": f"Failed to send OTP: {str(e)}"}), 500

    return jsonify({"success": True, "message": "OTP sent to your email"})


@app.route("/verify-otp", methods=["POST"])
@app.route("/api/verify-otp", methods=["POST"])
def verify_otp():
    data = request.get_json(silent=True) or {}
    email = data.get("email", "").strip().lower()
    otp = data.get("otp", "").strip()

    record = otp_store.get(email)
    if not record:
        return jsonify({"success": False, "message": "No OTP found. Please login again."}), 400

    if time.time() > record["expires"]:
        del otp_store[email]
        return jsonify({"success": False, "message": "OTP expired. Please login again."}), 400

    if otp != record["otp"]:
        return jsonify({"success": False, "message": "Invalid OTP"}), 400

    del otp_store[email]
    user = get_user(email)
    return jsonify({"success": True, "message": "Login successful!", "name": user["name"] if user else ""})


@app.route("/resend-otp", methods=["POST"])
@app.route("/api/resend-otp", methods=["POST"])
def resend_otp():
    data = request.get_json(silent=True) or {}
    email = data.get("email", "").strip().lower()

    if not email:
        return jsonify({"success": False, "message": "Email is required"}), 400

    otp = str(random.randint(100000, 999999))
    otp_store[email] = {"otp": otp, "expires": time.time() + OTP_EXPIRY_SECONDS}

    try:
        send_otp_email(email, otp)
    except Exception as e:
        return jsonify({"success": False, "message": f"Failed to resend OTP: {str(e)}"}), 500

    return jsonify({"success": True, "message": "OTP resent"})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
