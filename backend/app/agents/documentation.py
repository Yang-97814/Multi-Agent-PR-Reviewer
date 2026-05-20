"""Documentation Review Agent with enhanced detection."""
import json
import re
from typing import List, Dict, Optional
from app.agents.base import BaseReviewAgent, ReviewIssue
from app.prompts.templates import DOCUMENTATION_SYSTEM
from app.core.llm import LLMClient


class DocumentationAgent(BaseReviewAgent):
    """Agent for reviewing documentation completeness with enhanced detection."""

    name = "Documentation Agent"
    system_prompt = DOCUMENTATION_SYSTEM

    async def review(self, diff_content: str) -> List[ReviewIssue]:
        """Analyze code for documentation gaps."""
        issues: List[ReviewIssue] = []

        # Rule-based detection
        rule_issues = self._detect_doc_gaps(diff_content)
        issues.extend(rule_issues)

        # LLM-based analysis
        if self.llm.use_mock:
            llm_issues = self._mock_doc_analysis(diff_content)
        else:
            prompt = self._build_prompt(diff_content)
            response = self.llm.chat(
                messages=[{"role": "user", "content": prompt}],
                system_prompt=self.system_prompt,
            )
            llm_issues = self._parse_response(response)

        issues.extend(llm_issues)

        return self._deduplicate_issues(issues)

    def _detect_doc_gaps(self, diff_content: str) -> List[ReviewIssue]:
        """Detect documentation gaps using pattern analysis."""
        issues: List[ReviewIssue] = []
        lines = diff_content.split('\n')

        i = 0
        while i < len(lines):
            line = lines[i].strip()

            # Skip diff markers
            if line.startswith('---') or line.startswith('+++') or line.startswith('@@'):
                i += 1
                continue

            # Only process added lines
            if line.startswith('+') and not line.startswith('+++'):
                content = line[1:].strip()

                # Check for function/class without docstring
                if content.startswith('def ') or content.startswith('async def '):
                    func_name = content.split('(')[0].replace('async def ', '').replace('def ', '')
                    if not func_name.startswith('_'):  # Skip private functions
                        # Look for docstring in next few lines
                        has_docstring = False
                        for j in range(i + 1, min(len(lines), i + 5)):
                            if '"""' in lines[j] or "'''" in lines[j]:
                                has_docstring = True
                                break

                        if not has_docstring:
                            issues.append(ReviewIssue(
                                file_path=self._extract_file_path(lines, i),
                                line_number=i + 1,
                                issue="Function '{}' lacks docstring".format(func_name),
                                why_it_matters="Public functions should be documented so other developers understand their purpose, parameters, and return values",
                                suggested_fix=self._generate_docstring_template(func_name, "function"),
                                severity="low",
                                agent_name="documentation",
                            ))

                # Check for class without docstring
                if content.startswith('class '):
                    class_name = content.split('(')[0].replace('class ', '')
                    if not class_name.startswith('_'):
                        has_docstring = False
                        for j in range(i + 1, min(len(lines), i + 5)):
                            if '"""' in lines[j] or "'''" in lines[j]:
                                has_docstring = True
                                break

                        if not has_docstring:
                            issues.append(ReviewIssue(
                                file_path=self._extract_file_path(lines, i),
                                line_number=i + 1,
                                issue="Class '{}' lacks docstring".format(class_name),
                                why_it_matters="Classes should be documented to explain their responsibility and public interface",
                                suggested_fix=self._generate_docstring_template(class_name, "class"),
                                severity="low",
                                agent_name="documentation",
                            ))

                # Check for API endpoints
                if '@' in content and any(p in content for p in ['route', 'get', 'post', 'put', 'delete', 'app.']):
                    if not self._has_endpoint_docstring(lines, i):
                        issues.append(ReviewIssue(
                            file_path=self._extract_file_path(lines, i),
                            line_number=i + 1,
                            issue="API endpoint lacks documentation",
                            why_it_matters="API endpoints should be documented with request/response schemas and examples",
                            suggested_fix=self._generate_docstring_template("endpoint", "endpoint"),
                            severity="medium",
                            agent_name="documentation",
                        ))

            i += 1

        return issues

    def _has_endpoint_docstring(self, lines: List[str], idx: int) -> bool:
        """Check if endpoint has docstring."""
        # Look backwards for decorator
        for i in range(idx, max(0, idx - 3), -1):
            if lines[i].strip().startswith('@'):
                # Check next line for docstring
                for j in range(i + 1, min(len(lines), i + 5)):
                    if lines[j].strip().startswith('def '):
                        break
                    if '"""' in lines[j] or "'''" in lines[j]:
                        return True
        return False

    def _extract_file_path(self, lines: List[str], idx: int) -> Optional[str]:
        """Extract file path from context."""
        for i in range(max(0, idx - 10), idx):
            if lines[i].startswith('## '):
                return lines[i].replace('## ', '').split(' ')[0]
            if lines[i].startswith('+++ '):
                return lines[i].replace('+++ b/', '')
        return None

    def _generate_docstring_template(self, name: str, doc_type: str) -> str:
        """Generate a docstring template based on type."""
        templates = {
            "function": '''"""Brief description of {name}.

Args:
    param1: Description of param1
    param2: Description of param2

Returns:
    Description of return value

Raises:
    ExceptionType: When this exception is raised
"""'''.format(name=name),

            "class": '''"""Brief description of {name}.

Attributes:
    attr1: Description of attr1
    attr2: Description of attr2

Example:
    >>> example usage
"""'''.format(name=name),

            "endpoint": '''"""Brief description of this endpoint.

Args:
    Request body or parameters

Returns:
    Success response schema

Raises:
    400: Bad Request description
    401: Unauthorized description

Example:
    Request: ...
    Response: ...
"""'''
        }
        return templates.get(doc_type, templates["function"])

    def _mock_doc_analysis(self, diff_content: str) -> List[ReviewIssue]:
        """Generate mock documentation issues based on code patterns."""
        issues: List[ReviewIssue] = []
        diff_lower = diff_content.lower()

        # Check for complex functions without comments
        if any(p in diff_lower for p in ['def ', 'class ']):
            issues.append(ReviewIssue(
                file_path=self._extract_file_path(diff_content.split('\n'), 1),
                line_number=None,
                issue="New public API lacks documentation",
                why_it_matters="Undocumented APIs make it harder for other developers to integrate",
                suggested_fix="Add docstrings with parameters, return types, and examples",
                severity="low",
                agent_name="documentation",
            ))

        # Check for complex algorithms
        if any(p in diff_lower for p in ['algorithm', 'sort', 'search', 'parse']):
            issues.append(ReviewIssue(
                file_path=self._extract_file_path(diff_content.split('\n'), 1),
                line_number=None,
                issue="Complex algorithm lacks inline documentation",
                why_it_matters="Complex logic should be documented to explain the algorithm and time/space complexity",
                suggested_fix="Add inline comments explaining the algorithm steps and complexity",
                severity="low",
                agent_name="documentation",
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
            severity=issue.get("severity", "low"),
            agent_name="documentation",
        )

    def _get_mock_issues(self) -> List[ReviewIssue]:
        """Return mock issues for demo/testing."""
        return [
            ReviewIssue(
                file_path="src/api.py",
                line_number=None,
                issue="Missing module-level docstring",
                why_it_matters="Other developers won't understand the API module's purpose",
                suggested_fix="Add a docstring describing the module's responsibilities",
                severity="low",
                agent_name="documentation",
            ),
            ReviewIssue(
                file_path="src/processor.py",
                line_number=1,
                issue="New public function 'process_large_file' lacks docstring",
                why_it_matters="Users of this function won't know its parameters or return value",
                suggested_fix="Add Google-style docstring with Args and Returns sections",
                severity="low",
                agent_name="documentation",
            ),
        ]


def create_documentation_agent(llm_client: Optional[LLMClient] = None) -> DocumentationAgent:
    """Factory function for DocumentationAgent."""
    return DocumentationAgent(llm_client)
