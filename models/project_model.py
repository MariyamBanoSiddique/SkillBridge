from bson import ObjectId
from datetime import datetime

class Project:
    def __init__(self, db):
        self.collection = db.projects

    def normalize_id(self, value):
        if isinstance(value, ObjectId):
            return value
        return ObjectId(str(value))

    # CREATE PROJECT
    def create_project(self, title, description, skills, budget, client_id):
        self.collection.insert_one({
            "title": title,
            "description": description,
            "skills": skills,
            "budget": int(budget),
            "client_id": self.normalize_id(client_id),
            "status": "open",
            "created_at": datetime.utcnow()
        })

    # GET CLIENT PROJECTS
    def get_projects_by_client(self, client_id):
        return self.collection.find(
            {"client_id": client_id}
        ).sort("created_at", -1)


    # GET ALL OPEN PROJECTS (FREELANCER)
    def get_open_projects(self):
        return list(self.collection.find({"status": "open"}))


    # FIND BY ID
    def find_by_id(self, project_id):
        return self.collection.find_one({
            "_id": self.normalize_id(project_id)
        })

    # UPDATE PROJECT (ONLY IF OPEN)
    def update_project(self, project_id, data):
        self.collection.update_one(
            {"_id": self.normalize_id(project_id)},
            {"$set": data}
        )



    # DELETE PROJECT (ONLY IF OPEN)
    def delete_project(self, project_id):
        self.collection.delete_one({
            "_id": self.normalize_id(project_id),
            "status": "open"
        })

    # MARK AS HIRED
    def mark_as_hired(self, project_id, freelancer_id):
        self.collection.update_one(
            {"_id": ObjectId(project_id)},
            {"$set": {
                "status": "hired",
                "assigned_freelancer": ObjectId(freelancer_id)
            }}
        )

    def add_deliverable(self, project_id, file_info):
        self.collection.update_one(
            {"_id": ObjectId(project_id)},
            {"$push": {
                "deliverables": file_info
            }}
        )
    def mark_in_progress(self, project_id):
        self.collection.update_one(
            {"_id": ObjectId(project_id)},
            {"$set": {"status": "in_progress"}}
        )

    def mark_completed(self, project_id):
        self.collection.update_one(
            {"_id": ObjectId(project_id)},
            {"$set": {
                "status": "completed",
                "completed_at": datetime.utcnow()
            }}
        )
    
    def mark_submitted(self, project_id, filename):
        self.collection.update_one(
            {"_id": ObjectId(project_id)},
            {
                "$set": {
                    "status": "submitted",
                    "deliverable": filename,
                    "revision_note": None   # 🔥 clear old note
                }
            }
        )


    def mark_revision_requested(self, project_id, note=""):
        self.collection.update_one(
            {"_id": ObjectId(project_id)},
            {"$set": {
                "status": "revision_requested",
                "revision_note": note,
                "revision_at": datetime.utcnow()
            }}
        )

    def add_feedback(self, project_id, rating, feedback):
        self.collection.update_one(
            {"_id": ObjectId(project_id)},
            {"$set": {
                "rating": int(rating),
                "feedback": feedback,
                "rated": True   # ✅ IMPORTANT
            }}
        )

    def get_completed_by_freelancer(self, freelancer_id):
        if isinstance(freelancer_id, str):
            freelancer_id = ObjectId(freelancer_id)

        return list(self.collection.find({
            "assigned_freelancer": freelancer_id,
            "status": "completed"
        }))
    def get_by_query(self, query):
        return list(self.collection.find(query))
    
    # add this method
    def mark_as_sampled(self, project_id):
    # ✅ FETCH PROJECT FIRST (THIS WAS MISSING)
        project = self.collection.find_one({
            "_id": ObjectId(project_id)
        })

        if not project:
            return False

        filename = project.get("deliverable")
        if not filename:
            return False

        # ✅ DETECT FILE TYPE
        file_ext = filename.split(".")[-1].lower()

        file_type = "other"
        if file_ext in ["jpg", "jpeg", "png"]:
            file_type = "image"
        elif file_ext in ["mp4", "webm"]:
            file_type = "video"

        # ✅ SAMPLE DATA (USED BY PROFILE PAGE)
        sample = {
            "title": project.get("title"),
            "description": project.get("feedback", ""),
            "file": f"uploads/{filename}",
            "file_type": file_type,
            "rating": project.get("rating"),
            "feedback": project.get("feedback"),
            "created_at": datetime.utcnow()
        }

        # ✅ MARK PROJECT AS SAMPLED
        self.collection.update_one(
            {"_id": ObjectId(project_id)},
            {
                "$set": {"sample_status": "added"},
                "$push": {"samples": sample}   # 🔥 THIS WAS ALSO MISSING
            }
        )

        return True


    def mark_sample_denied(self, project_id):
        self.collection.update_one(
            {"_id": ObjectId(project_id)},
            {"$set": {"sample_status": "denied"}}
        )

    # ================= ADMIN =================
    def get_all(self):
        return list(self.collection.find())

    def get_disputed(self):
        return list(self.collection.find({
            "$or": [
                {"status": "revision_requested"},
                {"rating": {"$lte": 2}}
            ]
        }))

    def count_all(self):
        return self.collection.count_documents({})

    def count_completed(self):
        return self.collection.count_documents({"status": "completed"})
    # BACKWARD COMPATIBILITY (DO NOT REMOVE)
    def get_all_projects(self):
        return self.get_open_projects()

    # ================= CLIENT STATS =================
    def count_by_client(self, client_id):
        return self.collection.count_documents({
            "client_id": ObjectId(client_id)
        })

    def count_hired_by_client(self, client_id):
        return self.collection.count_documents({
            "client_id": ObjectId(client_id),
            "status": {"$in": ["hired", "in_progress", "submitted"]}
        })

    def count_completed_by_client(self, client_id):
        return self.collection.count_documents({
            "client_id": ObjectId(client_id),
            "status": "completed"
        })
    def count_open_by_client(self, client_id):
        if isinstance(client_id, str):
            client_id = ObjectId(client_id)

        return self.collection.count_documents({
            "client_id": client_id,
            "status": "open"
    })
    
    def count_working_by_client(self, client_id):
        return self.collection.count_documents({
            "client_id": ObjectId(client_id),
            "status": {"$in": ["hired", "in_progress", "submitted"]}
        })


    def by_user(self, user_id):

        return list(self.collection.find({
            "$or": [
                {"client_id": ObjectId(user_id)},
                {"assigned_freelancer": ObjectId(user_id)}
            ]
        }))

# ================= ADMIN SUPPORT =================
    def get_by_user(self, user_id):

        try:
            uid = ObjectId(user_id)
        except:
            uid = user_id

        return list(self.collection.find({
            "$or": [
                {"client_id": uid},
                {"assigned_freelancer": uid}
            ]
        }))

