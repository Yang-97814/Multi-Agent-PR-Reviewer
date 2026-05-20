"""Pydantic schemas for API request/response validation."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator
import enum


class SeverityEnum(str, enum.Enum):
    """Issue severity levels."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ReviewStatusEnum(str, enum.Enum):
    """Review processing status."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class CreateReviewFromUrlRequest(BaseModel):
    """Request to create a review from a GitHub PR URL."""
    pr_url: str = Field(..., description="GitHub Pull Request URL")
    github_token: Optional[str] = Field(None, description="Optional GitHub token")

    @field_validator("pr_url")
    @classmethod
    def validate_pr_url(cls, v: str) -> str:
        if not v.startswith("https://github.com/"):
            raise ValueError("PR URL must start with https://github.com/")
        if "/pull/" not in v:
            raise ValueError("PR URL must contain '/pull/'")
        return v


class CreateReviewFromDiffRequest(BaseModel):
    """Request to create a review from diff content."""
    diff_content: str = Field(..., description="Raw diff/patch content")
    pr_title: str = Field(default="Local Review", description="PR title")
    repo_owner: str = Field(default="local", description="Repository owner")
    repo_name: str = Field(default="review", description="Repository name")


class ReviewIssueResponse(BaseModel):
    """Response schema for a review issue."""
    id: int
    agent_name: str
    file_path: Optional[str] = None
    line_number: Optional[int] = None
    issue: str
    why_it_matters: Optional[str] = None
    suggested_fix: Optional[str] = None
    severity: SeverityEnum
    created_at: datetime

    class Config:
        from_attributes = True


class ReviewSummary(BaseModel):
    """Response schema for review summary."""
    total: int
    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0


class ReviewResponse(BaseModel):
    """Response schema for a review."""
    id: int
    pr_url: str
    pr_title: Optional[str] = None
    pr_number: Optional[int] = None
    repo_owner: str
    repo_name: str
    status: ReviewStatusEnum
    error_message: Optional[str] = None
    additions: int = 0
    deletions: int = 0
    changed_files_count: int = 0
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None
    summary: Optional[ReviewSummary] = None
    issues: List[ReviewIssueResponse] = []

    class Config:
        from_attributes = True


class ReviewListResponse(BaseModel):
    """Response schema for list of reviews."""
    reviews: List[ReviewResponse]
    total: int
    page: int
    page_size: int


class CreateReviewResponse(BaseModel):
    """Response schema for created review."""
    id: int
    status: ReviewStatusEnum
    message: str = "Review created successfully"


class HealthResponse(BaseModel):
    """Response schema for health check."""
    status: str = "healthy"
    version: str
    llm_configured: bool
    mock_mode: bool


class ErrorResponse(BaseModel):
    """Response schema for errors."""
    error: str
    detail: Optional[str] = None
