from flask import Blueprint, render_template, request, redirect, session
from passlib.context import CryptContext

auth_bp = Blueprint("auth", __name__)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

@auth_bp.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        user = None  # users_collection.find_one({"email": email})

        if user and pwd_context.verify(password, user["password"]):
            session["user_id"] = str(user["_id"])
            session["name"] = user["name"]
            session["role"] = user["role"]
            session["image_id"] = user.get("profile_image_id")
            return redirect("/dashboard")
        return "Invalid credentials"
    return render_template("login.html")

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        user_data = {
            "name": request.form["name"],
            "email": request.form["email"],
            "password": pwd_context.hash(request.form["password"]),
            "role": request.form["role"],  # client / freelancer
            "profile_image_id": None,
            "trust_score": "Unverified"
        }
        return redirect("/")
    return render_template("register.html")
