from flask_bcrypt import Bcrypt
from bson import ObjectId

bcrypt = Bcrypt()

class User:
    def __init__(self, db):
        self.collection = db.users

    # ================= CREATE =================
    def create_user(self, name, email, password, role, skills=None):
        hashed_password = bcrypt.generate_password_hash(password).decode("utf-8")

        if isinstance(skills, str):
            skills = [s.strip().lower() for s in skills.split(",") if s.strip()]
        elif isinstance(skills, list):
            skills = [s.strip().lower() for s in skills if isinstance(s, str)]
        else:
            skills = []

        user = {
            "name": name,
            "email": email,
            "password": hashed_password,
            "role": role,
            "profile_completed": False,
            "is_blocked": False,


            # PROFILE
            "bio": "",
            "skills": skills,
            "hourly_rate": 0,
            "portfolio_links": [],
            "profile_image": "",

            # TRUST / STATUS
            "status": "active",       # active | blocked
            "verified": False,
            "flagged": False,
            "warning_count": 0,
            "trust_score": 100,        # 0-100
            "trust_status": "normal", # normal | low | verified
            "under_review": False,
            "last_login": None,
            "last_activity": None,



            # RATINGS
            "rating_sum": 0,
            "rating_count": 0,

            "profile_completed": False
        }

        self.collection.insert_one(user)

    # ================= FIND =================
    def find_by_email(self, email):
        return self.collection.find_one({"email": email})

    def find_by_id(self, user_id):
        return self.collection.find_one({"_id": ObjectId(user_id)})

    # ================= AUTH =================
    def verify_password(self, stored_password, provided_password):
        return bcrypt.check_password_hash(stored_password, provided_password)

    def update_password(self, user_id, new_password):
        hashed = bcrypt.generate_password_hash(new_password).decode("utf-8")
        self.collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {"password": hashed}}
        )

    # ================= PROFILE =================
    def update_profile(self, user_id, data):
        self.collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": data}
        )


    # ================= RATING =================
    def update_rating(self, user_id, rating):
        self.collection.update_one(
            {"_id": ObjectId(user_id)},
            {
                "$inc": {
                    "rating_sum": int(rating),
                    "rating_count": 1
                }
            }
        )

    # ================= ADMIN COUNTS =================
    def count_all(self):
        return self.collection.count_documents({})

    def count_by_role(self, role):
        return self.collection.count_documents({"role": role})

    def count_active(self):
        return self.collection.count_documents({"status": "active"})

    # ================= ADMIN ACTIONS =================
    def block_user(self, user_id):
        return self.collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {"status": "blocked"}}
        )

    def unblock_user(self, user_id):
        return self.collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {"status": "active"}}
        )

    def verify_user(self, user_id):
        return self.collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {"verified": True}}
        )

    def update(self, user_id, data):
        return self.collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": data}
        )

    def get_all(self):
        return list(self.collection.find())
    
    def update_user(self, user_id, data):

        if isinstance(user_id, str):
            user_id = ObjectId(user_id)

        data.pop("_id", None)
        data.pop("password", None)
        data.pop("email", None)

        # ✅ AUTO MARK PROFILE COMPLETE
        if data:
            data["profile_completed"] = True

        self.collection.update_one(
            {"_id": user_id},
            {"$set": data}
        )


    def flag_user(self, user_id):

        user = self.find_by_id(user_id)

        warnings = user.get("warning_count", 0) + 1

        update = {
            "flagged": True,
            "warning_count": warnings
        }

        # 🚨 AUTO BLOCK AFTER 3
        # Soft warning only (no auto block)
        if warnings >= 3:
            update["under_review"] = True


        return self.collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": update}
        )


    def unflag_user(self, user_id):
        return self.collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {"flagged": False}}
        )

