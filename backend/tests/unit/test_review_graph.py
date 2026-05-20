"""Unit tests for review graph."""
import pytest
from app.agents.review_graph import ReviewGraph
from app.core.llm import LLMClient


class TestReviewGraph:
    """Tests for ReviewGraph."""

    def test_get_agent_names(self):
        """Test graph returns all agent names."""
        graph = ReviewGraph()
        names = graph.get_agent_names()
        assert "code_quality" in names
        assert "security" in names
        assert "test" in names
        assert "performance" in names
        assert "documentation" in names
        assert len(names) == 5

    @pytest.mark.asyncio
    async def test_run_returns_report(self):
        """Test graph run returns a valid report."""
        graph = ReviewGraph()
        diff = "## test.py\n```diff\n+print('hello')\n```"
        report = await graph.run(diff, "Test PR", "https://github.com/test")

        assert "summary" in report
        assert "issues" in report
        assert "critical" in report["summary"]
        assert "high" in report["summary"]
        assert "medium" in report["summary"]
        assert "low" in report["summary"]

    @pytest.mark.asyncio
    async def test_run_handles_mock_issues(self):
        """Test graph collects issues from all agents."""
        graph = ReviewGraph()
        diff = "## test.py\n```diff\n+password = 'hardcoded_secret'\n```"
        report = await graph.run(diff, "Test PR", "https://github.com/test")

        # Graph should return valid report structure
        assert "summary" in report
        assert "issues" in report
