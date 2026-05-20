"""Unit tests for aggregator agent."""
import pytest
from app.agents.aggregator import AggregatorAgent, AggregatedReport
from app.agents.base import ReviewIssue
from app.core.llm import LLMClient


class TestAggregatorAgent:
    """Tests for AggregatorAgent."""

    @pytest.mark.asyncio
    async def test_aggregate_empty_issues(self):
        """Test aggregation with no issues."""
        agent = AggregatorAgent()
        result = await agent.aggregate([], "Test PR")
        assert result["summary"]["critical"] == 0
        assert result["issues"] == []

    @pytest.mark.asyncio
    async def test_aggregate_deduplicates_issues(self):
        """Test that duplicate issues are removed."""
        agent = AggregatorAgent()
        issues = [
            ReviewIssue(
                file_path="a.py",
                line_number=10,
                issue="Same issue",
                why_it_matters="Test",
                suggested_fix="Fix it",
                severity="high",
                agent_name="test",
            ),
            ReviewIssue(
                file_path="a.py",
                line_number=10,
                issue="Same issue",
                why_it_matters="Test",
                suggested_fix="Fix it",
                severity="high",
                agent_name="test",
            ),
        ]
        result = await agent.aggregate(issues, "Test PR")
        assert len(result["issues"]) == 1

    @pytest.mark.asyncio
    async def test_aggregate_sorts_by_severity(self):
        """Test issues are sorted by severity."""
        agent = AggregatorAgent()
        issues = [
            ReviewIssue(
                file_path="a.py",
                line_number=10,
                issue="Low issue",
                why_it_matters="Test",
                suggested_fix="Fix",
                severity="low",
                agent_name="test",
            ),
            ReviewIssue(
                file_path="b.py",
                line_number=20,
                issue="Critical issue",
                why_it_matters="Test",
                suggested_fix="Fix",
                severity="critical",
                agent_name="test",
            ),
            ReviewIssue(
                file_path="c.py",
                line_number=30,
                issue="High issue",
                why_it_matters="Test",
                suggested_fix="Fix",
                severity="high",
                agent_name="test",
            ),
        ]
        result = await agent.aggregate(issues, "Test PR")
        severities = [i["severity"] for i in result["issues"]]
        assert severities == ["critical", "high", "low"]

    def test_generate_summary(self):
        """Test summary generation."""
        agent = AggregatorAgent()
        issues = [
            ReviewIssue(
                file_path="a.py",
                line_number=1,
                issue="Issue 1",
                why_it_matters="Test",
                suggested_fix="Fix",
                severity="critical",
                agent_name="test",
            ),
            ReviewIssue(
                file_path="b.py",
                line_number=2,
                issue="Issue 2",
                why_it_matters="Test",
                suggested_fix="Fix",
                severity="high",
                agent_name="test",
            ),
            ReviewIssue(
                file_path="c.py",
                line_number=3,
                issue="Issue 3",
                why_it_matters="Test",
                suggested_fix="Fix",
                severity="medium",
                agent_name="test",
            ),
        ]
        summary = agent._generate_summary(issues)
        assert summary["critical"] == 1
        assert summary["high"] == 1
        assert summary["medium"] == 1
        assert summary["low"] == 0

    @pytest.mark.asyncio
    async def test_generate_markdown_report(self):
        """Test Markdown report generation."""
        agent = AggregatorAgent()
        report = AggregatedReport(
            summary={"critical": 1, "high": 1, "medium": 0, "low": 0},
            issues=[
                ReviewIssue(
                    file_path="test.py",
                    line_number=42,
                    issue="Test issue",
                    why_it_matters="Test matters",
                    suggested_fix="Fix it",
                    severity="critical",
                    agent_name="security",
                )
            ],
        )
        md = await agent.generate_markdown_report(report, "Test PR", "https://github.com/test")
        assert "Test PR" in md
        assert "CRITICAL" in md
        assert "test.py" in md
        assert "42" in md

    def test_generate_github_comment_format(self):
        """Test GitHub comment format generation."""
        agent = AggregatorAgent()
        report = AggregatedReport(
            summary={"critical": 1, "high": 0, "medium": 0, "low": 0},
            issues=[
                ReviewIssue(
                    file_path="test.py",
                    line_number=10,
                    issue="Test",
                    why_it_matters="Why",
                    suggested_fix="Fix",
                    severity="critical",
                    agent_name="security",
                )
            ],
        )
        comment = agent.generate_github_comment_format(report)
        assert "🚨" in comment or "CRITICAL" in comment
        assert "test.py" in comment
