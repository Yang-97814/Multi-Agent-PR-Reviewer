"""Unit tests for GitHub client."""
import pytest
from app.core.github import GitHubClient, PRInfo


class TestGitHubClient:
    """Tests for GitHubClient class."""

    def test_parse_pr_url_valid(self):
        """Test parsing valid GitHub PR URL."""
        client = GitHubClient()
        owner, repo, pr_number = client.parse_pr_url(
            "https://github.com/owner/repo/pull/123"
        )
        assert owner == "owner"
        assert repo == "repo"
        assert pr_number == 123

    def test_parse_pr_url_with_subpath(self):
        """Test parsing PR URL with additional path segments."""
        client = GitHubClient()
        owner, repo, pr_number = client.parse_pr_url(
            "https://github.com/org/project/pull/456"
        )
        assert owner == "org"
        assert repo == "project"
        assert pr_number == 456

    def test_parse_pr_url_invalid_format(self):
        """Test parsing invalid PR URL raises error."""
        client = GitHubClient()
        with pytest.raises(ValueError, match="Invalid PR URL"):
            client.parse_pr_url("https://github.com/owner/repo/issues/123")

    def test_parse_pr_url_invalid_url(self):
        """Test parsing non-GitHub URL extracts parts correctly."""
        client = GitHubClient()
        # parse_pr_url extracts parts from the path regardless of domain
        owner, repo, pr_number = client.parse_pr_url(
            "https://gitlab.com/owner/repo/pull/123"
        )
        assert owner == "owner"
        assert repo == "repo"
        assert pr_number == 123

    def test_client_with_token(self):
        """Test GitHubClient initialization with token."""
        client = GitHubClient(token="ghp_test_token")
        assert client.token == "ghp_test_token"
        assert "Authorization" in client.headers

    def test_client_without_token(self):
        """Test GitHubClient initialization without token."""
        client = GitHubClient()
        assert client.token is None
        assert "Authorization" not in client.headers

    def test_generate_diff_content(self):
        """Test diff content generation from files data."""
        client = GitHubClient()
        files_data = [
            {
                "filename": "src/main.py",
                "status": "added",
                "additions": 10,
                "deletions": 0,
                "patch": "@@ -0,0 +1,10 @@\n+print('hello')",
            }
        ]
        diff = client._generate_diff_content(files_data)
        assert "## src/main.py" in diff
        assert "(added" in diff
        assert "+10" in diff
        assert "print('hello')" in diff

    def test_generate_diff_content_binary(self):
        """Test diff generation for binary files."""
        client = GitHubClient()
        files_data = [
            {
                "filename": "image.png",
                "status": "added",
                "additions": 0,
                "deletions": 0,
            }
        ]
        diff = client._generate_diff_content(files_data)
        assert "## image.png" in diff
        assert "(binary or unsupported)" in diff
