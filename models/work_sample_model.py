from bson import ObjectId

class WorkSample:
    def __init__(self, db):
        self.collection = db.work_samples

    def create(self, data):
        return self.collection.insert_one(data)

    def get_by_freelancer(self, freelancer_id):
        if isinstance(freelancer_id, str):
            freelancer_id = ObjectId(freelancer_id)
        return list(self.collection.find({"freelancer_id": freelancer_id}))


    def get_public_samples(self, freelancer_id):
        if isinstance(freelancer_id, str):
            freelancer_id = ObjectId(freelancer_id)

        return list(self.collection.find({
            "freelancer_id": freelancer_id
        }))
