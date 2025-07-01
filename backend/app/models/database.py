from sqlalchemy import Column, String, Integer, DateTime, Text, Enum, ForeignKey
from datetime import datetime
from app.core.database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True)  # Descope user ID
    email = Column(String, unique=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class UserProfile(Base):
    __tablename__ = "user_profiles"
    id = Column(Integer, primary_key=True)
    user_id = Column(String, ForeignKey("users.id"))
    openai_api_key = Column(String, nullable=True)  # Encrypted - only used in multi-tenant mode
    notion_api_key = Column(String, nullable=True)  # Encrypted - only used in multi-tenant mode
    review_prompt = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Submission(Base):
    __tablename__ = "submissions"
    id = Column(Integer, primary_key=True)
    user_id = Column(String, ForeignKey("users.id"))
    notion_url = Column(String, nullable=False)
    page_id = Column(String, nullable=False)
    status = Column(Enum('pending', 'processing', 'completed', 'failed', name='submission_status'))
    review_comments = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)  # Track number of retry attempts
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow) 