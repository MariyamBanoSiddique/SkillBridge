from flask import Blueprint, render_template, redirect, url_for, session, current_app, request
from bson import ObjectId
from datetime import datetime
from models.dispute_model import Dispute
from utils.auth_guard import login_required
from services.risk_engine import calculate_risk, trust_from_risk
from services.admin_engine import evaluate_user

from models.user_model import User
from models.project_model import Project
from models.proposal_model import Proposal
from models.activity_log_model import ActivityLog

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


# ================= DASHBOARD =================
@admin_bp.route("/dashboard")
@login_required(role="admin")
def dashboard():
    user_model = User(current_app.db)
    project_model = Project(current_app.db)
    

    stats = {
        "total_users": user_model.count_all(),
        "freelancers": user_model.count_by_role("freelancer"),
        "clients": user_model.count_by_role("client"),
        "projects": project_model.count_all(),
        "completed_projects": project_model.count_completed(),

    }
    users = user_model.get_all()

    # Run AI on all users
    for u in users:
        evaluate_user(current_app.db, u["_id"])

    # Reload after AI update
    users = user_model.get_all()

    risky_users = [
        u for u in users
        if u.get("trust_status") in ["low", "review"]
        or u.get("under_review") == True
    ]

    return render_template(
        "admin/dashboard.html",
        stats=stats,
        risky_users=risky_users
    )

# ================= USERS =================
@admin_bp.route("/users")
@login_required(role="admin")
def users():

    user_model = User(current_app.db)

    users = user_model.get_all()

    # 🔥 AUTO AI CHECK
    for u in users:
        evaluate_user(current_app.db, u["_id"])

    # Reload updated users
    users = user_model.get_all()

    return render_template("admin/users.html", users=users)


@admin_bp.route("/block-user/<user_id>")
@login_required(role="admin")
def block_user(user_id):
    user_model = User(current_app.db)
    log_model = ActivityLog(current_app.db)

    user_model.update(user_id, {"status": "blocked"})

    log_model.create({
        "admin_id": ObjectId(session["user_id"]),
        "action": "Blocked User",
        "target_id": ObjectId(user_id),
        "created_at": datetime.utcnow()
    })

    return redirect(url_for("admin.users"))


@admin_bp.route("/verify-user/<user_id>")
@login_required(role="admin")
def verify_user(user_id):
    user_model = User(current_app.db)
    user_model.update(user_id, {"verified": True})
    return redirect(url_for("admin.users"))


# ================= PROJECTS =================
@admin_bp.route("/projects")
@login_required(role="admin")
def projects():
    project_model = Project(current_app.db)
    user_model = User(current_app.db)

    raw_projects = project_model.get_all()
    enriched_projects = []

    for project in raw_projects:
        client = user_model.find_by_id(project.get("client_id"))
        freelancer = None

        if project.get("assigned_freelancer"):
            freelancer = user_model.find_by_id(project.get("assigned_freelancer"))

        enriched_projects.append({
            "project": project,
            "client": client,
            "freelancer": freelancer
        })

    return render_template(
        "admin/projects.html",
        projects=enriched_projects
    )

# ================= DISPUTES =================
@admin_bp.route("/disputes")
@login_required(role="admin")
def disputes():

    dispute_model = Dispute(current_app.db)
    project_model = Project(current_app.db)
    user_model = User(current_app.db)

    disputes = dispute_model.get_all()

    enriched = []

    for d in disputes:

        project = project_model.find_by_id(d["project_id"])
        user = user_model.find_by_id(d["raised_by"])

        enriched.append({
            "dispute": d,
            "project": project,
            "user": user
        })

    return render_template("admin/disputes.html", disputes=enriched)



@admin_bp.route("/flag-user/<user_id>")
@login_required(role="admin")
def flag_user(user_id):

    user_model = User(current_app.db)

    user_model.flag_user(user_id)

    return redirect(url_for("admin.users"))

@admin_bp.route("/resolve-dispute/<dispute_id>", methods=["POST"])
@login_required(role="admin")
def resolve_dispute(dispute_id):

    response = request.form.get("response")

    dispute_model = Dispute(current_app.db)

    dispute_model.resolve(
        dispute_id,
        session["user_id"],
        response
    )

    return redirect(url_for("admin.disputes"))

@admin_bp.route("/user/<user_id>")
@login_required(role="admin")
def view_user(user_id):

    user_model = User(current_app.db)
    project_model = Project(current_app.db)

    uid = ObjectId(user_id)   # ✅ FIX

    user = user_model.find_by_id(uid)

    projects = list(project_model.collection.find({
        "$or": [
            {"client_id": uid},
            {"assigned_freelancer": uid}
        ]
    }))

    return render_template(
        "admin/view_user.html",
        user=user,
        projects=projects
    )
# ================= AI REVIEW =================
@admin_bp.route("/ai-review")
@login_required(role="admin")
def ai_review():

    user_model = User(current_app.db)

    users = user_model.get_all()

    reviewed = []

    for u in users:

        # Run AI evaluation
        evaluate_user(current_app.db, u["_id"])

        # Reload updated user
        updated = user_model.find_by_id(u["_id"])

        reviewed.append({
            "user": updated,
            "risk": updated.get("risk_score", 0),
            "trust": updated.get("trust_status", "normal")
        })
    

    return render_template(
        "admin/ai_review.html",
        reviewed=reviewed
    )
@admin_bp.route("/review-user/<user_id>")
@login_required(role="admin")
def review_user(user_id):

    user_model = User(current_app.db)
    project_model = Project(current_app.db)
    proposal_model = Proposal(current_app.db)
    dispute_model = Dispute(current_app.db)

    uid = ObjectId(user_id)

    user = user_model.find_by_id(uid)

    projects = project_model.by_user(uid)
    proposals = proposal_model.get_by_user(uid)
    disputes = dispute_model.get_by_user(uid)

    return render_template(
        "admin/review_user.html",
        user=user,
        projects=projects,
        proposals=proposals,
        disputes=disputes
    )
