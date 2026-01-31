from flask import Blueprint, render_template, request, redirect, url_for, session, current_app
from models.user_model import User
from models.activity_log_model import ActivityLog
from utils.auth_guard import login_required
from werkzeug.utils import secure_filename
import os
from models.project_model import Project
from models.work_sample_model import WorkSample


profile_bp = Blueprint("profile", __name__)
UPLOAD_FOLDER = "static/uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@profile_bp.route("/profile/edit", methods=["GET", "POST"])
@login_required()
def edit_profile():
    user_model = User(current_app.db)
    log_model = ActivityLog(current_app.db)

    user = user_model.find_by_id(session["user_id"])

    if request.method == "POST":

        bio = request.form.get("bio", "")
        skills = request.form.get("skills", "")

        completed = True

        if not bio:
            completed = False

        if user["role"] == "freelancer" and not skills:
            completed = False

        data = {
            "bio": bio,
            "profile_completed": completed
        }


        if user["role"] == "freelancer":
            data.update({
                "skills": [s.strip() for s in request.form.get("skills", "").split(",") if s],
                "hourly_rate": int(request.form.get("hourly_rate", 0)),
                "github": request.form.get("github", ""),
                "linkedin": request.form.get("linkedin", ""),
                "portfolio_links": [request.form.get("portfolio", "")]
            })

        user_model.update_profile(user["_id"], data)
        log_model.log(user_id=user["_id"], action="PROFILE_UPDATED")


        return redirect(url_for(f"{user['role']}.dashboard"))

    return render_template("profile/edit_profile.html", user=user)


@profile_bp.route("/profile/upload-image", methods=["POST"])
@login_required()
def upload_image():
    file = request.files.get("image")
    if not file:
        return redirect(url_for("profile.edit_profile"))

    filename = secure_filename(file.filename)
    file.save(os.path.join(UPLOAD_FOLDER, filename))

    User(current_app.db).update_profile(
        session["user_id"],
        {"profile_image": f"uploads/{filename}"}
    )

    return redirect(url_for(f"{session['role']}.dashboard"))

@profile_bp.route("/view")
@login_required()
def view_profile():
    user_model = User(current_app.db)
    project_model = Project(current_app.db)
    sample_model = WorkSample(current_app.db)

    user = user_model.find_by_id(session["user_id"])
    print(Project, WorkSample)

    samples = []
    completed_projects = []

    if user["role"] == "freelancer":
        samples = sample_model.get_by_freelancer(user["_id"])
        completed_projects = project_model.get_completed_by_freelancer(user["_id"])


    return render_template(
        "profile/view_profile.html",
        user=user,
        samples=samples,
        completed_projects=completed_projects
    )

