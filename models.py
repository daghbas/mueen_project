from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import json

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # العلاقات
    learning_style = db.relationship('LearningStyle', backref='user', uselist=False, cascade='all, delete-orphan')
    personality = db.relationship('PersonalityTraits', backref='user', uselist=False, cascade='all, delete-orphan')
    interests = db.relationship('Interest', backref='user', uselist=False, cascade='all, delete-orphan')
    recommendations = db.relationship('CareerRecommendation', backref='user', cascade='all, delete-orphan')
    learning_progress = db.relationship('UserLearningProgress', backref='user', cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'full_name': self.full_name,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class LearningStyle(db.Model):
    __tablename__ = 'learning_styles'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    visual_score = db.Column(db.Float, default=0)
    auditory_score = db.Column(db.Float, default=0)
    reading_writing_score = db.Column(db.Float, default=0)
    kinesthetic_score = db.Column(db.Float, default=0)
    logical_score = db.Column(db.Float, default=0)
    social_score = db.Column(db.Float, default=0)
    solitary_score = db.Column(db.Float, default=0)
    dominant_style = db.Column(db.String(50))
    assessment_date = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'visual_score': self.visual_score,
            'auditory_score': self.auditory_score,
            'reading_writing_score': self.reading_writing_score,
            'kinesthetic_score': self.kinesthetic_score,
            'logical_score': self.logical_score,
            'social_score': self.social_score,
            'solitary_score': self.solitary_score,
            'dominant_style': self.dominant_style,
            'assessment_date': self.assessment_date.isoformat() if self.assessment_date else None
        }

class PersonalityTraits(db.Model):
    __tablename__ = 'personality_traits'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    openness = db.Column(db.Float, default=0)
    conscientiousness = db.Column(db.Float, default=0)
    extraversion = db.Column(db.Float, default=0)
    agreeableness = db.Column(db.Float, default=0)
    neuroticism = db.Column(db.Float, default=0)
    assessment_date = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'openness': self.openness,
            'conscientiousness': self.conscientiousness,
            'extraversion': self.extraversion,
            'agreeableness': self.agreeableness,
            'neuroticism': self.neuroticism,
            'assessment_date': self.assessment_date.isoformat() if self.assessment_date else None
        }

class Interest(db.Model):
    __tablename__ = 'interests'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    technical_interests = db.Column(db.Text)
    creative_interests = db.Column(db.Text)
    social_interests = db.Column(db.Text)
    analytical_interests = db.Column(db.Text)
    parsed_interests = db.Column(db.Text)  # JSON as text for SQLite compatibility
    assessment_date = db.Column(db.DateTime, default=datetime.utcnow)

    def set_parsed_interests(self, interests_dict):
        self.parsed_interests = json.dumps(interests_dict, ensure_ascii=False)

    def get_parsed_interests(self):
        if self.parsed_interests:
            return json.loads(self.parsed_interests)
        return {}

    def to_dict(self):
        return {
            'technical_interests': self.technical_interests,
            'creative_interests': self.creative_interests,
            'social_interests': self.social_interests,
            'analytical_interests': self.analytical_interests,
            'parsed_interests': self.get_parsed_interests(),
            'assessment_date': self.assessment_date.isoformat() if self.assessment_date else None
        }

class CareerRecommendation(db.Model):
    __tablename__ = 'career_recommendations'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    recommended_careers = db.Column(db.Text)  # JSON as text
    confidence_scores = db.Column(db.Text)  # JSON as text
    reasoning = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_recommended_careers(self, careers_list):
        self.recommended_careers = json.dumps(careers_list, ensure_ascii=False)

    def get_recommended_careers(self):
        if self.recommended_careers:
            return json.loads(self.recommended_careers)
        return []

    def set_confidence_scores(self, scores_list):
        self.confidence_scores = json.dumps(scores_list, ensure_ascii=False)

    def get_confidence_scores(self):
        if self.confidence_scores:
            return json.loads(self.confidence_scores)
        return []

    def to_dict(self):
        return {
            'recommended_careers': self.get_recommended_careers(),
            'confidence_scores': self.get_confidence_scores(),
            'reasoning': self.reasoning,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class QuizResponse(db.Model):
    __tablename__ = 'quiz_responses'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    quiz_type = db.Column(db.String(50), nullable=False)  # 'learning_style', 'personality', 'interests'
    responses = db.Column(db.Text)  # JSON as text
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_responses(self, responses_dict):
        self.responses = json.dumps(responses_dict, ensure_ascii=False)

    def get_responses(self):
        if self.responses:
            return json.loads(self.responses)
        return {}

class UserLearningProgress(db.Model):
    __tablename__ = 'user_learning_progress'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    resource_id = db.Column(db.String(255), nullable=False) # ID from learning_resources.json
    status = db.Column(db.String(50), default='not_started') # 'not_started', 'in_progress', 'completed'
    started_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'resource_id': self.resource_id,
            'status': self.status,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
