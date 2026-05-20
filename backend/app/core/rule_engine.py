"""Rule engine for pattern-based code analysis."""
import re
from typing import List, Dict, Optional, Callable
from dataclasses import dataclass
from enum import Enum


class SeverityLevel(Enum):
    """Severity levels for detected issues."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class Rule:
    """A detection rule for code analysis."""
    id: str
    name: str
    description: str
    patterns: List[str]
    severity: SeverityLevel
    agent: str
    fix_suggestion: str
    cwe_id: Optional[str] = None
    owasp_category: Optional[str] = None
    skip_comments: bool = True


class RuleEngine:
    """
    Rule-based detection engine for common vulnerabilities and code issues.

    This provides immediate pattern-based detection even without LLM,
    making the mock mode actually useful for testing.
    """

    SECURITY_RULES = [
        Rule(
            id="SEC-001",
            name="Hardcoded API Key",
            description="Potential API key or secret detected in source code",
            patterns=[
                r'(?i)(api[_-]?key|apikey|secret[_-]?key)\s*=\s*["\'][a-zA-Z0-9_-]{16,}["\']',
                r'ghp_[a-zA-Z0-9]{36}',
                r'sk-[a-zA-Z0-9]{48}',
                r'AKIA[0-9A-Z]{16}',
                r'["\'][a-zA-Z0-9]{32}["\'].*(?:password|secret|key|token)',
                r'bearer\s+[a-zA-Z0-9_-]{20,}',
            ],
            severity=SeverityLevel.CRITICAL,
            agent="security",
            fix_suggestion="Use environment variables: os.environ.get('API_KEY') or a secrets manager",
            cwe_id="CWE-798",
            owasp_category="A02:2021",
        ),
        Rule(
            id="SEC-002",
            name="SQL Injection Vulnerability",
            description="SQL query built with string concatenation, vulnerable to injection",
            patterns=[
                r'["\']\s*SELECT.*\{.*\}.*["\']',
                r'["\']\s*SELECT.*%s.*["\']',
                r'f["\']\s*SELECT.*FROM.*{',
                r'\.format\([^)]*\).*SELECT',
                r'cursor\.execute\s*\(\s*["\'].*\%',
                r'execute\s*\(\s*f["\']',
            ],
            severity=SeverityLevel.CRITICAL,
            agent="security",
            fix_suggestion="Use parameterized queries: cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))",
            cwe_id="CWE-89",
            owasp_category="A03:2021",
        ),
        Rule(
            id="SEC-003",
            name="Command Injection Risk",
            description="User input used in shell command without sanitization",
            patterns=[
                r'subprocess\.(run|call|check_output|Popen)\s*\([^)]*shell\s*=\s*True',
                r'os\.system\s*\(',
                r'os\.popen\s*\(',
                r'\.read\(\)\.decode\(\).*shell',
                r'shell\s*=\s*True[^)]*(?:input|request|user|param)',
            ],
            severity=SeverityLevel.CRITICAL,
            agent="security",
            fix_suggestion="Use subprocess with argument list: subprocess.run(['cmd', arg], shell=False)",
            cwe_id="CWE-78",
            owasp_category="A03:2021",
        ),
        Rule(
            id="SEC-004",
            name="Path Traversal Vulnerability",
            description="File path constructed from user input without validation",
            patterns=[
                r'open\s*\([^)]*\+\s*request\.',
                r'open\s*\([^)]*path\.join.*request\.',
                r'os\.path\.join\s*\([^)]*input',
                r'os\.open\s*\([^)]*input',
                r'Path\s*\([^)]*request\.[a-z_]+',
            ],
            severity=SeverityLevel.HIGH,
            agent="security",
            fix_suggestion="Validate and sanitize path input: os.path.abspath(path).startswith(base_dir)",
            cwe_id="CWE-22",
            owasp_category="A01:2021",
        ),
        Rule(
            id="SEC-005",
            name="Dangerous Deserialization",
            description="Use of unsafe deserialization which can lead to RCE",
            patterns=[
                r'pickle\.loads?\s*\(',
                r'yaml\.load\s*\([^)]*(?<!Loader=yaml\.SafeLoader)(?<!Loader=yaml\.CLoader\)',
                r'marshal\.loads\s*\(',
                r'unserialize\s*\(',
                r'ObjectInputStream.*readObject',
            ],
            severity=SeverityLevel.CRITICAL,
            agent="security",
            fix_suggestion="Use json.loads() for data or validate input with known types",
            cwe_id="CWE-502",
            owasp_category="A08:2021",
        ),
        Rule(
            id="SEC-006",
            name="Eval/Exec Usage",
            description="Use of eval() or exec() with potentially dynamic input",
            patterns=[
                r'\beval\s*\([^)]*(?:request|input|user|param|body|data)',
                r'\bexec\s*\([^)]*(?:request|input|user|param|body|data)',
                r'compile\s*\([^)]*eval\s*\(',
            ],
            severity=SeverityLevel.HIGH,
            agent="security",
            fix_suggestion="Avoid eval/exec. Use ast.literal_eval() for safe evaluation of literals",
            cwe_id="CWE-95",
            owasp_category="A03:2021",
        ),
        Rule(
            id="SEC-007",
            name="Weak Cryptographic Hash",
            description="Use of MD5 or SHA1 for security purposes",
            patterns=[
                r'hashlib\.md5\s*\(',
                r'hashlib\.sha1\s*\(',
                r'hashlib\.sha256\s*\([^)]*(?!.*\.encode)',
                r'MD5\s*\(',
                r'SHA1\s*\(',
            ],
            severity=SeverityLevel.HIGH,
            agent="security",
            fix_suggestion="Use hashlib.sha256() or hashlib.sha3_256() with proper encoding",
            cwe_id="CWE-327",
            owasp_category="A02:2021",
        ),
        Rule(
            id="SEC-008",
            name="Debug Mode in Production",
            description="DEBUG=True or debug mode enabled",
            patterns=[
                r'DEBUG\s*=\s*True',
                r'debug\s*=\s*True',
                r'app\.run\s*\([^)]*debug\s*=\s*True',
            ],
            severity=SeverityLevel.MEDIUM,
            agent="security",
            fix_suggestion="Ensure DEBUG=False in production. Use environment variable: DEBUG=os.getenv('DEBUG', 'False')",
            cwe_id="CWE-489",
        ),
    ]

    CODE_QUALITY_RULES = [
        Rule(
            id="CQ-001",
            name="Long Function",
            description="Function exceeds recommended length (50+ lines)",
            patterns=[
                r'def\s+\w+\s*\([^)]*\)\s*:\s*\n(?:[^\n]*\n){50,}',
            ],
            severity=SeverityLevel.MEDIUM,
            agent="code_quality",
            fix_suggestion="Extract smaller functions with single responsibility. Aim for < 50 lines per function",
        ),
        Rule(
            id="CQ-002",
            name="Nested Deep Blocks",
            description="Code has deeply nested blocks (5+ levels)",
            patterns=[
                r'((?:if|elif|for|while|with|try|except)\s*[:\(].*\n){5,}',
            ],
            severity=SeverityLevel.MEDIUM,
            agent="code_quality",
            fix_suggestion="Reduce nesting by extracting functions or using early returns",
        ),
        Rule(
            id="CQ-003",
            name="Bare Except Clause",
            description="Use of bare except clause that catches all exceptions",
            patterns=[
                r'except\s*:\s*\n\s*(?:pass|return|raise)',
                r'except\s*:\s*\n\s*(?:[a-z]+\s*=\s*)?None',
            ],
            severity=SeverityLevel.HIGH,
            agent="code_quality",
            fix_suggestion="Catch specific exceptions: except ValueError as e: ...",
        ),
        Rule(
            id="CQ-004",
            name="Dead Code",
            description="Potential unreachable or dead code detected",
            patterns=[
                r'raise\s+NotImplementedError\s*\(\s*["\']',
                r'pass\s*#\s*(?:TODO|FIXME|XXX|HACK)',
                r'if\s+False\s*:',
                r'return\s+None\s*#.*unreachable',
            ],
            severity=SeverityLevel.LOW,
            agent="code_quality",
            fix_suggestion="Remove dead code or implement the TODO/FIXME items",
        ),
        Rule(
            id="CQ-005",
            name="Missing Error Handling",
            description="Operation without proper error handling",
            patterns=[
                r'requests\.(get|post|put|delete)\s*\([^)]*\)(?!\s*\.raise_for_status)',
                r'db\.(execute|commit|query)\s*\([^)]*\)(?!\s*except)',
            ],
            severity=SeverityLevel.HIGH,
            agent="code_quality",
            fix_suggestion="Add try-except blocks and error handling. Call .raise_for_status() for HTTP",
        ),
    ]

    PERFORMANCE_RULES = [
        Rule(
            id="PERF-001",
            name="N+1 Query Pattern",
            description="Database queries inside a loop, causing N+1 problem",
            patterns=[
                r'for\s+\w+\s+in\s+\w+:\s*\n\s*(?:[^#\n]*db|query|find|filter|select).*\n',
                r'for\s+\w+\s+in\s+\w+:\s*\n\s*.*cursor\.execute',
            ],
            severity=SeverityLevel.HIGH,
            agent="performance",
            fix_suggestion="Use batch queries or eager loading: query.filter(id.in_([item.id for item in items]))",
        ),
        Rule(
            id="PERF-002",
            name="Full Table Scan",
            description="Query without index usage, potential full table scan",
            patterns=[
                r'SELECT\s+\*\s+FROM',
                r'\.filter\s*\([^)]*\.like\s*\([^)]*["\']%',
                r'\.all\s*\(\s*\)\s*(?:if|for)',
            ],
            severity=SeverityLevel.MEDIUM,
            agent="performance",
            fix_suggestion="Use indexed columns in WHERE clauses. Avoid SELECT *",
        ),
        Rule(
            id="PERF-003",
            name="Inefficient String Concatenation",
            description="String concatenation in loop is O(n²)",
            patterns=[
                r'result\s*=\s*["\']["\']\s*\n\s*(?:for|while).*\+?=\s*["\']',
                r'str\s*\(\s*\w+\s*\)\s*\+',
            ],
            severity=SeverityLevel.MEDIUM,
            agent="performance",
            fix_suggestion="Use list.append() and ''.join() or f-strings",
        ),
        Rule(
            id="PERF-004",
            name="Synchronous Blocking Call",
            description="Blocking I/O call in async context",
            patterns=[
                r'async\s+def.*:\s*\n[^}]*requests\.(get|post|put)',
                r'await\s+.*\.(?:read|write|send|recv)\s*\(',
            ],
            severity=SeverityLevel.MEDIUM,
            agent="performance",
            fix_suggestion="Use async alternatives: httpx async client, aiofiles",
        ),
    ]

    TEST_RULES = [
        Rule(
            id="TEST-001",
            name="Missing Test Coverage",
            description="New function/module added without corresponding tests",
            patterns=[],
            severity=SeverityLevel.MEDIUM,
            agent="test",
            fix_suggestion="Add unit tests for all public functions. Aim for 80%+ coverage",
        ),
        Rule(
            id="TEST-002",
            name="Weak Assertion",
            description="Test assertion may not catch failures",
            patterns=[
                r'assert\s+\w+\s*$',
                r'assert\s+True',
                r'assert\s+response\s*$',
            ],
            severity=SeverityLevel.MEDIUM,
            agent="test",
            fix_suggestion="Use specific assertions: assert response.status_code == 200",
        ),
    ]

    def __init__(self):
        self.all_rules = (
            self.SECURITY_RULES
            + self.CODE_QUALITY_RULES
            + self.PERFORMANCE_RULES
            + self.TEST_RULES
        )

    def analyze_diff(self, diff_content: str) -> List[Dict]:
        """
        Analyze diff content using rule-based detection.

        Returns list of detected issues.
        """
        issues = []

        for rule in self.all_rules:
            for pattern in rule.patterns:
                try:
                    matches = re.finditer(pattern, diff_content, re.MULTILINE | re.IGNORECASE)
                    for match in matches:
                        # Calculate line number from match position
                        line_num = diff_content[:match.start()].count('\n') + 1

                        issue = self._create_issue(rule, match.group(), line_num)
                        if issue:
                            issues.append(issue)
                except re.error:
                    # Skip invalid regex patterns
                    continue

        return issues

    def _create_issue(self, rule: Rule, matched_text: str, line_num: int) -> Optional[Dict]:
        """Create standardized issue from rule match."""
        # Extract file path from diff context if possible
        file_match = re.search(r'##\s+([^\s(]+)', matched_text) or re.search(r'^\+\+\+\s+b/([^\s]+)', matched_text, re.MULTILINE)

        return {
            "file_path": file_match.group(1) if file_match else "unknown",
            "line_number": line_num,
            "issue": rule.description,
            "why_it_matters": self._get_impact_description(rule),
            "suggested_fix": rule.fix_suggestion,
            "severity": rule.severity.value,
            "agent_name": rule.agent,
            "rule_id": rule.id,
            "cwe_id": rule.cwe_id,
            "matched_pattern": matched_text[:100],  # Truncate for safety
        }

    def _get_impact_description(self, rule: Rule) -> str:
        """Get human-readable impact description for a rule."""
        impacts = {
            SeverityLevel.CRITICAL: "This issue can lead to critical security vulnerabilities or data loss. Fix immediately before production deployment.",
            SeverityLevel.HIGH: "This issue significantly impacts security, performance, or maintainability. Address in current sprint.",
            SeverityLevel.MEDIUM: "This issue should be addressed to improve code quality. Schedule for upcoming sprint.",
            SeverityLevel.LOW: "This is a minor improvement suggestion. Consider addressing during code review.",
        }
        return impacts.get(rule.severity, "Review and address as appropriate.")


# Global instance for convenience
rule_engine = RuleEngine()
