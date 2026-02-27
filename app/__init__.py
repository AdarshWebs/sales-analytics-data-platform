from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv


db = SQLAlchemy()


def create_app():
    load_dotenv()

    app = Flask(__name__)
    app.config.from_object("app.config.Config")

    db.init_app(app)
    from app.routes.sales_routes import sales_bp

    app.register_blueprint(sales_bp)

    return app
