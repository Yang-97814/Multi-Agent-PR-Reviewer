"""Security Review Agent with enhanced vulnerability detection."""
import json
import re
from typing import List, Dict, Optional
from app.agents.base import BaseReviewAgent, ReviewIssue
from app.prompts.templates import SECURITY_SYSTEM
from app.core.llm import LLMClient


class SecurityAgent(BaseReviewAgent):
    """Agent for identifying security vulnerabilities with enhanced detection."""

    name = "Security Agent"
    system_prompt = SECURITY_SYSTEM

    # Common vulnerability patterns with CWE references
    VULNERABILITY_PATTERNS = [
        # Hardcoded secrets
        (r'(?i)(api[_-]?key|apikey|secret[_-]?key)\s*[:=]\s*["\'][a-zA-Z0-9]{16,}["\']', "critical", "CWE-798"),
        (r'ghp_[a-zA-Z0-9]{36}', "critical", "CWE-798"),
        (r'sk-[a-zA-Z0-9]{48}', "critical", "CWE-798"),
        (r'AKIA[0-9A-Z]{16}', "critical", "CWE-798"),
        (r'(?i)(password|passwd|pwd)\s*[:=]\s*["\'][a-zA-Z0-9]{8,}["\']', "critical", "CWE-798"),
        (r'Bearer\s+[a-zA-Z0-9_-]{20,}', "high", "CWE-262"),

        # SQL Injection
        (r'f["\'].*SELECT.*\{.*\}.*["\']', "critical", "CWE-89"),
        (r'\.format\s*\([^)]*\).*SELECT', "critical", "CWE-89"),
        (r'%\s*\(.*SELECT.*%s', "critical", "CWE-89"),
        (r'cursor\.execute\s*\([^)]+f?["\'][^)]*SELECT', "critical", "CWE-89"),

        # Command Injection
        (r'subprocess\.(run|call|check_output|Popen)\s*\([^)]*shell\s*=\s*True', "critical", "CWE-78"),
        (r'os\.system\s*\(', "critical", "CWE-78"),
        (r'os\.popen\s*\(', "high", "CWE-78"),
        (r'\beval\s*\([^)]*(?:request|input|user|param|data)', "critical", "CWE-95"),
        (r'\bexec\s*\([^)]*(?:request|input|user|param|data)', "critical", "CWE-95"),

        # Path Traversal
        (r'open\s*\([^)]*\+\s*(?:request\.|user|input|filename)', "high", "CWE-22"),
        (r'os\.path\.join\s*\([^)]*(?:request\.|user|input)', "high", "CWE-22"),
        (r'SendFile\s*\([^)]*(?:request\.|user|input)', "high", "CWE-22"),

        # Unsafe Deserialization
        (r'pickle\.loads?\s*\(', "critical", "CWE-502"),
        (r'yaml\.load\s*\([^)]*(?<!Loader=yaml\.SafeLoader)(?<!Loader=yaml\.CLoader)', "critical", "CWE-502"),
        (r'marshal\.loads\s*\(', "high", "CWE-502"),
        (r'ObjectInputStream.*readObject', "critical", "CWE-502"),

        # Weak Cryptography
        (r'hashlib\.md5\s*\(', "high", "CWE-327"),
        (r'hashlib\.sha1\s*\(', "high", "CWE-327"),
        (r'MD5\s*\(', "high", "CWE-327"),
        (r'Cryptographic ciphers.*CBC mode', "medium", "CWE-327"),

        # XSS
        (r'innerHTML\s*=', "high", "CWE-79"),
        (r'document\.write\s*\(', "high", "CWE-79"),
        (r'v-html\s*=', "medium", "CWE-79"),

        # Auth Issues
        (r'if\s+user\s*==\s*None\s*:.*return\s+True', "high", "CWE-287"),
        (r'verify.*return\s+True', "medium", "CWE-287"),

        # Debug Mode
        (r'DEBUG\s*=\s*True', "medium", "CWE-489"),
        (r'app\.run\s*\([^)]*debug\s*=\s*True', "medium", "CWE-489"),
    ]

    async def review(self, diff_content: str) -> List[ReviewIssue]:
        """Analyze code for security issues."""
        issues: List[ReviewIssue] = []

        # Rule-based detection
        rule_issues = self._detect_vulnerabilities(diff_content)
        issues.extend(rule_issues)

        # LLM-based analysis
        if self.llm.use_mock:
            llm_issues = self._mock_security_analysis(diff_content)
        else:
            prompt = self._build_prompt(diff_content)
            response = self.llm.chat(
                messages=[{"role": "user", "content": prompt}],
                system_prompt=self.system_prompt,
            )
            llm_issues = self._parse_response(response)

        issues.extend(llm_issues)

        return self._deduplicate_issues(issues)

    def _detect_vulnerabilities(self, diff_content: str) -> List[ReviewIssue]:
        """Detect vulnerabilities using pattern matching."""
        issues: List[ReviewIssue] = []
        lines = diff_content.split('\n')
        current_file = None

        for i, line in enumerate(lines):
            # Track current file
            if line.startswith('## '):
                current_file = line.replace('## ', '').split(' ')[0]
            elif line.startswith('+++ '):
                current_file = line.replace('+++ b/', '').strip()

            line_num = i + 1

            for pattern, severity, cwe_id in self.VULNERABILITY_PATTERNS:
                if re.search(pattern, line, re.IGNORECASE):
                    issue = self._create_issue_from_pattern(
                        pattern, line, current_file, line_num, severity, cwe_id
                    )
                    if issue:
                        issues.append(issue)

        return issues

    def _create_issue_from_pattern(
        self, pattern: str, matched_line: str, file_path: Optional[str],
        line_num: int, severity: str, cwe_id: str
    ) -> Optional[ReviewIssue]:
        """Create issue from matched pattern."""
        pattern_lower = pattern.lower()

        if 'api' in pattern_lower or 'secret' in pattern_lower or 'password' in pattern_lower:
            return ReviewIssue(
                file_path=file_path,
                line_number=line_num,
                issue="Hardcoded secret, API key, or credential detected",
                why_it_matters="Exposing secrets in source code can lead to unauthorized access and data breaches. Secrets should never be committed to version control.",
                suggested_fix="Use environment variables: os.environ.get('API_KEY') or use a secrets manager like AWS Secrets Manager, HashiCorp Vault, or Doppler",
                severity=severity,
                agent_name="security",
            )

        if 'select' in pattern_lower and severity == "critical":
            return ReviewIssue(
                file_path=file_path,
                line_number=line_num,
                issue="SQL injection vulnerability - query built with string interpolation",
                why_it_matters="User input can manipulate query logic, potentially extracting or modifying database content",
                suggested_fix="Use parameterized queries: cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))",
                severity=severity,
                agent_name="security",
            )

        if 'shell' in pattern_lower or 'system' in pattern_lower:
            return ReviewIssue(
                file_path=file_path,
                line_number=line_num,
                issue="Command injection risk - shell command constructed from user input",
                why_it_matters="Attackers can execute arbitrary commands on the system",
                suggested_fix="Avoid shell=True. Use argument lists: subprocess.run(['ls', '-la'], shell=False). Validate and sanitize all input.",
                severity=severity,
                agent_name="security",
            )

        if 'pickle' in pattern_lower or 'yaml.load' in pattern_lower:
            return ReviewIssue(
                file_path=file_path,
                line_number=line_num,
                issue="Unsafe deserialization - can lead to remote code execution",
                why_it_matters="If deserialized data comes from an untrusted source, attackers can execute arbitrary code",
                suggested_fix="Use JSON for data exchange. If you must deserialize Python objects, validate input with cryptographic signatures.",
                severity=severity,
                agent_name="security",
            )

        if 'md5' in pattern_lower or 'sha1' in pattern_lower:
            return ReviewIssue(
                file_path=file_path,
                line_number=line_num,
                issue="Weak cryptographic hash algorithm (MD5/SHA1)",
                why_it_matters="These algorithms are cryptographically broken and unsuitable for security purposes",
                suggested_fix="Use hashlib.sha256() or hashlib.sha3_256() for hashing, bcrypt or argon2 for passwords",
                severity=severity,
                agent_name="security",
            )

        if 'eval' in pattern_lower or 'exec' in pattern_lower:
            return ReviewIssue(
                file_path=file_path,
                line_number=line_num,
                issue="Code injection risk - eval/exec with user input",
                why_it_matters="Attackers can execute arbitrary code on the server",
                suggested_fix="Avoid eval/exec entirely. Use ast.literal_eval() for safe literal evaluation, or redesign the code.",
                severity=severity,
                agent_name="security",
            )

        return None

    def _mock_security_analysis(self, diff_content: str) -> List[ReviewIssue]:
        """Generate mock security issues based on code patterns."""
        issues: List[ReviewIssue] = []
        diff_lower = diff_content.lower()

        # More intelligent mock based on actual code patterns
        if 'password' in diff_lower and '=' in diff_lower:
            issues.append(ReviewIssue(
                file_path=self._extract_file_path(diff_content),
                line_number=self._find_line_number(diff_content, 'password'),
                issue="Potential hardcoded password or secret detected",
                why_it_matters="Credentials in code can be extracted from repositories and used for unauthorized access",
                suggested_fix="Move to environment variables: os.getenv('DB_PASSWORD')",
                severity="critical",
                agent_name="security",
            ))

        if ('select' in diff_lower or 'sql' in diff_lower) and '{' in diff_lower and 'where' in diff_lower:
            issues.append(ReviewIssue(
                file_path=self._extract_file_path(diff_content),
                line_number=self._find_line_number(diff_content, 'select'),
                issue="Potential SQL injection - string interpolation in query",
                why_it_matters="SQL queries built with string formatting can be manipulated by attackers",
                suggested_fix="Use parameterized queries: cursor.execute('SELECT * FROM users WHERE id = ?', (id,))",
                severity="critical",
                agent_name="security",
            ))

        if 'shell=true' in diff_lower or 'subprocess' in diff_lower:
            issues.append(ReviewIssue(
                file_path=self._extract_file_path(diff_content),
                line_number=self._find_line_number(diff_content, 'subprocess'),
                issue="Potential command injection - subprocess with shell=True",
                why_it_matters="Shell commands with user input can allow arbitrary code execution",
                suggested_fix="Use subprocess.run(['cmd', arg1, arg2]) without shell=True",
                severity="critical",
                agent_name="security",
            ))

        return issues

    def _extract_file_path(self, diff_content: str) -> Optional[str]:
        """Extract file path from diff."""
        for line in diff_content.split('\n')[:20]:
            if line.startswith('## '):
                return line.replace('## ', '').split(' ')[0]
            if line.startswith('+++ '):
                return line.replace('+++ b/', '')
        return None

    def _find_line_number(self, diff_content: str, keyword: str) -> Optional[int]:
        """Find line number containing keyword."""
        lines = diff_content.split('\n')
        for i, line in enumerate(lines):
            if keyword in line.lower():
                return i + 1
        return None

    def _deduplicate_issues(self, issues: List[ReviewIssue]) -> List[ReviewIssue]:
        """Remove duplicate issues."""
        seen = set()
        unique = []
        for issue in issues:
            key = (issue.get("file_path"), issue.get("line_number"), issue["issue"][:30])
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
            severity=issue.get("severity", "high"),
            agent_name="security",
        )


def create_security_agent(llm_client: Optional[LLMClient] = None) -> SecurityAgent:
    """Factory function for SecurityAgent."""
    return SecurityAgent(llm_client)
