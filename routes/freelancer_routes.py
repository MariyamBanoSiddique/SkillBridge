from flask import Blueprint, render_template, request, session, redirect, url_for, current_app
from models import user_model
from models.user_model import User
from models.project_model import Project
from models.proposal_model import Proposal
from services.skill_matcher import calculate_match_score_ai
from utils.auth_guard import login_required
from bson import ObjectId
from werkzeug.utils import secure_filename
import os
from models.work_sample_model import WorkSample
from datetime import datetime
from services.skill_matcher import is_eligible_for_project

freelancer_bp = Blueprint(
    "freelancer",
    __name__,
    url_prefix="/freelancer"
)


@freelancer_bp.route("/dashboard")
@login_required(role="freelancer",require_profile=True)
def dashboard():

    # ================= MODELS =================
    user_model = User(current_app.db)
    project_model = Project(current_app.db)
    proposal_model = Proposal(current_app.db)
    sample_model = WorkSample(current_app.db)

    # ================= FREELANCER =================
    freelancer = user_model.find_by_id(ObjectId(session["user_id"]))

    freelancer_id = freelancer["_id"]

    # ================= WORK SAMPLES =================
    samples = sample_model.get_by_freelancer(freelancer_id)

    # ================= PROPOSALS =================
    my_proposals = proposal_model.get_by_freelancer(freelancer_id)

    proposal_map = {
        str(p["project_id"]): p
        for p in my_proposals
    }

    # ================= ACTIVE PROJECTS =================
    active_projects = list(
        project_model.collection.find({
            "assigned_freelancer": {"$in": [freelancer_id, str(freelancer_id)]},
            "status": {"$in": [
                "hired",
                "in_progress",
                "submitted",
                "revision_requested"
                ]}

        })
    )

    completed_projects = list(
        project_model.collection.find({
            "assigned_freelancer": {"$in": [freelancer_id, str(freelancer_id)]},
            "status": "completed"
        })
    )

    # ================= RATING =================
    rating_count = freelancer.get("rating_count", 0)
    rating_sum = freelancer.get("rating_sum", 0)
    freelancer["avg_rating"] = round(rating_sum / rating_count, 1) if rating_count else None

# ================= RECOMMENDED PROJECTS =================

    recommended_projects = []

    open_projects = list(project_model.collection.find({"status": "open"}))

    for project in open_projects:

        if project["_id"] in proposal_map:
            continue

        eligible = is_eligible_for_project(freelancer, project)

        match_score = calculate_match_score_ai(freelancer, project)

        if match_score < 1:
            continue

        recommended_projects.append({
            "project": project,
            "match_score": match_score,
            "eligible": eligible
        })

    recommended_projects.sort(key=lambda x: x["match_score"], reverse=True)

   # ================= APPLIED PROJECTS =================
    applied_projects = []

    for proposal in my_proposals:

        project = project_model.find_by_id(proposal["project_id"])

        if not project:
            continue

        match_score = calculate_match_score_ai(freelancer, project)

        applied_projects.append({
            "_id": proposal["_id"],
            "project": project,
            "bid_amount": proposal.get("cost"),
            "cover_letter": proposal.get("message"),
            "status": proposal.get("status"),
            "created_at": proposal.get("created_at"),
            "match_score": match_score
        })


        
    # ================= RENDER =================
    return render_template(
        "freelancer/dashboard.html",
        freelancer=freelancer,
        recommended_projects=recommended_projects,
        applied_projects=applied_projects,
        active_projects=active_projects,
        completed_projects=completed_projects,
        samples=samples,
        profile_incomplete=session.get("profile_incomplete", False),
        profile_missing=session.get("profile_missing", []),
        trust_status = freelancer.get("trust_status", "normal"),
        verified = freelancer.get("verified", False),
        under_review = freelancer.get("under_review", False)
    )


    
# ===============================
# APPLY PROJECT
# ===============================
@freelancer_bp.route("/apply/<project_id>", methods=["GET", "POST"])
@login_required(role="freelancer")
def apply_project(project_id):
    project_model = Project(current_app.db)
    proposal_model = Proposal(current_app.db)
    user_model = User(current_app.db)

    freelancer = user_model.find_by_id(session["user_id"])
    project = project_model.find_by_id(project_id)

    if not project:
        return "Project not found", 404

    if proposal_model.already_applied(project_id, session["user_id"]):
        return redirect(url_for("freelancer.dashboard"))

    if project["status"] != "open":
        return "This project is already assigned", 403

    if request.method == "GET":
        return render_template("freelancer/apply_project.html", project=project)

    proposal_model.create(
        project_id=project_id,
        freelancer_id=session["user_id"],
        message=request.form["message"],
        cost=request.form["cost"],
        timeline=request.form["timeline"],
        match_score=calculate_match_score_ai(
            freelancer,
            project
        )
    )

    return redirect(url_for("freelancer.dashboard"))


# ===============================
# START PROJECT
# ===============================
@freelancer_bp.route("/start-project/<project_id>", methods=["POST"])
@login_required(role="freelancer")
def start_project(project_id):
    project_model = Project(current_app.db)
    project_model.mark_in_progress(project_id)
    return redirect(url_for("freelancer.dashboard"))


# ===============================
# UPLOAD DELIVERABLE
# ===============================
@freelancer_bp.route("/upload-deliverable/<project_id>", methods=["POST"])
@login_required(role="freelancer" )
def upload_deliverable(project_id):
    file = request.files.get("deliverable")
    if not file:
        return redirect(url_for("freelancer.dashboard"))

    filename = secure_filename(file.filename)
    upload_path = os.path.join("static/uploads", filename)
    file.save(upload_path)

    project_model = Project(current_app.db)
    project_model.mark_submitted(project_id, filename)

    return redirect(url_for("freelancer.dashboard"))


# ===============================
# PROFILE ROUTES (UNCHANGED)
# ===============================
@freelancer_bp.route("/profile/<freelancer_id>")
def public_profile(freelancer_id):
    user_model = User(current_app.db)
    sample_model = WorkSample(current_app.db)

    freelancer = user_model.find_by_id(freelancer_id)
    samples = sample_model.get_by_freelancer(freelancer_id)

    return render_template(
        "freelancer/public_profile.html",
        freelancer=freelancer,
        samples=samples
    )


@freelancer_bp.route("/view-application/<proposal_id>")
@login_required(role="freelancer")
def view_application(proposal_id):
    proposal_model = Proposal(current_app.db)
    project_model = Project(current_app.db)
    user_model = User(current_app.db)

    proposal = proposal_model.find_by_id(ObjectId(proposal_id))

    if not proposal:
        return "Proposal not found", 404

    project = project_model.find_by_id(proposal["project_id"])
    if not project:
        return "Project not found", 404

    # 🔴 THIS WAS MISSING
    client = user_model.find_by_id(project["client_id"])

    return render_template(
        "freelancer/view_application.html",
        proposal=proposal,
        project=project,
        client=client   # ✅ REQUIRED
    )

@freelancer_bp.route("/upload-sample", methods=["GET", "POST"])
@login_required(role="freelancer")
def upload_sample():
    if request.method == "GET":
        return render_template("freelancer/upload_sample.html")

    file = request.files.get("sample_file")
    if not file:
        return redirect(url_for("freelancer.dashboard"))

    filename = secure_filename(file.filename)
    upload_path = os.path.join("static/uploads/samples", filename)
    file.save(upload_path)

    file_ext = filename.split(".")[-1].lower()

    file_type = "other"
    if file_ext in ["mp4", "webm"]:
        file_type = "video"
    elif file_ext in ["jpg", "jpeg", "png"]:
        file_type = "image"
    elif file_ext == "pdf":
        file_type = "pdf"
    elif file_ext in ["mp3", "wav"]:
        file_type = "audio"

    sample_model = WorkSample(current_app.db)
    sample_model.create({
        "freelancer_id": ObjectId(session["user_id"]),
        "title": request.form["title"],
        "description": request.form["description"],
        "file": f"samples/{filename}",
        "file_type": file_type,
        "skills": request.form.getlist("skills")
    })

    return redirect(url_for("freelancer.dashboard"))

@freelancer_bp.route("/samples/<freelancer_id>")
def public_samples(freelancer_id):
    sample_model = WorkSample(current_app.db)
    user_model = User(current_app.db)

    freelancer = user_model.find_by_id(freelancer_id)
    samples = sample_model.get_public_samples(freelancer_id)

    return render_template(
        "freelancer/public_samples.html",
        freelancer=freelancer,
        samples=samples
    )

@freelancer_bp.route("/add-sample/<project_id>", methods=["POST"])
@login_required(role="freelancer")
def add_project_as_sample(project_id):
    project_model = Project(current_app.db)
    sample_model = WorkSample(current_app.db)

    project = project_model.find_by_id(project_id)

    # safety checks
    if not project or project.get("status") != "completed":
        return redirect(url_for("freelancer.dashboard"))

    if project.get("sample_status") == "added":
        return redirect(url_for("freelancer.dashboard"))
    
    ext = project["deliverable"].split(".")[-1].lower()
    file_type = "video" if ext in ["mp4", "webm"] else "other"
        
    # create sample
    sample_model.create({
        "freelancer_id": project["assigned_freelancer"],
        "project_id": project["_id"],
        "title": project["title"],
        "description": request.form.get("description"),
        "file": f"uploads/{project['deliverable']}",
        "file_type": file_type,
        "rating": project.get("rating"),
        "feedback": project.get("feedback"),
        "created_at": datetime.utcnow()
    })

    # mark project as sampled
    project_model.mark_as_sampled(project_id)

    return redirect(url_for("freelancer.dashboard"))

@freelancer_bp.route("/deny-project-sample/<project_id>", methods=["POST"])
@login_required(role="freelancer")
def deny_project_sample(project_id):
    project_model = Project(current_app.db)

    project_model.update_project(project_id, {
        "sample_status": "denied",
        "sample_description": None
    })

    return redirect(url_for("freelancer.dashboard"))
