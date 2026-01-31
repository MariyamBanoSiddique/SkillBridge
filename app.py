from flask import Flask, render_template
from pymongo import MongoClient
from flask_bcrypt import Bcrypt
from config import Config

from routes.auth_routes import auth_bp
from routes.client_routes import client_bp
from routes.freelancer_routes import freelancer_bp
from routes.admin_routes import admin_bp
from routes.profile_routes import profile_bp
from routes.dispute_routes import dispute_bp


bcrypt = Bcrypt()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    app.secret_key = app.config["SECRET_KEY"]
    bcrypt.init_app(app)

    # MongoDB
    client = MongoClient(app.config["MONGO_URI"])
    app.db = client.get_database()

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(client_bp)
    app.register_blueprint(freelancer_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(dispute_bp)

    # Home route
    @app.route("/")
    def home():
        return render_template("home.html")

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)
