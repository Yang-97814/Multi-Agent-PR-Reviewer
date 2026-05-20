"""Test Coverage Review Agent with enhanced detection."""
import json
from typing import List, Dict, Optional
from app.agents.base import BaseReviewAgent, ReviewIssue
from app.prompts.templates import TEST_SYSTEM
from app.core.llm import LLMClient


class TestAgent(BaseReviewAgent):
    """Agent for reviewing test coverage with enhanced detection."""

    name = "Test Agent"
    system_prompt = TEST_SYSTEM

    # Common testing patterns that should have corresponding tests
    TESTABLE_PATTERNS = [
        ("def ", "Function"),
        ("class ", "Class"),
        ("async def ", "Async function"),
        ("@app.route", "API endpoint"),
        ("@router", "API endpoint"),
        ("@app.get", "GET endpoint"),
        ("@app.post", "POST endpoint"),
        ("@pytest.fixture", "Test fixture"),
    ]

    async def review(self, diff_content: str) -> List[ReviewIssue]:
        """Analyze code for test coverage gaps."""
        issues: List[ReviewIssue] = []

        # Rule-based detection
        rule_issues = self._detect_test_gaps(diff_content)
        issues.extend(rule_issues)

        # Use LLM for deeper analysis
        if self.llm.use_mock:
            llm_issues = self._mock_test_analysis(diff_content)
        else:
            prompt = self._build_prompt(diff_content)
            response = self.llm.chat(
                messages=[{"role": "user", "content": prompt}],
                system_prompt=self.system_prompt,
            )
            llm_issues = self._parse_response(response)

        issues.extend(llm_issues)

        return self._deduplicate_issues(issues)

    def _detect_test_gaps(self, diff_content: str) -> List[ReviewIssue]:
        """Detect missing test coverage using pattern analysis."""
        issues: List[ReviewIssue] = []
        lines = diff_content.split('\n')

        has_test_file = any("test" in line.lower() for line in lines)
        has_imports = any("import pytest" in line or "from unittest" in line for line in lines)

        # Check for new code that should have tests
        new_functions = []
        new_classes = []
        new_endpoints = []

        for i, line in enumerate(lines):
            if line.strip().startswith('+') and not line.strip().startswith('+++'):
                content = line[1:].strip()

                # Detect new functions
                if content.startswith('def ') or content.startswith('async def '):
                    func_name = content.split('(')[0].replace('async def ', '').replace('def ', '')
                    if not func_name.startswith('_'):  # Skip private functions
                        new_functions.append((func_name, i + 1))

                # Detect new classes
                if content.startswith('class '):
                    class_name = content.split('(')[0].replace('class ', '')
                    if not class_name.startswith('_'):
                        new_classes.append((class_name, i + 1))

                # Detect API endpoints
                if '@' in content and ('route' in content or 'app.' in content):
                    endpoint = content
                    new_endpoints.append((endpoint, i + 1))

        # Check for test coverage
        if new_functions and not has_test_file:
            for func_name, line_num in new_functions[:3]:  # Limit to 3
                issues.append(ReviewIssue(
                    file_path=self._extract_file_path(lines, line_num),
                    line_number=line_num,
                    issue="New function '{}' lacks unit test coverage".format(func_name),
                    why_it_matters="Untested code may contain bugs that go undetected, especially in production",
                    suggested_fix="Add a unit test for {}:\n```python\ndef test_{}():\n    # Arrange\n    ...\n    # Act\n    result = {}(...)\n    # Assert\n    assert result == expected\n```".format(func_name, func_name, func_name),
                    severity="high",
                    agent_name="test",
                ))

        if new_endpoints and not has_imports:
            for endpoint, line_num in new_endpoints[:2]:
                issues.append(ReviewIssue(
                    file_path=self._extract_file_path(lines, line_num),
                    line_number=line_num,
                    issue="New API endpoint lacks integration test",
                    why_it_matters="API endpoints are critical entry points that should be tested for all HTTP methods and error cases",
                    suggested_fix="Add integration tests:\n```python\ndef test_endpoint():\n    response = client.get('/endpoint')\n    assert response.status_code == 200\n```",
                    severity="high",
                    agent_name="test",
                ))

        return issues

    def _extract_file_path(self, lines: List[str], line_num: int) -> Optional[str]:
        """Extract file path from context."""
        for i in range(max(0, line_num - 10), line_num):
            if lines[i].startswith('## '):
                return lines[i].replace('## ', '').split(' ')[0]
            if lines[i].startswith('+++ '):
                return lines[i].replace('+++ b/', '')
        return None

    def _mock_test_analysis(self, diff_content: str) -> List[ReviewIssue]:
        """Generate mock test coverage issues based on code patterns."""
        issues: List[ReviewIssue] = []
        diff_lower = diff_content.lower()

        # Check for business logic without tests
        if any(p in diff_lower for p in ['def ', 'class ']):
            if 'test' not in diff_lower and 'assert' not in diff_lower:
                issues.append(ReviewIssue(
                    file_path=self._extract_file_path(diff_content.split('\n'), 1),
                    line_number=None,
                    issue="Business logic added without corresponding test file",
                    why_it_matters="New functionality without tests increases the risk of bugs reaching production",
                    suggested_fix="Create test file: tests/test_<module>.py with comprehensive test cases",
                    severity="medium",
                    agent_name="test",
                ))

        # Check for authentication without tests
        if any(p in diff_lower for p in ['auth', 'login', 'password', 'token']):
            issues.append(ReviewIssue(
                file_path=self._extract_file_path(diff_content.split('\n'), 1),
                line_number=None,
                issue="Authentication logic detected without security-focused tests",
                why_it_matters="Security-critical code must have tests for valid/invalid credentials, token handling, and edge cases",
                suggested_fix="Add security tests:\n```python\ndef test_login_success():\n    ...\ndef test_login_invalid_credentials():\n    ...\ndef test_token_expiration():\n    ...\n```",
                severity="high",
                agent_name="test",
            ))

        # Check for database operations without tests
        if any(p in diff_lower for p in ['db.', 'query', 'insert', 'update', 'delete']):
            issues.append(ReviewIssue(
                file_path=self._extract_file_path(diff_content.split('\n'), 1),
                line_number=None,
                issue="Database operations lack integration test coverage",
                why_it_matters="Database operations can fail in unexpected ways; tests ensure data integrity and proper error handling",
                suggested_fix="Add database integration tests with fixtures that mock or use a test database",
                severity="high",
                agent_name="test",
            ))

        return issues

    def _deduplicate_issues(self, issues: List[ReviewIssue]) -> List[ReviewIssue]:
        """Remove duplicate issues."""
        seen = set()
        unique = []
        for issue in issues:
            key = (issue.get("file_path"), issue["issue"][:50])
            if key not in seen:
                seen.add(key)
                unique.append(issue)
        return unique

    def _parse_response(self, response: str) -> List[ReviewIssue]:
        """Parse LLM response into ReviewIssue list."""
        try:
            json_str = self._extract_json(response)
            issues = json.loads(json_str)
            return [self._normalize_issue(i) for i in issues]
        except (json.JSONDecodeError, TypeError):
            return []

    def _extract_json(self, text: str) -> str:
        """Extract JSON from potentially wrapped response."""
        text = text.strip()
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        return text.strip()

    def _normalize_issue(self, issue: Dict) -> ReviewIssue:
        """Normalize issue to standard format."""
        return ReviewIssue(
            file_path=issue.get("file_path"),
            line_number=issue.get("line_number"),
            issue=issue.get("issue", ""),
            why_it_matters=issue.get("why_it_matters", ""),
            suggested_fix=issue.get("suggested_fix", ""),
            severity=issue.get("severity", "medium"),
            agent_name="test",
        )

    def _get_mock_issues(self) -> List[ReviewIssue]:
        """Return mock issues for demo/testing."""
        return [
            ReviewIssue(
                file_path="src/api.py",
                line_number=None,
                issue="Missing unit tests for the new /api/users endpoint",
                why_it_matters="Without tests, bugs in user endpoints may go undetected",
                suggested_fix="Add pytest tests covering GET, POST, and error cases",
                severity="high",
                agent_name="test",
            ),
            ReviewIssue(
                file_path="src/auth.py",
                line_number=None,
                issue="Authentication logic not covered by tests",
                why_it_matters="Security-critical code should have comprehensive test coverage",
                suggested_fix="Add tests for valid/invalid credentials, token expiration",
                severity="high",
                agent_name="test",
            ),
        ]


def create_test_agent(llm_client: Optional[LLMClient] = None) -> TestAgent:
    """Factory function for TestAgent."""
    return TestAgent(llm_client)
