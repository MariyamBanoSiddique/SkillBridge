from pymongo import MongoClient
from flask_bcrypt import Bcrypt
from config import Config

bcrypt = Bcrypt()

client = MongoClient(Config.MONGO_URI)
db = client.get_database()
users = db.users

email = "admin@skillbridge.com"

if users.find_one({"email": email}):
    print("Admin already exists")
else:
    hashed_password = bcrypt.generate_password_hash("admin123").decode("utf-8")

    users.insert_one({
        "name": "Admin",
        "email": email,
        "password": hashed_password,
        "role": "admin"
    })

    print("Admin created successfully")
