"""Aggregator Agent for combining and deduplicating review results."""
import json
from typing import TypedDict, Dict, List, Optional
from app.agents.base import ReviewIssue
from app.prompts.templates import AGGREGATOR_SYSTEM
from app.core.llm import LLMClient


class AggregatedReport(TypedDict):
    """Aggregated review report structure."""
    summary: Dict[str, int]
    issues: List[ReviewIssue]


class AggregatorAgent:
    """Agent for aggregating and deduplicating review results from multiple agents."""

    SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}

    def __init__(self, llm_client: Optional[LLMClient] = None):
        self.llm = llm_client or LLMClient()

    async def aggregate(
        self, issues: List[ReviewIssue], pr_title: str
    ) -> AggregatedReport:
        """Aggregate issues from multiple agents, deduplicate, and sort."""
        if not issues:
            return AggregatedReport(
                summary={"critical": 0, "high": 0, "medium": 0, "low": 0},
                issues=[],
            )

        deduplicated = self._deduplicate(issues)
        sorted_issues = self._sort_by_severity(deduplicated)
        summary = self._generate_summary(sorted_issues)

        return AggregatedReport(summary=summary, issues=sorted_issues)

    def _deduplicate(self, issues: List[ReviewIssue]) -> List[ReviewIssue]:
        """Remove duplicate issues based on file_path and similar issue text."""
        seen: Dict[str, ReviewIssue] = {}

        for issue in issues:
            key = self._generate_dedup_key(issue)
            if key not in seen:
                seen[key] = issue

        return list(seen.values())

    def _generate_dedup_key(self, issue: ReviewIssue) -> str:
        """Generate a deduplication key for an issue."""
        file_path = issue.get("file_path") or "unknown"
        line = issue.get("line_number") or 0
        normalized_issue = self._normalize_text(issue.get("issue", ""))
        return "{}:{}:{}".format(file_path, line, normalized_issue[:50])

    def _normalize_text(self, text: str) -> str:
        """Normalize text for comparison."""
        return " ".join(text.lower().split())

    def _sort_by_severity(self, issues: List[ReviewIssue]) -> List[ReviewIssue]:
        """Sort issues by severity: critical > high > medium > low."""
        return sorted(
            issues,
            key=lambda x: (
                self.SEVERITY_ORDER.get(x.get("severity", "low"), 3),
                x.get("file_path") or "",
                x.get("line_number") or 0,
            ),
        )

    def _generate_summary(self, issues: List[ReviewIssue]) -> Dict[str, int]:
        """Generate summary counts by severity."""
        summary = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for issue in issues:
            severity = issue.get("severity", "low").lower()
            if severity in summary:
                summary[severity] += 1
        return summary

    async def generate_markdown_report(
        self, report: AggregatedReport, pr_title: str, pr_url: str
    ) -> str:
        """Generate a formatted Markdown review report."""
        lines = [
            "# Code Review Report: {}".format(pr_title),
            "",
            "**PR**: {}".format(pr_url),
            "",
            "## Summary",
            "",
            "| Severity | Count |",
            "|---------|-------|",
        ]

        for severity, count in report["summary"].items():
            emoji_map = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}
            emoji = emoji_map.get(severity, "")
            lines.append("| {} {} | {} |".format(emoji, severity.upper(), count))

        if report["issues"]:
            lines.extend(["", "## Detailed Issues", ""])

            current_severity = None
            for issue in report["issues"]:
                sev = issue.get("severity", "low")
                if sev != current_severity:
                    lines.append("### {} Severity".format(sev.upper()))
                    lines.append("")
                    current_severity = sev

                location = issue.get("file_path", "Unknown")
                if issue.get("line_number"):
                    location = "{}:{}".format(location, issue["line_number"])

                lines.append("#### `{}`".format(location))
                lines.append("")
                lines.append("**Issue**: {}".format(issue.get("issue", "")))
                lines.append("")
                lines.append("**Why it matters**: {}".format(issue.get("why_it_matters", "N/A")))
                lines.append("")
                lines.append("**Suggested fix**: {}".format(issue.get("suggested_fix", "N/A")))
                lines.append("")
                lines.append("*Reported by: {}*".format(issue.get("agent_name", "unknown")))
                lines.append("")
                lines.append("---")
                lines.append("")
        else:
            lines.extend(["", "✅ No issues found!", ""])

        lines.append("*Report generated by Multi-Agent PR Reviewer*")
        return "\n".join(lines)

    def generate_github_comment_format(self, report: AggregatedReport) -> str:
        """Generate GitHub-compatible review comment format."""
        lines = ["## 🔍 Code Review Report\n"]

        for severity in ["critical", "high", "medium", "low"]:
            sev_issues = [i for i in report["issues"] if i.get("severity") == severity]
            if sev_issues:
                emoji_map = {"critical": "🚨", "high": "⚠️", "medium": "📝", "low": "💡"}
                emoji = emoji_map.get(severity, "")
                lines.append("### {} {} ({})\n".format(emoji, severity.upper(), len(sev_issues)))

                for issue in sev_issues:
                    location = issue.get("file_path", "Unknown")
                    if issue.get("line_number"):
                        location = "{}:{}".format(location, issue["line_number"])

                    lines.append("**{}**".format(location))
                    lines.append("- {}".format(issue.get("issue", "")))
                    lines.append("  - *Why*: {}".format(issue.get("why_it_matters", "N/A")))
                    lines.append("  - *Fix*: {}".format(issue.get("suggested_fix", "N/A")))
                    lines.append("")

        if not report["issues"]:
            lines.append("✅ Looking good! No issues found.\n")

        return "\n".join(lines)


def create_aggregator_agent(llm_client: Optional[LLMClient] = None) -> AggregatorAgent:
    """Factory function for AggregatorAgent."""
    return AggregatorAgent(llm_client)
