"""SQLAlchemy database models."""
from datetime import datetime
from typing import Optional
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    Float,
    Boolean,
    ForeignKey,
    Enum as SQLEnum,
)
from sqlalchemy.orm import DeclarativeBase, relationship
import enum


class ReviewStatus(str, enum.Enum):
    """Review processing status."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Severity(str, enum.Enum):
    """Issue severity levels."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Base(DeclarativeBase):
    """Base class for all models."""
    pass


class Review(Base):
    """PR Review model storing overall review metadata."""
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    pr_url = Column(String(500), nullable=False)
    pr_title = Column(String(500), nullable=True)
    pr_number = Column(Integer, nullable=True)
    repo_owner = Column(String(200), nullable=False)
    repo_name = Column(String(200), nullable=False)
    status = Column(SQLEnum(ReviewStatus), default=ReviewStatus.PENDING)
    error_message = Column(Text, nullable=True)
    additions = Column(Integer, default=0)
    deletions = Column(Integer, default=0)
    changed_files_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    issues = relationship("ReviewIssue", back_populates="review", cascade="all, delete-orphan")


class ReviewIssue(Base):
    """Individual review issue from an agent."""
    __tablename__ = "review_issues"

    id = Column(Integer, primary_key=True, index=True)
    review_id = Column(Integer, ForeignKey("reviews.id"), nullable=False)
    agent_name = Column(String(100), nullable=False)
    file_path = Column(String(500), nullable=True)
    line_number = Column(Integer, nullable=True)
    issue = Column(Text, nullable=False)
    why_it_matters = Column(Text, nullable=True)
    suggested_fix = Column(Text, nullable=True)
    severity = Column(SQLEnum(Severity), default=Severity.MEDIUM)
    created_at = Column(DateTime, default=datetime.utcnow)

    review = relationship("Review", back_populates="issues")
