from bson import ObjectId
from datetime import datetime

class Proposal:
    def __init__(self, db):
        self.collection = db.proposals

    def normalize_id(self, value):
        if isinstance(value, ObjectId):
            return value
        return ObjectId(str(value))

    def create(self, project_id, freelancer_id, message, cost, timeline, match_score):
        if not message or not cost or int(cost) <= 0:
            return  

        self.collection.insert_one({
            "project_id": self.normalize_id(project_id),
            "freelancer_id": self.normalize_id(freelancer_id),
            "message": message,
            "cost": int(cost),
            "timeline": timeline or "Not specified",
            "match_score": match_score,
            "status": "pending",
            "created_at": datetime.utcnow()
        })


    
    def already_applied(self, project_id, freelancer_id):
        return self.collection.find_one({
            "project_id": self.normalize_id(project_id),
            "freelancer_id": self.normalize_id(freelancer_id)
        })

    def get_by_project(self, project_id):
        return list(
            self.collection.find({
                "project_id": self.normalize_id(project_id)
            })
        )

    def get_by_freelancer(self, freelancer_id):
        return list(
            self.collection.find({
                "freelancer_id": self.normalize_id(freelancer_id)
            })
        )
    

    def find_by_id(self, proposal_id):
        return self.collection.find_one({
            "_id": ObjectId(proposal_id)
        })

    def accept_proposal(self, proposal_id):
        self.collection.update_one(
            {"_id": ObjectId(proposal_id)},
            {"$set": {
                "status": "accepted",
                "accepted_at": datetime.utcnow()
            }}
        )
    def reject_proposal(self, proposal_id):
        self.collection.update_one(
            {"_id": ObjectId(proposal_id)},
            {"$set": {
                "status": "rejected",
                "rejected_at": datetime.utcnow()
            }}
        )
    def reject_other_proposals(self, project_id, accepted_proposal_id):
        self.collection.update_many(
            {
                "project_id": self.normalize_id(project_id),
                "_id": {"$ne": self.normalize_id(accepted_proposal_id)}
            },
            {
                "$set": {
                    "status": "rejected",
                    "rejected_at": datetime.utcnow()
                }
            }
        )
    
    def count_all(self):
        return self.collection.count_documents({})

    def get_all(self):
        return list(self.collection.find())
    
    def by_user(self, user_id):
        return list(self.collection.find({
            "freelancer_id": ObjectId(user_id)
        }))


    def get_by_user(self, user_id):
        return list(self.collection.find({
            "freelancer_id": ObjectId(user_id)
        }))
