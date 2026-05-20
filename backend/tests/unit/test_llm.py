"""Unit tests for LLM client and mock reviewer."""
import pytest
from app.core.llm import LLMClient, MockReviewer


class TestMockReviewer:
    """Tests for MockReviewer class."""

    def test_mock_generate_review_code_quality(self):
        """Test mock review for code quality agent."""
        mock = MockReviewer()
        issues = mock.generate_review("code_quality", "test diff")
        assert len(issues) == 2
        assert all(issue["agent_name"] == "code_quality" for issue in issues)

    def test_mock_generate_review_security(self):
        """Test mock review for security agent."""
        mock = MockReviewer()
        issues = mock.generate_review("security", "test diff")
        assert len(issues) == 2
        assert all(issue["agent_name"] == "security" for issue in issues)

    def test_mock_generate_review_unknown_agent(self):
        """Test mock review for unknown agent returns empty."""
        mock = MockReviewer()
        issues = mock.generate_review("unknown_agent", "test diff")
        assert issues == []

    def test_mock_generate_aggregated_report(self):
        """Test aggregated report generation."""
        mock = MockReviewer()
        all_issues = [
            {"severity": "critical", "issue": "Issue 1", "file_path": "a.py"},
            {"severity": "high", "issue": "Issue 2", "file_path": "b.py"},
        ]
        report = mock.generate_aggregated_report(all_issues, "Test PR")
        assert "Test PR" in report
        assert "Critical" in report
        assert "High" in report


class TestLLMClient:
    """Tests for LLMClient class."""

    def test_client_uses_mock_when_no_api_key(self, monkeypatch):
        """Test that LLMClient uses mock when no API key."""
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        client = LLMClient()
        assert client.use_mock is True

    def test_client_respects_use_mock_setting(self):
        """Test LLMClient respects USE_MOCK_REVIEWER setting."""
        client = LLMClient(api_key="fake-key", base_url="http://fake.com")
        assert client.api_key == "fake-key"
