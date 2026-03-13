from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Candidate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    linkedin = db.Column(db.String(200), nullable=True)
    github = db.Column(db.String(200), nullable=True)
    
    # Paths to stored files
    photo_path = db.Column(db.String(255), nullable=True)
    resume_path = db.Column(db.String(255), nullable=True)
    
    # Extracted data
    skills = db.Column(db.Text, nullable=True)
    education = db.Column(db.Text, nullable=True)
    projects = db.Column(db.Text, nullable=True)
    
    # Face embedding (stored as a comma-separated string or binary blob; using string for simplicity)
    face_encoding = db.Column(db.Text, nullable=True)
    
    # Resume text embedding (for semantic search, stored as a JSON string)
    resume_embedding = db.Column(db.Text, nullable=True)
    
    # Verification data
    is_authenticated = db.Column(db.Boolean, default=False)
    distance_score = db.Column(db.Float, nullable=True)
    verified_time = db.Column(db.DateTime, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Candidate {self.name}>'
