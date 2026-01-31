from flask import Blueprint, request, redirect, url_for, session, render_template, current_app
from models.user_model import User
from models.activity_log_model import ActivityLog
from models.project_model import Project
from models.proposal_model import Proposal

from datetime import datetime

from services.risk_engine import calculate_risk, trust_from_risk

auth_bp = Blueprint("auth", __name__)


# =================================================
# REGISTER
# =================================================
@auth_bp.route("/register", methods=["GET", "POST"])
def register():

    session.clear()

    user_model = User(current_app.db)

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        role = request.form["role"]

        raw_skills = request.form.get("skills", "")

        skills_list = [
            s.strip().lower()
            for s in raw_skills.split(",")
            if s.strip()
        ]

        # Check existing
        if user_model.find_by_email(email):
            return "User already exists", 400

        user_model.create_user(
            name=name,
            email=email,
            password=password,
            role=role,
            skills=skills_list
        )

        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")


# =================================================
# LOGIN
# =================================================
@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    if session.get("user_id") and session.get("role"):
        try:
            return redirect(url_for(f"{session['role']}.dashboard"))
        except:
            session.clear()

    user_model = User(current_app.db)
    log_model = ActivityLog(current_app.db)

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        user = user_model.find_by_email(email)

        # VALID LOGIN
        if user and user_model.verify_password(user["password"], password):

            # Blocked user cannot login (except admin)
            if user.get("status") == "blocked" and user.get("role") != "admin":
                return "Account blocked", 403

            # AI blocked user
            if user.get("trust_status") == "low" and user.get("role") != "admin":
                return "Account under review", 403

            session.clear()
            session["user_id"] = str(user["_id"])
            session["role"] = user["role"]

            # Save last login
            user_model.update(user["_id"], {
                "last_login": datetime.utcnow()
            })

            log_model.log(
                user_id=str(user["_id"]),
                action="LOGIN_SUCCESS"
            )

            return redirect(url_for(f"{user['role']}.dashboard"))

        # FAILED LOGIN
        log_model.log(
            user_id=None,
            action="LOGIN_FAILED",
            metadata={"email": email}
        )

        return "Invalid credentials", 401

    return render_template("auth/login.html")



# =================================================
# FORGOT PASSWORD
# =================================================
@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():

    user_model = User(current_app.db)

    if request.method == "POST":

        email = request.form["email"]
        new_password = request.form["password"]

        user = user_model.find_by_email(email)

        if not user:
            return "Email not found", 404

        user_model.update_password(user["_id"], new_password)

        return redirect(url_for("auth.login"))

    return render_template("auth/forgot_password.html")


# =================================================
# RESET PASSWORD
# =================================================
@auth_bp.route("/reset-password/<email>", methods=["GET", "POST"])
def reset_password(email):

    user_model = User(current_app.db)

    if request.method == "POST":

        new_password = request.form["password"]

        if len(new_password) < 6:
            return "Password must be at least 6 characters", 400

        user = user_model.find_by_email(email)

        if not user:
            return "Invalid user", 404

        user_model.update_password(user["_id"], new_password)

        return redirect(url_for("auth.login"))

    return render_template("auth/reset_password.html", email=email)


# =================================================
# LOGOUT
# =================================================
@auth_bp.route("/logout")
def logout():

    log_model = ActivityLog(current_app.db)

    if session.get("user_id"):

        log_model.log(
            user_id=session.get("user_id"),
            action="LOGOUT"
        )

    session.clear()

    return redirect(url_for("auth.login"))
