"""
backend/routes/auth.py
------------------------------------------------------------------------
Authentication routes: Signup, Login, Logout.

Uses Flask's server-side session (signed cookie) to track the logged
in user via `session["user_id"]`. A small `login_required` decorator
is exposed here so other blueprints (dashboard, upload, analysis,
ranking) can protect their routes without duplicating the check.
------------------------------------------------------------------------
"""

from functools import wraps
from datetime import datetime

from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from email_validator import validate_email, EmailNotValidError

from backend.models.database import db
from backend.models.user import User

auth_bp = Blueprint("auth", __name__)


def login_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login"))
        return view_func(*args, **kwargs)
    return wrapped


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "GET":
        return render_template("login.html", mode="signup")

    full_name = (request.form.get("full_name") or "").strip()
    email = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""
    confirm_password = request.form.get("confirm_password") or ""
    company_name = (request.form.get("company_name") or "").strip()

    if not full_name or not email or not password:
        flash("Full name, email and password are required.", "danger")
        return redirect(url_for("auth.signup"))

    try:
        validate_email(email)
    except EmailNotValidError:
        flash("Please enter a valid email address.", "danger")
        return redirect(url_for("auth.signup"))

    if len(password) < 6:
        flash("Password must be at least 6 characters long.", "danger")
        return redirect(url_for("auth.signup"))

    if password != confirm_password:
        flash("Passwords do not match.", "danger")
        return redirect(url_for("auth.signup"))

    if User.query.filter_by(email=email).first():
        flash("An account with this email already exists. Please log in.", "danger")
        return redirect(url_for("auth.login"))

    try:
        user = User(full_name=full_name, email=email, company_name=company_name)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
    except Exception:
        db.session.rollback()
        flash("Something went wrong while creating your account. Please try again.", "danger")
        return redirect(url_for("auth.signup"))

    flash("Account created successfully! Please log in.", "success")
    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        if session.get("user_id"):
            return redirect(url_for("dashboard.index"))
        return render_template("login.html", mode="login")

    email = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""

    if not email or not password:
        flash("Please enter both email and password.", "danger")
        return redirect(url_for("auth.login"))

    user = User.query.filter_by(email=email).first()

    if not user or not user.check_password(password):
        flash("Invalid email or password.", "danger")
        return redirect(url_for("auth.login"))

    user.last_login = datetime.utcnow()
    db.session.commit()

    session.clear()
    session["user_id"] = user.id
    session["user_name"] = user.full_name
    session.permanent = True

    flash(f"Welcome back, {user.full_name}!", "success")
    return redirect(url_for("dashboard.index"))


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
