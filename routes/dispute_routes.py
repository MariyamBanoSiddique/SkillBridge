from flask import Blueprint, request, redirect, url_for, session, current_app
from utils.auth_guard import login_required
from models.dispute_model import Dispute
from bson import ObjectId
import os
from werkzeug.utils import secure_filename
from services.admin_engine import evaluate_user


dispute_bp = Blueprint("dispute", __name__, url_prefix="/dispute")


@dispute_bp.route("/raise/<project_id>", methods=["POST"])
@login_required()
def raise_dispute(project_id):

    reason = request.form.get("reason")
    file = request.files.get("evidence")

    if not reason:
        return "Reason required", 400


    filename = None

    if file:
        filename = secure_filename(file.filename)

        path = os.path.join("static/uploads/disputes", filename)
        file.save(path)


    dispute_model = Dispute(current_app.db)

    dispute_model.create(
        project_id=project_id,
        user_id=session["user_id"],
        reason=reason,
        file=filename
    )
    evaluate_user(current_app.db, session["user_id"])


    return redirect(request.referrer)
