"""Review API routes."""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from sqlalchemy.orm import Session
from typing import Optional, List

from app.db import get_db
from app.schemas.review import (
    CreateReviewFromUrlRequest,
    CreateReviewFromDiffRequest,
    ReviewResponse,
    ReviewListResponse,
    CreateReviewResponse,
    ReviewSummary,
    ReviewIssueResponse,
    ErrorResponse,
)
from app.services.review_service import ReviewService
from app.core.github import GitHubClient
from app.agents.review_graph import ReviewGraph
from app.agents.aggregator import AggregatorAgent


router = APIRouter(prefix="/reviews", tags=["reviews"])


async def process_review_task(review_id: int, diff_content: str, pr_title: str, db: Session) -> None:
    """Background task to process a review."""
    service = ReviewService(db)
    try:
        await service.process_review(review_id, diff_content, pr_title)
    except Exception:
        pass


@router.post("/from-url", response_model=CreateReviewResponse, status_code=201)
async def create_review_from_url(
    request: CreateReviewFromUrlRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """Create a new review from a GitHub PR URL."""
    try:
        service = ReviewService(db)
        review = await service.create_review_from_url(request)

        github_client = GitHubClient(request.github_token)
        pr_info = await github_client.get_pr(request.pr_url)

        background_tasks.add_task(
            process_review_task,
            review.id,
            pr_info.diff_content,
            pr_info.title,
            db,
        )

        return CreateReviewResponse(id=review.id, status=review.status)

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/from-diff", response_model=CreateReviewResponse, status_code=201)
async def create_review_from_diff(
    request: CreateReviewFromDiffRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """Create a new review from diff content."""
    service = ReviewService(db)
    review = service.create_review_from_diff(request)

    background_tasks.add_task(
        process_review_task,
        review.id,
        request.diff_content,
        request.pr_title,
        db,
    )

    return CreateReviewResponse(id=review.id, status=review.status)


@router.get("/{review_id}", response_model=ReviewResponse)
async def get_review(
    review_id: int,
    db: Session = Depends(get_db),
):
    """Get a review by ID."""
    service = ReviewService(db)
    review = service.get_review(review_id)

    if not review:
        raise HTTPException(status_code=404, detail="Review not found")

    summary = service.get_review_summary(review)
    summary_model = ReviewSummary(**summary)

    issues = [
        ReviewIssueResponse(
            id=issue.id,
            agent_name=issue.agent_name,
            file_path=issue.file_path,
            line_number=issue.line_number,
            issue=issue.issue,
            why_it_matters=issue.why_it_matters,
            suggested_fix=issue.suggested_fix,
            severity=issue.severity,
            created_at=issue.created_at,
        )
        for issue in review.issues
    ]

    return ReviewResponse(
        id=review.id,
        pr_url=review.pr_url,
        pr_title=review.pr_title,
        pr_number=review.pr_number,
        repo_owner=review.repo_owner,
        repo_name=review.repo_name,
        status=review.status,
        error_message=review.error_message,
        additions=review.additions,
        deletions=review.deletions,
        changed_files_count=review.changed_files_count,
        created_at=review.created_at,
        updated_at=review.updated_at,
        completed_at=review.completed_at,
        summary=summary_model,
        issues=issues,
    )


@router.get("/{review_id}/report.md")
async def get_review_report(
    review_id: int,
    db: Session = Depends(get_db),
):
    """Get review as Markdown report."""
    from app.core.database import ReviewStatus as DBReviewStatus

    service = ReviewService(db)
    review = service.get_review(review_id)

    if not review:
        raise HTTPException(status_code=404, detail="Review not found")

    if review.status != DBReviewStatus.COMPLETED:
        return {"error": "Review not completed yet", "status": review.status}

    aggregator = AggregatorAgent()
    from app.agents.base import ReviewIssue

    issues: List[ReviewIssue] = [
        ReviewIssue(
            file_path=issue.file_path,
            line_number=issue.line_number,
            issue=issue.issue,
            why_it_matters=issue.why_it_matters,
            suggested_fix=issue.suggested_fix,
            severity=issue.severity.value if hasattr(issue.severity, 'value') else issue.severity,
            agent_name=issue.agent_name,
        )
        for issue in review.issues
    ]

    from app.agents.aggregator import AggregatedReport
    report = AggregatedReport(
        summary=service.get_review_summary(review),
        issues=issues,
    )

    markdown = await aggregator.generate_markdown_report(
        report, review.pr_title or "Review", review.pr_url
    )

    return {"report": markdown}


@router.get("/", response_model=ReviewListResponse)
async def list_reviews(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """List all reviews with pagination."""
    service = ReviewService(db)
    reviews, total = service.get_reviews(page, page_size, status)

    review_responses = []
    for review in reviews:
        summary = service.get_review_summary(review)
        review_responses.append(
            ReviewResponse(
                id=review.id,
                pr_url=review.pr_url,
                pr_title=review.pr_title,
                pr_number=review.pr_number,
                repo_owner=review.repo_owner,
                repo_name=review.repo_name,
                status=review.status,
                error_message=review.error_message,
                additions=review.additions,
                deletions=review.deletions,
                changed_files_count=review.changed_files_count,
                created_at=review.created_at,
                updated_at=review.updated_at,
                completed_at=review.completed_at,
                summary=ReviewSummary(**summary),
                issues=[],
            )
        )

    return ReviewListResponse(
        reviews=review_responses,
        total=total,
        page=page,
        page_size=page_size,
    )
