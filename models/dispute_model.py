from bson import ObjectId
from datetime import datetime


class Dispute:

    def __init__(self, db):
        self.collection = db.disputes


    def create(self, project_id, user_id, reason, file=None):

        dispute = {
            "project_id": ObjectId(project_id),
            "raised_by": ObjectId(user_id),
            "reason": reason,
            "file": file,

            "status": "pending",   # pending | reviewing | resolved | rejected

            "admin_response": None,
            "resolved_by": None,

            "created_at": datetime.utcnow(),
            "updated_at": None
        }

        self.collection.insert_one(dispute)


    def get_all(self):
        return list(self.collection.find().sort("created_at", -1))


    def get_by_user(self, user_id):

        return list(self.collection.find({
            "raised_by": ObjectId(user_id)
        }))




    def resolve(self, dispute_id, admin_id, response):

        self.collection.update_one(
            {"_id": ObjectId(dispute_id)},
            {"$set": {
                "status": "resolved",
                "admin_response": response,
                "resolved_by": ObjectId(admin_id),
                "updated_at": datetime.utcnow()
            }}
        )
