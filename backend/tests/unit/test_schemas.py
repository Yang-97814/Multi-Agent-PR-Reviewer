"""Unit tests for schemas."""
import pytest
from pydantic import ValidationError
from app.schemas.review import (
    CreateReviewFromUrlRequest,
    CreateReviewFromDiffRequest,
    ReviewIssueResponse,
    SeverityEnum,
    ReviewStatusEnum,
)


class TestCreateReviewFromUrlRequest:
    """Tests for CreateReviewFromUrlRequest schema."""

    def test_valid_url(self):
        """Test validation of valid PR URL."""
        request = CreateReviewFromUrlRequest(
            pr_url="https://github.com/owner/repo/pull/123"
        )
        assert request.pr_url == "https://github.com/owner/repo/pull/123"

    def test_invalid_url_no_github(self):
        """Test validation rejects non-GitHub URL."""
        with pytest.raises(ValidationError):
            CreateReviewFromUrlRequest(
                pr_url="https://gitlab.com/owner/repo/pull/123"
            )

    def test_invalid_url_no_pull(self):
        """Test validation rejects URL without /pull/."""
        with pytest.raises(ValidationError):
            CreateReviewFromUrlRequest(
                pr_url="https://github.com/owner/repo/issues/123"
            )

    def test_optional_github_token(self):
        """Test optional GitHub token."""
        request = CreateReviewFromUrlRequest(
            pr_url="https://github.com/owner/repo/pull/123",
            github_token="ghp_test",
        )
        assert request.github_token == "ghp_test"


class TestCreateReviewFromDiffRequest:
    """Tests for CreateReviewFromDiffRequest schema."""

    def test_valid_request(self):
        """Test valid diff request."""
        request = CreateReviewFromDiffRequest(
            diff_content="## test.py\n```diff\n+print('hi')\n```",
            pr_title="Test PR",
        )
        assert request.pr_title == "Test PR"
        assert request.repo_owner == "local"
        assert request.repo_name == "review"

    def test_custom_repo_info(self):
        """Test custom repository info."""
        request = CreateReviewFromDiffRequest(
            diff_content="diff",
            pr_title="PR",
            repo_owner="myorg",
            repo_name="myrepo",
        )
        assert request.repo_owner == "myorg"
        assert request.repo_name == "myrepo"


class TestEnums:
    """Tests for enum schemas."""

    def test_severity_enum_values(self):
        """Test SeverityEnum values."""
        assert SeverityEnum.CRITICAL.value == "critical"
        assert SeverityEnum.HIGH.value == "high"
        assert SeverityEnum.MEDIUM.value == "medium"
        assert SeverityEnum.LOW.value == "low"

    def test_review_status_enum_values(self):
        """Test ReviewStatusEnum values."""
        assert ReviewStatusEnum.PENDING.value == "pending"
        assert ReviewStatusEnum.PROCESSING.value == "processing"
        assert ReviewStatusEnum.COMPLETED.value == "completed"
        assert ReviewStatusEnum.FAILED.value == "failed"
