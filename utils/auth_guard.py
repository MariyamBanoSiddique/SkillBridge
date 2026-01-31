from functools import wraps
from flask import session, redirect, url_for, current_app
from models.user_model import User


def login_required(role=None, require_profile=True):

    def decorator(f):

        @wraps(f)
        def wrapper(*args, **kwargs):

            # 1. Check login
            if "user_id" not in session:
                return redirect(url_for("auth.login"))

            user = User(current_app.db).find_by_id(session["user_id"])

            if not user:
                session.clear()
                return redirect(url_for("auth.login"))

            # 2. Blocked users
            # Blocked users (EXCEPT ADMIN)
            if user.get("status") == "blocked" and user.get("role") != "admin":

                session.clear()
                return redirect(url_for("auth.login"))

            # 3. Role check
            if role and user.get("role") != role:
                return redirect(url_for("auth.login"))

            # 4. Profile completeness check (for snackbar + popup)
            if user.get("role") != "admin":

                missing = []

                # -------- Common Fields --------
                if not user.get("bio"):
                    missing.append("Bio")

                if not user.get("profile_image"):
                    missing.append("Profile Photo")

                # -------- Freelancer Fields --------
                if user.get("role") == "freelancer":

                    if not user.get("skills"):
                        missing.append("Skills")

                    if not user.get("hourly_rate"):
                        missing.append("Hourly Rate")

                # -------- Client Fields --------
                if user.get("role") == "client":

                    if not user.get("bio"):
                        missing.append("Business Description")

                # Save in session
                session["profile_missing"] = missing
                session["profile_incomplete"] = len(missing) > 0

            else:
                # Admin does not need profile check
                session["profile_incomplete"] = False
                session["profile_missing"] = []

            return f(*args, **kwargs)

        return wrapper

    return decorator
