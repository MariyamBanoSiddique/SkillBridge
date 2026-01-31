import os

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY") or "skillbridge_secret_key"

    MONGO_URI = "mongodb://localhost:27017/skillbridge_db"
