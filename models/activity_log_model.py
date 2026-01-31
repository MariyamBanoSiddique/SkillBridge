from datetime import datetime


class ActivityLog:

    def __init__(self, db):
        self.collection = db.activity_logs


    # ===============================
    # STANDARD LOG (RECOMMENDED)
    # ===============================
    def log(self, user_id, action, metadata=None):
        """
        Save structured activity log.
        Used for admin actions, disputes, security, etc.
        """

        if not user_id or not action:
            return None

        log_data = {
            "user_id": user_id,
            "action": action,
            "metadata": metadata or {},
            "timestamp": datetime.utcnow()
        }

        return self.collection.insert_one(log_data)


    # ===============================
    # GENERIC CREATE (ADVANCED USE)
    # ===============================
    def create(self, data):
        """
        Insert custom activity record.
        Used when dynamic logging is required.
        """

        if not isinstance(data, dict):
            return None

        # Prevent overriding timestamp
        data.pop("timestamp", None)

        data["timestamp"] = datetime.utcnow()

        return self.collection.insert_one(data)


    # ===============================
    # FETCH LOGS
    # ===============================
    def get_by_user(self, user_id, limit=50):
        """
        Get recent logs of a user
        """

        return list(
            self.collection.find(
                {"user_id": user_id}
            )
            .sort("timestamp", -1)
            .limit(limit)
        )


    # ===============================
    # ADMIN VIEW ALL
    # ===============================
    def get_all(self, limit=200):
        """
        Admin: View all system logs
        """

        return list(
            self.collection.find()
            .sort("timestamp", -1)
            .limit(limit)
        )
