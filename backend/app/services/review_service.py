"""Review service - business logic for creating and managing reviews."""
from datetime import datetime
from typing import Optional, Tuple, Dict
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.core.database import Review, ReviewIssue, ReviewStatus, Severity
from app.core.github import GitHubClient
from app.agents.review_graph import ReviewGraph
from app.agents.aggregator import AggregatedReport
from app.schemas.review import (
    CreateReviewFromUrlRequest,
    CreateReviewFromDiffRequest,
)


class ReviewService:
    """Service for managing code reviews."""

    def __init__(self, db: Session):
        self.db = db

    async def create_review_from_url(
        self, request: CreateReviewFromUrlRequest
    ) -> Review:
        """Create a new review from a GitHub PR URL."""
        github_client = GitHubClient(request.github_token)

        pr_info = await github_client.get_pr(request.pr_url)
        owner, repo, pr_number = github_client.parse_pr_url(request.pr_url)

        review = Review(
            pr_url=request.pr_url,
            pr_title=pr_info.title,
            pr_number=pr_number,
            repo_owner=owner,
            repo_name=repo,
            status=ReviewStatus.PENDING,
            additions=pr_info.additions,
            deletions=pr_info.deletions,
            changed_files_count=len(pr_info.changed_files),
        )
        self.db.add(review)
        self.db.commit()
        self.db.refresh(review)

        return review

    def create_review_from_diff(self, request: CreateReviewFromDiffRequest) -> Review:
        """Create a new review from diff content."""
        review = Review(
            pr_url="local://{}/{}".format(request.repo_owner, request.repo_name),
            pr_title=request.pr_title,
            repo_owner=request.repo_owner,
            repo_name=request.repo_name,
            status=ReviewStatus.PENDING,
            changed_files_count=request.diff_content.count("## "),
        )
        self.db.add(review)
        self.db.commit()
        self.db.refresh(review)

        return review

    async def process_review(self, review_id: int, diff_content: str, pr_title: str) -> Review:
        """Process a review by running all agents."""
        review = self.db.query(Review).filter(Review.id == review_id).first()
        if not review:
            raise ValueError("Review {} not found".format(review_id))

        review.status = ReviewStatus.PROCESSING
        self.db.commit()

        try:
            review_graph = ReviewGraph()
            report = await review_graph.run(diff_content, pr_title, review.pr_url)

            self._save_issues(review, report)

            review.status = ReviewStatus.COMPLETED
            review.completed_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(review)

        except Exception as e:
            review.status = ReviewStatus.FAILED
            review.error_message = str(e)
            self.db.commit()
            raise

        return review

    def _save_issues(self, review: Review, report: AggregatedReport) -> None:
        """Save aggregated issues to database."""
        for issue_data in report["issues"]:
            severity_str = issue_data.get("severity", "medium")
            severity_enum = Severity(severity_str.lower())

            issue = ReviewIssue(
                review_id=review.id,
                agent_name=issue_data.get("agent_name", "unknown"),
                file_path=issue_data.get("file_path"),
                line_number=issue_data.get("line_number"),
                issue=issue_data.get("issue", ""),
                why_it_matters=issue_data.get("why_it_matters"),
                suggested_fix=issue_data.get("suggested_fix"),
                severity=severity_enum,
            )
            self.db.add(issue)

    def get_review(self, review_id: int) -> Optional[Review]:
        """Get a review by ID."""
        return self.db.query(Review).filter(Review.id == review_id).first()

    def get_reviews(
        self, page: int = 1, page_size: int = 10, status: Optional[str] = None
    ) -> Tuple[list, int]:
        """Get paginated list of reviews."""
        query = self.db.query(Review)

        if status:
            query = query.filter(Review.status == ReviewStatus(status))

        total = query.count()
        reviews = (
            query.order_by(desc(Review.created_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )

        return reviews, total

    def get_review_summary(self, review: Review) -> Dict:
        """Calculate summary from review issues."""
        issues = review.issues
        summary = {"total": len(issues), "critical": 0, "high": 0, "medium": 0, "low": 0}
        for issue in issues:
            sev = issue.severity.value if hasattr(issue.severity, 'value') else issue.severity
            if sev in summary:
                summary[sev] += 1
        return summary
