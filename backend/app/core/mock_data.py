"""
Comprehensive mock data generator for realistic demo scenarios.

This provides contextually appropriate issues based on the actual code being reviewed,
making the mock mode genuinely useful for demonstration and testing.
"""
import random
from typing import List, Dict


class MockDataGenerator:
    """Generate realistic mock issues based on diff content analysis."""

    # Language-specific patterns for more accurate mock generation
    LANGUAGE_PATTERNS = {
        "python": {
            "frameworks": ["flask", "django", "fastapi", "fastapi", "sqlalchemy", "requests"],
            "vulnerable_patterns": [
                "f'SELECT * FROM users WHERE id = {user_id}'",
                "subprocess.run(cmd, shell=True)",
                "pickle.loads(data)",
                "eval(user_input)",
                "os.system(user_cmd)",
                "hashlib.md5(password)",
                "cursor.execute(query)",
            ],
            "quality_issues": [
                "def " + "x" * 20 + "(a,b,c,d,e,f):",
                "except: pass",
                "return None  # TODO",
            ],
        },
        "javascript": {
            "frameworks": ["express", "react", "vue", "angular", "next"],
            "vulnerable_patterns": [
                "eval(userInput)",
                "innerHTML = userData",
                "password: process.env.SECRET",
                "crypto.createCipher()",
            ],
        },
        "java": {
            "frameworks": ["spring", "hibernate", "jpa"],
            "vulnerable_patterns": [
                "String query = \"SELECT * FROM \" + tableName",
                "Runtime.getRuntime().exec(userInput)",
                "ObjectInputStream.readObject()",
            ],
        },
    }

    # Context-aware issue templates
    ISSUE_TEMPLATES = {
        "security": {
            "api_key": [
                {
                    "issue": "Hardcoded API key detected",
                    "why": "API keys in source code can be extracted and misused",
                    "fix": "Use environment variables: process.env.API_KEY or secrets manager",
                    "severity": "critical",
                },
            ],
            "sql": [
                {
                    "issue": "SQL injection vulnerability - string interpolation in query",
                    "why": "User input can manipulate query logic, leading to data breach",
                    "fix": "Use parameterized queries: cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))",
                    "severity": "critical",
                },
            ],
            "command": [
                {
                    "issue": "Command injection risk - user input in shell command",
                    "why": "Attackers can execute arbitrary commands on the system",
                    "fix": "Avoid shell=True, use argument lists, validate input",
                    "severity": "critical",
                },
            ],
            "pickle": [
                {
                    "issue": "Unsafe deserialization with pickle",
                    "why": "Can lead to remote code execution if pickle data is attacker-controlled",
                    "fix": "Use JSON for data exchange, or validate input with cryptographic signatures",
                    "severity": "critical",
                },
            ],
            "password": [
                {
                    "issue": "Hardcoded password or secret detected",
                    "why": "Credentials in code can be exposed in version control and logs",
                    "fix": "Use environment variables or a secrets vault like AWS Secrets Manager",
                    "severity": "critical",
                },
            ],
            "xss": [
                {
                    "issue": "Potential XSS vulnerability - unescaped user input in HTML",
                    "why": "Allows injection of malicious scripts that steal cookies or session data",
                    "fix": "Use template escaping or sanitize with DOMPurify",
                    "severity": "high",
                },
            ],
            "weak_crypto": [
                {
                    "issue": "Weak cryptographic algorithm (MD5/SHA1) detected",
                    "why": "These algorithms are considered broken for security purposes",
                    "fix": "Use SHA-256 or SHA-3 for hashing, AES-256 for encryption",
                    "severity": "high",
                },
            ],
        },
        "code_quality": {
            "long_function": [
                {
                    "issue": "Function exceeds 50 lines - consider refactoring",
                    "why": "Long functions are harder to test, understand, and maintain",
                    "fix": "Extract helper functions with single responsibility",
                    "severity": "medium",
                },
            ],
            "nested": [
                {
                    "issue": "Deeply nested code block (5+ levels)",
                    "why": "Reduces readability and increases bug probability",
                    "fix": "Use early returns, extract to functions, or use guard clauses",
                    "severity": "medium",
                },
            ],
            "bare_except": [
                {
                    "issue": "Bare except clause catches all exceptions",
                    "why": "May hide bugs and makes debugging difficult",
                    "fix": "Catch specific exceptions: except ValueError as e:",
                    "severity": "high",
                },
            ],
            "magic_number": [
                {
                    "issue": "Magic number detected (unexplained constant)",
                    "why": "Magic numbers reduce readability and make changes error-prone",
                    "fix": "Extract to named constant: MAX_RETRIES = 3",
                    "severity": "low",
                },
            ],
        },
        "performance": {
            "n_plus_one": [
                {
                    "issue": "N+1 query pattern detected - query inside loop",
                    "why": "Executes N+1 database queries instead of 1, causing latency",
                    "fix": "Use batch query: WHERE id IN (?, ?, ...) or eager loading with JOIN",
                    "severity": "high",
                },
            ],
            "memory": [
                {
                    "issue": "Potential memory issue - loading large data without streaming",
                    "why": "Can cause out-of-memory errors with large datasets",
                    "fix": "Use pagination, streaming, or chunked processing",
                    "severity": "medium",
                },
            ],
            "sync_io": [
                {
                    "issue": "Synchronous I/O in async context",
                    "why": "Blocks the event loop, reducing throughput",
                    "fix": "Use async I/O libraries: aiohttp, aiofiles, asyncpg",
                    "severity": "medium",
                },
            ],
        },
        "test": {
            "missing_test": [
                {
                    "issue": "Function lacks unit test coverage",
                    "why": "Untested code may contain bugs that go undetected",
                    "fix": "Add tests covering happy path and edge cases",
                    "severity": "high",
                },
            ],
            "weak_assertion": [
                {
                    "issue": "Weak assertion - doesn't verify actual behavior",
                    "why": "Test may pass even when code has bugs",
                    "fix": "Assert specific values: assert result == expected_value",
                    "severity": "medium",
                },
            ],
        },
        "documentation": {
            "no_docstring": [
                {
                    "issue": "Missing docstring for public function",
                    "why": "Makes it harder for others to understand and use the code",
                    "fix": "Add docstring: '''Function description. Args: ... Returns: ...'''",
                    "severity": "low",
                },
            ],
            "outdated": [
                {
                    "issue": "Commented-out code or TODO that seems outdated",
                    "why": "May indicate incomplete refactoring or obsolete workarounds",
                    "fix": "Either implement the TODO or remove commented code",
                    "severity": "low",
                },
            ],
        },
    }

    @classmethod
    def analyze_and_generate(cls, diff_content: str) -> List[Dict]:
        """
        Analyze diff content and generate contextual mock issues.

        This simulates what a real LLM would do by detecting patterns
        in the diff and returning appropriate issues.
        """
        issues = []
        diff_lower = diff_content.lower()

        # Security issues - check for patterns
        if any(p in diff_lower for p in ["api_key", "secret", "password", "token"]):
            if any(p in diff_lower for p in ["='", '="', "= '", '= "']):
                issues.append(cls._create_issue("security", "api_key", diff_content))

        if any(p in diff_lower for p in ["select", "from", "where"]) and any(p in diff_lower for p in ["f'", 'f"', "{", "%s"]):
            issues.append(cls._create_issue("security", "sql", diff_content))

        if "shell=true" in diff_lower or "subprocess" in diff_lower:
            issues.append(cls._create_issue("security", "command", diff_content))

        if "pickle" in diff_lower:
            issues.append(cls._create_issue("security", "pickle", diff_content))

        if "eval(" in diff_lower:
            issues.append(cls._create_issue("security", "command", diff_content))

        if "md5" in diff_lower or "sha1" in diff_lower:
            issues.append(cls._create_issue("security", "weak_crypto", diff_content))

        # Code quality issues
        if "except:" in diff_content and "pass" in diff_content:
            issues.append(cls._create_issue("code_quality", "bare_except", diff_content))

        # Performance issues
        if "for " in diff_content and any(p in diff_lower for p in ["query", "db", "select", "find"]):
            # Check if it's a loop with query
            lines = diff_content.split('\n')
            in_loop = False
            for line in lines:
                if line.strip().startswith('for ') and not line.strip().startswith('for _'):
                    in_loop = True
                if in_loop and any(p in line for p in ['query(', 'filter(', 'find(', 'cursor']):
                    issues.append(cls._create_issue("performance", "n_plus_one", diff_content))
                    break

        # Test coverage
        if "def " in diff_content and "# test" not in diff_lower and "test_" not in diff_lower:
            # New function without obvious test
            issues.append(cls._create_issue("test", "missing_test", diff_content))

        # Documentation
        if "def " in diff_content and '"""' not in diff_content.split('def ')[0][-100:]:
            issues.append(cls._create_issue("documentation", "no_docstring", diff_content))

        # Deduplicate by issue type
        seen = set()
        unique_issues = []
        for issue in issues:
            key = (issue["agent_name"], issue["issue"][:30])
            if key not in seen:
                seen.add(key)
                unique_issues.append(issue)

        return unique_issues

    @classmethod
    def _create_issue(cls, category: str, issue_type: str, diff_content: str) -> Dict:
        """Create a standardized issue from template."""
        templates = cls.ISSUE_TEMPLATES.get(category, {}).get(issue_type, [{}])
        template = templates[0] if templates else {}

        # Extract file path from diff
        file_match = None
        for line in diff_content.split('\n')[:20]:
            if line.startswith('## '):
                file_match = line.replace('## ', '').split(' ')[0]
                break
            if line.startswith('+++ '):
                file_match = line.replace('+++ b/', '')
                break

        return {
            "file_path": file_match or "unknown",
            "line_number": None,
            "issue": template.get("issue", "Issue detected"),
            "why_it_matters": template.get("why", "Review recommended"),
            "suggested_fix": template.get("fix", "Address this issue"),
            "severity": template.get("severity", "medium"),
            "agent_name": category,
        }


# Convenience function
def generate_mock_issues(diff_content: str) -> List[Dict]:
    """Generate mock issues based on diff content analysis."""
    return MockDataGenerator.analyze_and_generate(diff_content)
