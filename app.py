"""
app.py
------------------------------------------------------------------------
Application entry point for the AI Resume Screening and Smart
Candidate Ranking System.

Uses the Application Factory pattern (create_app) so the app can be
imported cleanly by tests, WSGI servers, or run directly with
`python app.py` for local development.
------------------------------------------------------------------------
"""

import os
from flask import Flask, render_template, session, redirect, url_for

from config import config_by_name
from backend.models.database import init_db


def create_app(env_name: str = None) -> Flask:
    """
    Application factory.

    Args:
        env_name: "development" or "production". Falls back to the
                  FLASK_ENV environment variable, then "development".
    """
    env_name = env_name or os.environ.get("FLASK_ENV", "development")
    app_config = config_by_name.get(env_name, config_by_name["default"])

    app = Flask(__name__, template_folder="backend/templates", static_folder="backend/static")
    app.config.from_object(app_config)

    # Create upload folders / instance dir if they don't exist yet
    app_config.init_app(app)

    # -------------------------------------------------------------
    # Database
    # -------------------------------------------------------------
    init_db(app)

    # -------------------------------------------------------------
    # Blueprints (routes)
    # -------------------------------------------------------------
    from backend.routes.auth import auth_bp
    from backend.routes.dashboard import dashboard_bp
    from backend.routes.upload import upload_bp
    from backend.routes.analysis import analysis_bp
    from backend.routes.ranking import ranking_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(upload_bp)
    app.register_blueprint(analysis_bp)
    app.register_blueprint(ranking_bp)

    # -------------------------------------------------------------
    # Public landing page
    # -------------------------------------------------------------
    @app.route("/")
    def landing():
        if session.get("user_id"):
            return redirect(url_for("dashboard.index"))
        return render_template("landing.html")

    # -------------------------------------------------------------
    # Error handlers
    # -------------------------------------------------------------
    @app.errorhandler(404)
    def not_found(e):
        return render_template("landing.html"), 404

    @app.errorhandler(413)
    def file_too_large(e):
        return {"error": "File is too large. Maximum upload size is 10 MB."}, 413

    @app.errorhandler(500)
    def server_error(e):
        app.logger.error(f"Internal server error: {e}")
        return {"error": "Something went wrong on our end. Please try again."}, 500

    return app


# Create the app instance for `flask run` / gunicorn
app = create_app()


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
