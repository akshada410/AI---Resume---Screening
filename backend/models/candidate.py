import json
from datetime import datetime

from backend.models.database import db


class Candidate(db.Model):
    __tablename__ = "candidates"

    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.Integer, db.ForeignKey("jobs.id"), nullable=False)

    name = db.Column(db.String(160))
    email = db.Column(db.String(160))
    phone = db.Column(db.String(40))

    resume_filename = db.Column(db.String(255))
    resume_path = db.Column(db.String(500))
    raw_text = db.Column(db.Text)

    skills_json = db.Column(db.Text, default="[]")
    total_experience_years = db.Column(db.Float, default=0)
    education = db.Column(db.String(255))
    projects_count = db.Column(db.Integer, default=0)

    ats_score = db.Column(db.Float, default=0)
    job_match_percent = db.Column(db.Float, default=0)
    final_score = db.Column(db.Float, default=0)

    cost_units = db.Column(db.Integer, default=10)

    ai_summary = db.Column(db.Text)
    ai_feedback = db.Column(db.Text)
    ai_roadmap_json = db.Column(db.Text)

    status = db.Column(db.String(20), default="Pending")
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

    def get_skills(self):
        try:
            return json.loads(self.skills_json or "[]")
        except (ValueError, TypeError):
            return []

    def set_skills(self, skills_list):
        self.skills_json = json.dumps(
            sorted(set(s.strip() for s in skills_list if s.strip()))
        )

    def get_roadmap(self):
        try:
            return json.loads(self.ai_roadmap_json or "[]")
        except (ValueError, TypeError):
            return []

    def set_roadmap(self, ordered_list):
        self.ai_roadmap_json = json.dumps(ordered_list)

    def __repr__(self):
        return f"<Candidate {self.name} ({self.job_match_percent}%)>"