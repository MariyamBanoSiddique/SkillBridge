from flask import Blueprint, render_template, session, redirect
dashboard_bp = Blueprint("dashboard", __name__)

@dashboard_bp.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/")

    return render_template(
        "dashboard.html",
        name=session.get("name"),
        image_id=session.get("image_id")
    )


@dashboard_bp.route("/logout")
def logout():
    session.clear()
    return redirect("/")
