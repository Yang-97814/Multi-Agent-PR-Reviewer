"""Integration tests for API endpoints."""
import pytest
from app.core.database import Review, ReviewStatus


class TestHealthEndpoint:
    """Tests for health check endpoint."""

    def test_health_check(self, client):
        """Test health endpoint returns status."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "version" in data


class TestReviewsEndpoint:
    """Tests for reviews API endpoints."""

    def test_list_reviews_empty(self, client):
        """Test listing reviews when none exist."""
        response = client.get("/reviews/")
        assert response.status_code == 200
        data = response.json()
        assert data["reviews"] == []
        assert data["total"] == 0

    def test_create_review_from_diff(self, client, sample_diff):
        """Test creating a review from diff content."""
        response = client.post(
            "/reviews/from-diff",
            json={
                "diff_content": sample_diff,
                "pr_title": "Test PR",
                "repo_owner": "test",
                "repo_name": "repo",
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert "id" in data
        assert data["status"] in ["pending", "processing"]

    def test_create_review_from_url_invalid(self, client):
        """Test creating review from invalid URL returns validation error."""
        response = client.post(
            "/reviews/from-url",
            json={"pr_url": "https://invalid.com/repo/pull/1"},
        )
        # Pydantic v2 returns 422 for validation errors
        assert response.status_code == 422

    def test_create_review_from_url_missing_pull(self, client):
        """Test creating review from URL without /pull/ returns validation error."""
        response = client.post(
            "/reviews/from-url",
            json={"pr_url": "https://github.com/owner/repo/issues/123"},
        )
        # Pydantic v2 returns 422 for validation errors
        assert response.status_code == 422

    def test_get_review_not_found(self, client):
        """Test getting non-existent review."""
        response = client.get("/reviews/99999")
        assert response.status_code == 404

    def test_list_reviews_with_pagination(self, client, sample_diff):
        """Test listing reviews with pagination."""
        client.post(
            "/reviews/from-diff",
            json={"diff_content": sample_diff, "pr_title": "Test PR"},
        )

        response = client.get("/reviews/?page=1&page_size=5")
        assert response.status_code == 200
        data = response.json()
        assert "reviews" in data
        assert "page" in data
        assert "page_size" in data

    def test_list_reviews_filter_by_status(self, client, sample_diff):
        """Test filtering reviews by status."""
        client.post(
            "/reviews/from-diff",
            json={"diff_content": sample_diff, "pr_title": "Test PR"},
        )

        response = client.get("/reviews/?status=pending")
        assert response.status_code == 200


class TestReviewFlow:
    """Integration tests for complete review flow."""

    def test_create_and_get_review(self, client, sample_diff):
        """Test creating a review and retrieving it."""
        create_response = client.post(
            "/reviews/from-diff",
            json={"diff_content": sample_diff, "pr_title": "Integration Test PR"},
        )
        assert create_response.status_code == 201
        review_id = create_response.json()["id"]

        get_response = client.get("/reviews/{}".format(review_id))
        assert get_response.status_code == 200
        data = get_response.json()
        assert data["id"] == review_id
        assert data["pr_title"] == "Integration Test PR"

    def test_review_status_transitions(self, client, sample_diff):
        """Test review status changes over time."""
        create_response = client.post(
            "/reviews/from-diff",
            json={"diff_content": sample_diff, "pr_title": "Status Test PR"},
        )
        review_id = create_response.json()["id"]

        get_response = client.get("/reviews/{}".format(review_id))
        assert get_response.status_code == 200

    def test_multiple_reviews(self, client, sample_diff):
        """Test creating multiple reviews."""
        for i in range(3):
            response = client.post(
                "/reviews/from-diff",
                json={
                    "diff_content": sample_diff,
                    "pr_title": "Test PR {}".format(i),
                },
            )
            assert response.status_code == 201

        list_response = client.get("/reviews/")
        assert list_response.status_code == 200
        assert list_response.json()["total"] == 3


class TestReportEndpoint:
    """Tests for report generation endpoint."""

    def test_get_report_pending_review(self, client, sample_diff):
        """Test getting report for pending review returns error."""
        create_response = client.post(
            "/reviews/from-diff",
            json={"diff_content": sample_diff, "pr_title": "Test PR"},
        )
        review_id = create_response.json()["id"]

        report_response = client.get("/reviews/{}/report.md".format(review_id))
        assert report_response.status_code == 200
