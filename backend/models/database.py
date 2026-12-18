from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def init_db(app):
    db.init_app(app)

    with app.app_context():
        from backend.models.user import User
        from backend.models.job import Job
        from backend.models.candidate import Candidate

        db.create_all()