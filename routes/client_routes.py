from flask import Blueprint, render_template, request, redirect, url_for, session, current_app
from models import project_model
from models.project_model import Project
from models.user_model import User
from models.activity_log_model import ActivityLog
from models.proposal_model import Proposal
from utils.auth_guard import login_required
from services.skill_matcher import match_freelancers
from bson import ObjectId
from services.skill_matcher import is_eligible_for_project
from services.skill_matcher import calculate_match_score_ai

client_bp = Blueprint("client", __name__, url_prefix="/client")

@client_bp.route("/dashboard")
@login_required(role="client", require_profile=True)
def dashboard():

    project_model = Project(current_app.db)
    proposal_model = Proposal(current_app.db)
    user_model = User(current_app.db)

    client_id = ObjectId(session["user_id"])
    client = user_model.find_by_id(client_id)
    projects = list(project_model.get_projects_by_client(client_id))

    freelancers = list(
        user_model.collection.find({
            "role": "freelancer",
            "profile_completed": True,
            "status": {"$ne": "blocked"},
            "flagged": False
        })
    )

    project_data = []
    project_matches = []

    for project in projects:

        proposals = proposal_model.get_by_project(project["_id"])

        enriched = []
        for p in proposals:
            f = user_model.find_by_id(p["freelancer_id"])
            if f:
                enriched.append({
                    "proposal": p,
                    "freelancer": f
                })

        project_data.append({
            "project": project,
            "proposals": enriched
        })

        # ================= AI =================
        if project.get("status") == "open":

            matches = match_freelancers(project, freelancers)

            project_matches.append({
                "project": project,
                "matches": matches
            })

    stats = {
        "posted": project_model.count_by_client(client["_id"]),
        "completed": project_model.count_completed_by_client(client["_id"]),
        "working": project_model.count_working_by_client(client["_id"]),
        "open": project_model.count_open_by_client(client["_id"])
    }

    return render_template(
        "client/dashboard.html",
        client=client,
        project_data=project_data,
        project_matches=project_matches,
        stats=stats,
        profile_incomplete=session.get("profile_incomplete", False),
        profile_missing=session.get("profile_missing", []),
        trust_status = client.get("trust_status", "normal"),
        verified = client.get("verified", False),
        under_review = client.get("under_review", False)


    )

@client_bp.route("/profile")
@login_required(role="client")
def profile():
    user_model = User(current_app.db)
    project_model = Project(current_app.db)

    client = user_model.find_by_id(session["user_id"])

    stats = {
        "posted": project_model.count_by_client(client["_id"]),
        "hired": project_model.count_hired_by_client(client["_id"]),
        "completed": project_model.count_completed_by_client(client["_id"]),
        "open": project_model.count_open_by_client(client["_id"])

    
    }

    return render_template(
        "client/profile.html",
        client=client,
        stats=stats
    )


@client_bp.route("/post-project", methods=["GET", "POST"])
@login_required(role="client")
def post_project():
    project_model = Project(current_app.db)

    if request.method == "POST":
        raw_skills = request.form.get("skills", "")
        skills = [s.strip().lower() for s in raw_skills.split(",") if s.strip()]

        project_model.create_project(
            title=request.form["title"],
            description=request.form["description"],
            skills=skills,
            budget=request.form["budget"],
            client_id=session["user_id"]
        )

        return redirect(url_for("client.dashboard"))

    return render_template("client/post_project.html")


@client_bp.route("/accept-proposal/<proposal_id>", methods=["POST"])
@login_required(role="client")
def accept_proposal(proposal_id):
    proposal_model = Proposal(current_app.db)
    project_model = Project(current_app.db)

    proposal = proposal_model.find_by_id(proposal_id)
    if not proposal:
        return "Proposal not found", 404

    proposal_model.accept_proposal(proposal_id)

    proposal_model.reject_other_proposals(
        proposal["project_id"],
        proposal_id
    )
    project_model.mark_as_hired(
        proposal["project_id"],
        proposal["freelancer_id"]
    )

    return redirect(url_for("client.dashboard"))


@client_bp.route("/edit-project/<project_id>", methods=["GET", "POST"])
@login_required(role="client")
def edit_project(project_id):
    project_model = Project(current_app.db)
    project = project_model.find_by_id(project_id)

    if not project or project["client_id"] != ObjectId(session["user_id"]):
        return "Unauthorized", 403

    if project["status"] != "open":
        return "Project already assigned", 403

    if request.method == "POST":
        project_model.update_project(
            project_id,
            {
                "title": request.form["title"],
                "description": request.form["description"],
                "skills": request.form.getlist("skills"),
                "budget": int(request.form["budget"])
            }
        )
        return redirect(url_for("client.dashboard"))

    return render_template("client/edit_project.html", project=project)



@client_bp.route("/delete-project/<project_id>")
@login_required(role="client" )
def delete_project(project_id):
    project_model = Project(current_app.db)
    project = project_model.find_by_id(project_id)

    if not project or project["client_id"] != ObjectId(session["user_id"]):
        return "Unauthorized", 403

    if project["status"] != "open":
        return "Cannot delete assigned project", 403

    project_model.delete_project(project_id)
    return redirect(url_for("client.dashboard"))
@client_bp.route("/reject-proposal/<proposal_id>", methods=["POST"])
@login_required(role="client")
def reject_proposal(proposal_id):
    proposal_model = Proposal(current_app.db)

    proposal = proposal_model.find_by_id(proposal_id)
    if not proposal:
        return "Proposal not found", 404

    proposal_model.reject_proposal(proposal_id)

    return redirect(url_for("client.dashboard"))


@client_bp.route("/complete-project/<project_id>", methods=["POST"])
@login_required(role="client")
def complete_project(project_id):
    project_model = Project(current_app.db)

    project_model.mark_completed(project_id)

    return redirect(url_for("client.dashboard"))

@client_bp.route("/approve-project/<project_id>", methods=["POST"])
@login_required(role="client")
def approve_project(project_id):
    project_model = Project(current_app.db)
    project_model.mark_completed(project_id)
    return redirect(url_for("client.dashboard"))


@client_bp.route("/reject-project/<project_id>", methods=["POST"])
@login_required(role="client")
def reject_project(project_id):
    note = request.form.get("revision_note", "")
    project_model = Project(current_app.db)
    project_model.mark_revision_requested(project_id, note)
    return redirect(url_for("client.dashboard"))

@client_bp.route("/rate-project/<project_id>", methods=["POST"])
@login_required(role="client")
def rate_project(project_id):
    rating = int(request.form["rating"])
    feedback = request.form.get("feedback", "")

    project_model = Project(current_app.db)
    user_model = User(current_app.db)

    project = project_model.find_by_id(project_id)
    freelancer_id = project.get("assigned_freelancer")

    # Save feedback on project
    project_model.add_feedback(project_id, rating, feedback)

    # Update freelancer rating
    user_model.update_rating(freelancer_id, rating)

    return redirect(url_for("client.dashboard"))

@client_bp.route("/edit-profile", methods=["GET", "POST"])
@login_required(role="client")
def edit_profile():
    user_model = User(current_app.db)
    user = user_model.find_by_id(session["user_id"])

    if request.method == "POST":
        update_data = {
            "bio": request.form.get("bio", "")
        }

        user_model.update_user(session["user_id"], update_data)

        # ✅ REFRESH SESSION FLAGS
        session["profile_incomplete"] = False
        session["profile_missing"] = []

        return redirect(url_for("client.dashboard"))

    return render_template(
        "profile/edit_profile.html",
        user=user
    )

