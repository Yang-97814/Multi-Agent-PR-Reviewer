"""Performance Review Agent with enhanced detection."""
import json
import re
from typing import List, Dict, Optional
from app.agents.base import BaseReviewAgent, ReviewIssue
from app.prompts.templates import PERFORMANCE_SYSTEM
from app.core.llm import LLMClient


class PerformanceAgent(BaseReviewAgent):
    """Agent for identifying performance issues with enhanced detection."""

    name = "Performance Agent"
    system_prompt = PERFORMANCE_SYSTEM

    async def review(self, diff_content: str) -> List[ReviewIssue]:
        """Analyze code for performance problems."""
        issues: List[ReviewIssue] = []

        # Rule-based detection
        rule_issues = self._detect_performance_issues(diff_content)
        issues.extend(rule_issues)

        # LLM-based analysis
        if self.llm.use_mock:
            llm_issues = self._mock_performance_analysis(diff_content)
        else:
            prompt = self._build_prompt(diff_content)
            response = self.llm.chat(
                messages=[{"role": "user", "content": prompt}],
                system_prompt=self.system_prompt,
            )
            llm_issues = self._parse_response(response)

        issues.extend(llm_issues)

        return self._deduplicate_issues(issues)

    def _detect_performance_issues(self, diff_content: str) -> List[ReviewIssue]:
        """Detect performance issues using pattern analysis."""
        issues: List[ReviewIssue] = []
        lines = diff_content.split('\n')

        for i, line in enumerate(lines):
            line_num = i + 1
            content = line.strip()

            # Detect N+1 queries
            if self._is_n_plus_one_pattern(lines, i):
                issues.append(ReviewIssue(
                    file_path=self._extract_file_path(lines, i),
                    line_number=line_num,
                    issue="N+1 query pattern detected - query inside loop",
                    why_it_matters="Executes N+1 database queries instead of 1, causing O(n) database round trips and significant latency",
                    suggested_fix="Use batch query:\n```python\n# Instead of:\nfor user in users:\n    orders = db.query(user_id=user.id)\n\n# Use:\nuser_ids = [u.id for u in users]\norders = db.query(user_id__in=user_ids)\n```",
                    severity="high",
                    agent_name="performance",
                ))

            # Detect inefficient string concatenation
            if self._is_string_concat_in_loop(lines, i):
                issues.append(ReviewIssue(
                    file_path=self._extract_file_path(lines, i),
                    line_number=line_num,
                    issue="Inefficient string concatenation in loop - O(n²) complexity",
                    why_it_matters="String concatenation in loops creates a new string object each iteration, causing quadratic time complexity",
                    suggested_fix="Use list and join:\n```python\n# Instead of:\nresult = ''\nfor item in items:\n    result += item\n\n# Use:\nresult = ''.join(items)\n```",
                    severity="medium",
                    agent_name="performance",
                ))

            # Detect synchronous I/O in async context
            if self._is_sync_io_in_async(lines, i):
                issues.append(ReviewIssue(
                    file_path=self._extract_file_path(lines, i),
                    line_number=line_num,
                    issue="Synchronous blocking I/O in async function",
                    why_it_matters="Blocks the event loop, reducing throughput and causing request queuing",
                    suggested_fix="Use async I/O:\n```python\n# Instead of:\nimport requests\n\n# Use:\nimport httpx\nawait client.get(url)\n```",
                    severity="medium",
                    agent_name="performance",
                ))

            # Detect loading large data without pagination
            if self._is_large_data_load(lines, i):
                issues.append(ReviewIssue(
                    file_path=self._extract_file_path(lines, i),
                    line_number=line_num,
                    issue="Large data loaded without pagination or streaming",
                    why_it_matters="Can cause memory exhaustion and out-of-memory errors with large datasets",
                    suggested_fix="Use pagination or streaming:\n```python\n# Use cursor-based pagination\nfor chunk in query.yield_per(1000):\n    process(chunk)\n```",
                    severity="medium",
                    agent_name="performance",
                ))

        return issues

    def _is_n_plus_one_pattern(self, lines: List[str], idx: int) -> bool:
        """Check if current line is inside a loop with a database query."""
        # Look backwards for a for loop
        for i in range(idx, max(0, idx - 10), -1):
            line = lines[i].strip()
            if line.startswith('for ') and ' in ' in line:
                # Found a loop, check if there's a query in the next few lines
                for j in range(i + 1, min(len(lines), idx + 5)):
                    next_line = lines[j].strip().lower()
                    if any(p in next_line for p in ['query', 'db.', 'find(', 'filter(', 'cursor', 'select ', 'fetch']):
                        return True
        return False

    def _is_string_concat_in_loop(self, lines: List[str], idx: int) -> bool:
        """Check for string concatenation in loop."""
        # Look for += in a loop context
        for i in range(idx, max(0, idx - 10), -1):
            line = lines[i].strip()
            if line.startswith('for ') or line.startswith('while '):
                if '+=' in lines[idx]:
                    return True
        return False

    def _is_sync_io_in_async(self, lines: List[str], idx: int) -> bool:
        """Check for synchronous I/O in async context."""
        for i in range(idx, max(0, idx - 10), -1):
            line = lines[i].strip()
            if 'async def' in line:
                current = lines[idx].strip().lower()
                if any(p in current for p in ['requests.', 'urllib', 'open(', 'read()', 'write(']):
                    return True
        return False

    def _is_large_data_load(self, lines: List[str], idx: int) -> bool:
        """Check for loading large datasets without pagination."""
        current = lines[idx].strip().lower()
        if '.all()' in current or '.fetchall()' in current or '.query(' in current:
            # Check if there's pagination
            for i in range(idx, max(0, idx - 5), -1):
                prev = lines[i].strip().lower()
                if any(p in prev for p in ['limit', 'offset', 'paginate', 'slice']):
                    return False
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

    def _mock_performance_analysis(self, diff_content: str) -> List[ReviewIssue]:
        """Generate mock performance issues based on code patterns."""
        issues: List[ReviewIssue] = []
        diff_lower = diff_content.lower()

        # Check for database queries in loops
        if 'for ' in diff_content and any(p in diff_lower for p in ['query', 'db', 'select']):
            issues.append(ReviewIssue(
                file_path=self._extract_file_path(diff_content.split('\n'), 1),
                line_number=None,
                issue="Potential N+1 query pattern",
                why_it_matters="Database queries inside loops cause multiple round trips",
                suggested_fix="Batch queries using WHERE id IN (...) or use JOIN",
                severity="high",
                agent_name="performance",
            ))

        # Check for missing caching
        if any(p in diff_lower for p in ['api', 'fetch', 'request']) and 'cache' not in diff_lower:
            issues.append(ReviewIssue(
                file_path=self._extract_file_path(diff_content.split('\n'), 1),
                line_number=None,
                issue="External API calls without caching",
                why_it_matters="Repeated API calls add latency and may hit rate limits",
                suggested_fix="Add response caching with TTL: @cache(ttl=300)",
                severity="medium",
                agent_name="performance",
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
            agent_name="performance",
        )

    def _get_mock_issues(self) -> List[ReviewIssue]:
        """Return mock issues for demo/testing."""
        return [
            ReviewIssue(
                file_path="src/queries.py",
                line_number=35,
                issue="N+1 query pattern detected in user processing loop",
                why_it_matters="Makes N database calls instead of 1, causing significant latency",
                suggested_fix="Use batch query with WHERE id IN (...) or eager loading",
                severity="high",
                agent_name="performance",
            ),
            ReviewIssue(
                file_path="src/processor.py",
                line_number=12,
                issue="Loading entire file into memory for processing",
                why_it_matters="May cause memory issues with large files",
                suggested_fix="Use streaming/chunked processing instead",
                severity="medium",
                agent_name="performance",
            ),
        ]


def create_performance_agent(llm_client: Optional[LLMClient] = None) -> PerformanceAgent:
    """Factory function for PerformanceAgent."""
    return PerformanceAgent(llm_client)
