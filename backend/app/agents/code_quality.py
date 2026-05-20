"""Code Quality Review Agent with enhanced pattern detection."""
import json
import re
from typing import List, Dict, Optional
from app.agents.base import BaseReviewAgent, ReviewIssue
from app.prompts.templates import CODE_QUALITY_SYSTEM
from app.core.llm import LLMClient
from app.core.rule_engine import rule_engine


class CodeQualityAgent(BaseReviewAgent):
    """Agent for reviewing code quality issues with enhanced detection."""

    name = "Code Quality Agent"
    system_prompt = CODE_QUALITY_SYSTEM

    async def review(self, diff_content: str) -> List[ReviewIssue]:
        """
        Analyze code for quality issues using both rule-based and LLM analysis.
        """
        issues: List[ReviewIssue] = []

        # Rule-based detection for common patterns
        rule_issues = self._detect_patterns(diff_content)
        issues.extend(rule_issues)

        # Use LLM for deeper analysis if available
        if self.llm.use_mock:
            # Enhanced mock analysis
            llm_issues = self._mock_analysis(diff_content)
        else:
            prompt = self._build_prompt(diff_content)
            response = self.llm.chat(
                messages=[{"role": "user", "content": prompt}],
                system_prompt=self.system_prompt,
            )
            llm_issues = self._parse_response(response)

        issues.extend(llm_issues)

        # Remove duplicates
        return self._deduplicate_issues(issues)

    def _detect_patterns(self, diff_content: str) -> List[ReviewIssue]:
        """Detect code quality issues using regex patterns."""
        issues: List[ReviewIssue] = []
        lines = diff_content.split('\n')

        for i, line in enumerate(lines):
            line_num = i + 1

            # Detect bare except
            if re.match(r'\s*except\s*:\s*(?:pass|#|$)', line):
                issues.append(ReviewIssue(
                    file_path=self._extract_file_path(lines, i),
                    line_number=line_num,
                    issue="Bare except clause catches all exceptions including KeyboardInterrupt and SystemExit",
                    why_it_matters="This makes debugging difficult and may hide important errors. Specific exceptions should be caught.",
                    suggested_fix="Catch specific exceptions: except ValueError as e: ... or except (ValueError, TypeError) as e:",
                    severity="high",
                    agent_name="code_quality",
                ))

            # Detect very long lines
            if len(line) > 120 and not line.startswith(' '):
                issues.append(ReviewIssue(
                    file_path=self._extract_file_path(lines, i),
                    line_number=line_num,
                    issue="Line exceeds 120 characters",
                    why_it_matters="Long lines reduce readability and make code harder to review",
                    suggested_fix="Split line or extract to variable/function",
                    severity="low",
                    agent_name="code_quality",
                ))

            # Detect TODO without tracking
            if re.search(r'#\s*(TODO|FIXME|HACK|XXX):?\s*(?!\S+\s+\d{4})', line, re.IGNORECASE):
                issues.append(ReviewIssue(
                    file_path=self._extract_file_path(lines, i),
                    line_number=line_num,
                    issue="TODO/FIXME comment without issue tracker reference",
                    why_it_matters="Untracked TODOs often remain unaddressed indefinitely",
                    suggested_fix="Add issue number or JIRA ticket reference",
                    severity="low",
                    agent_name="code_quality",
                ))

            # Detect swallowed exceptions
            if re.search(r'except.*:\s*pass\s*(?:#|$|\n)', line):
                issues.append(ReviewIssue(
                    file_path=self._extract_file_path(lines, i),
                    line_number=line_num,
                    issue="Exception is silently swallowed with pass",
                    why_it_matters="Silent exception handling can mask bugs and make debugging difficult",
                    suggested_fix="Log the exception or handle it explicitly: except Exception as e: logger.error(e)",
                    severity="medium",
                    agent_name="code_quality",
                ))

        return issues

    def _extract_file_path(self, lines: List[str], current_line: int) -> Optional[str]:
        """Extract file path from context around current line."""
        # Look for file header in previous lines
        for i in range(max(0, current_line - 5), current_line + 1):
            if lines[i].startswith('## '):
                return lines[i].replace('## ', '').split(' ')[0]
        return None

    def _mock_analysis(self, diff_content: str) -> List[ReviewIssue]:
        """Generate realistic mock issues based on code patterns."""
        issues: List[ReviewIssue] = []
        lines = diff_content.split('\n')

        # Check for complex functions
        function_lines = []
        in_function = False
        function_start = 0

        for i, line in enumerate(lines):
            if re.match(r'\s*def\s+\w+', line):
                in_function = True
                function_start = i
                function_lines = [line]
            elif in_function:
                if line and not line[0].isspace() and line.strip():
                    # End of function
                    if len(function_lines) > 30:
                        file_path = self._extract_file_path(lines, function_start)
                        issues.append(ReviewIssue(
                            file_path=file_path,
                            line_number=function_start + 1,
                            issue="Function exceeds 30 lines ({} lines)".format(len(function_lines)),
                            why_it_matters="Long functions are harder to test, understand, and maintain. Consider extracting helper functions.",
                            suggested_fix="Extract related logic into smaller, focused helper functions with single responsibility",
                            severity="medium",
                            agent_name="code_quality",
                        ))
                    in_function = False
                    function_lines = []
                else:
                    function_lines.append(line)

        # Check for nested conditionals
        nesting_level = 0
        max_nesting = 0
        nesting_line = 0
        for i, line in enumerate(lines):
            stripped = line.lstrip()
            current_indent = len(line) - len(stripped)

            if stripped.startswith(('if ', 'elif ', 'for ', 'while ')):
                nesting_level = current_indent // 4 + 1
                if nesting_level > max_nesting:
                    max_nesting = nesting_level
                    nesting_line = i

        if max_nesting >= 4:
            issues.append(ReviewIssue(
                file_path=self._extract_file_path(lines, nesting_line),
                line_number=nesting_line + 1,
                issue="Code block with {} levels of nesting".format(max_nesting),
                why_it_matters="Deep nesting reduces readability and increases cognitive complexity",
                suggested_fix="Use early returns, extract to functions, or refactor with guard clauses",
                severity="medium",
                agent_name="code_quality",
            ))

        return issues

    def _deduplicate_issues(self, issues: List[ReviewIssue]) -> List[ReviewIssue]:
        """Remove duplicate issues based on location and description."""
        seen = set()
        unique = []
        for issue in issues:
            key = (issue.get("file_path"), issue.get("line_number"), issue["issue"][:50])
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
            agent_name="code_quality",
        )


def create_code_quality_agent(llm_client: Optional[LLMClient] = None) -> CodeQualityAgent:
    """Factory function for CodeQualityAgent."""
    return CodeQualityAgent(llm_client)
