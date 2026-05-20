"""Unit tests for database models."""
import pytest
import os
from datetime import datetime
from app.core.database import Review, ReviewIssue, ReviewStatus, Severity, Base
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


TEST_DATABASE_URL = "sqlite:///./test_models_{}.db".format(os.getpid())


@pytest.fixture(scope="function")
def db_engine():
    """Create test database engine."""
    engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    try:
        os.remove(TEST_DATABASE_URL.replace("sqlite:///", ""))
    except:
        pass


class TestReviewModel:
    """Tests for Review model."""

    def test_review_creation(self, db_engine):
        """Test creating a Review instance."""
        Session = sessionmaker(bind=db_engine)
        session = Session()

        review = Review(
            pr_url="https://github.com/test/repo/pull/1",
            pr_title="Test PR",
            repo_owner="test",
            repo_name="repo",
        )
        session.add(review)
        session.commit()
        session.refresh(review)

        assert review.pr_url == "https://github.com/test/repo/pull/1"
        assert review.pr_title == "Test PR"
        assert review.status == ReviewStatus.PENDING
        assert review.additions == 0
        assert review.deletions == 0

        session.close()

    def test_review_with_issues_relationship(self, db_engine):
        """Test Review-Issue relationship."""
        Session = sessionmaker(bind=db_engine)
        session = Session()

        review = Review(
            pr_url="https://github.com/test/repo/pull/1",
            repo_owner="test",
            repo_name="repo",
        )
        session.add(review)
        session.commit()

        issue = ReviewIssue(
            review_id=review.id,
            agent_name="security",
            file_path="test.py",
            issue="Test issue",
            severity=Severity.HIGH,
        )
        session.add(issue)
        session.commit()

        assert len(review.issues) == 1
        assert review.issues[0].issue == "Test issue"

        session.close()


class TestReviewIssueModel:
    """Tests for ReviewIssue model."""

    def test_issue_creation(self, db_engine):
        """Test creating a ReviewIssue instance."""
        Session = sessionmaker(bind=db_engine)
        session = Session()

        review = Review(
            pr_url="https://github.com/test/repo/pull/1",
            repo_owner="test",
            repo_name="repo",
        )
        session.add(review)
        session.commit()

        issue = ReviewIssue(
            review_id=review.id,
            agent_name="code_quality",
            file_path="src/main.py",
            line_number=42,
            issue="Complex function",
            why_it_matters="Hard to maintain",
            suggested_fix="Simplify",
            severity=Severity.MEDIUM,
        )
        session.add(issue)
        session.commit()
        session.refresh(issue)

        assert issue.agent_name == "code_quality"
        assert issue.file_path == "src/main.py"
        assert issue.line_number == 42
        assert issue.severity == Severity.MEDIUM

        session.close()

    def test_issue_optional_fields(self, db_engine):
        """Test issue with optional fields null."""
        Session = sessionmaker(bind=db_engine)
        session = Session()

        review = Review(
            pr_url="https://github.com/test/repo/pull/1",
            repo_owner="test",
            repo_name="repo",
        )
        session.add(review)
        session.commit()

        issue = ReviewIssue(
            review_id=review.id,
            agent_name="test",
            issue="Missing test",
            severity=Severity.HIGH,
        )
        session.add(issue)
        session.commit()
        session.refresh(issue)

        assert issue.file_path is None
        assert issue.line_number is None
        assert issue.why_it_matters is None

        session.close()


class TestEnums:
    """Tests for enum values."""

    def test_review_status_values(self):
        """Test ReviewStatus enum values."""
        assert ReviewStatus.PENDING.value == "pending"
        assert ReviewStatus.PROCESSING.value == "processing"
        assert ReviewStatus.COMPLETED.value == "completed"
        assert ReviewStatus.FAILED.value == "failed"

    def test_severity_values(self):
        """Test Severity enum values."""
        assert Severity.CRITICAL.value == "critical"
        assert Severity.HIGH.value == "high"
        assert Severity.MEDIUM.value == "medium"
        assert Severity.LOW.value == "low"
