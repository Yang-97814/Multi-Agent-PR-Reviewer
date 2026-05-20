"""LLM client with OpenAI-compatible API support."""
import json
from typing import Generator, Any, Optional, List, Dict
import httpx

from app.core.config import get_settings


class MockReviewer:
    """Mock reviewer for testing without LLM API."""

    AGENTS = {
        "code_quality": {
            "name": "Code Quality Agent",
            "issues": [
                {
                    "file_path": "src/app.py",
                    "line_number": 42,
                    "issue": "Function 'process_data' has cognitive complexity of 15",
                    "why_it_matters": "High complexity makes code harder to maintain and test",
                    "suggested_fix": "Extract helper functions to reduce complexity below 10",
                    "severity": "medium",
                    "agent_name": "code_quality",
                },
                {
                    "file_path": "src/utils.py",
                    "line_number": 15,
                    "issue": "Inconsistent naming: 'getUserData' vs 'get_user_data'",
                    "why_it_matters": "Mixed naming conventions reduce code readability",
                    "suggested_fix": "Use snake_case consistently across the codebase",
                    "severity": "low",
                    "agent_name": "code_quality",
                },
            ],
        },
        "security": {
            "name": "Security Agent",
            "issues": [
                {
                    "file_path": "src/auth.py",
                    "line_number": 23,
                    "issue": "Hardcoded API key detected in source code",
                    "why_it_matters": "Exposing secrets in code can lead to unauthorized access",
                    "suggested_fix": "Use environment variables or a secrets manager",
                    "severity": "critical",
                    "agent_name": "security",
                },
                {
                    "file_path": "src/db.py",
                    "line_number": 8,
                    "issue": "SQL query uses string formatting, vulnerable to SQL injection",
                    "why_it_matters": "User input could manipulate database queries",
                    "suggested_fix": "Use parameterized queries instead",
                    "severity": "critical",
                    "agent_name": "security",
                },
            ],
        },
        "test": {
            "name": "Test Agent",
            "issues": [
                {
                    "file_path": "src/api.py",
                    "line_number": None,
                    "issue": "Missing unit tests for the authentication module",
                    "why_it_matters": "Authentication bugs could expose security vulnerabilities",
                    "suggested_fix": "Add comprehensive tests covering valid/invalid credentials",
                    "severity": "high",
                    "agent_name": "test",
                },
            ],
        },
        "performance": {
            "name": "Performance Agent",
            "issues": [
                {
                    "file_path": "src/queries.py",
                    "line_number": 35,
                    "issue": "Potential N+1 query: fetching users in a loop",
                    "why_it_matters": "Each iteration makes a separate database query, causing latency",
                    "suggested_fix": "Use batch query or eager loading with JOINs",
                    "severity": "high",
                    "agent_name": "performance",
                },
            ],
        },
        "documentation": {
            "name": "Documentation Agent",
            "issues": [
                {
                    "file_path": "src/api.py",
                    "line_number": 1,
                    "issue": "Missing module-level docstring",
                    "why_it_matters": "Other developers won't understand the module's purpose",
                    "suggested_fix": "Add a docstring describing the module's responsibilities",
                    "severity": "low",
                    "agent_name": "documentation",
                },
            ],
        },
    }

    def generate_review(self, agent_type: str, diff_content: str) -> List[dict]:
        """Generate mock review issues for an agent."""
        return self.AGENTS.get(agent_type, {}).get("issues", [])

    def generate_aggregated_report(
        self, all_issues: List[dict], pr_title: str
    ) -> str:
        """Generate mock aggregated report."""
        severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for issue in all_issues:
            sev = issue.get("severity", "low").lower()
            if sev in severity_counts:
                severity_counts[sev] += 1

        report_lines = [
            "# Code Review Report: {}".format(pr_title),
            "",
            "## Summary",
            "",
            "| Severity | Count |",
            "|----------|-------|",
            "| Critical | {} |".format(severity_counts['critical']),
            "| High | {} |".format(severity_counts['high']),
            "| Medium | {} |".format(severity_counts['medium']),
            "| Low | {} |".format(severity_counts['low']),
            "",
            "## Detailed Issues",
            "",
        ]

        for issue in all_issues:
            location = issue.get('file_path', 'Unknown')
            line_num = issue.get('line_number')
            if line_num:
                location += " Line {}".format(line_num)

            issue_text = issue.get('issue', '')
            issue_lines = [
                "### {}".format(location),
                "",
                "- **Severity**: {}".format(issue.get('severity', 'unknown').upper()),
                "- **Agent**: {}".format(issue.get('agent_name', 'unknown')),
                "- **Issue**: {}".format(issue.get('issue', '')),
                "",
                "**Why it matters**: {}".format(issue.get('why_it_matters', 'N/A')),
                "",
                "**Suggested fix**: {}".format(issue.get('suggested_fix', 'N/A')),
                "",
                "---",
                "",
            ]
            report_lines.extend(issue_lines)

        return "\n".join(report_lines)


class LLMClient:
    """OpenAI-compatible LLM client."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None
    ):
        settings = get_settings()
        self.api_key = api_key or settings.OPENAI_API_KEY
        self.base_url = base_url or settings.OPENAI_BASE_URL
        self.model = model or settings.OPENAI_MODEL
        self.use_mock = not self.api_key or settings.USE_MOCK_REVIEWER

        if self.use_mock:
            self.mock = MockReviewer()

    def chat(
        self, messages: List[Dict], system_prompt: Optional[str] = None
    ) -> str:
        """Send chat request to LLM."""
        if self.use_mock:
            return "Mock response"

        full_messages = []
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        full_messages.extend(messages)

        response = httpx.post(
            "{}/chat/completions".format(self.base_url),
            headers={
                "Authorization": "Bearer {}".format(self.api_key),
                "Content-Type": "application/json",
            },
            json={
                "model": self.model,
                "messages": full_messages,
            },
            timeout=get_settings().LLM_TIMEOUT,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]

    def chat_stream(
        self, messages: List[Dict], system_prompt: Optional[str] = None
    ) -> Generator[str, None, None]:
        """Stream chat response from LLM."""
        if self.use_mock:
            yield "Mock response"
            return

        full_messages = []
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        full_messages.extend(messages)

        with httpx.stream(
            "POST",
            "{}/chat/completions".format(self.base_url),
            headers={
                "Authorization": "Bearer {}".format(self.api_key),
                "Content-Type": "application/json",
            },
            json={
                "model": self.model,
                "messages": full_messages,
                "stream": True,
            },
            timeout=get_settings().LLM_TIMEOUT,
        ) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if line.startswith("data: "):
                    data = line[6:]
                    if data == "[DONE]":
                        break
                    content = json.loads(data)["choices"][0]["delta"].get("content", "")
                    if content:
                        yield content
