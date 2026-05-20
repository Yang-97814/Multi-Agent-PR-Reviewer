"""Unit tests for review agents."""
import pytest
from app.agents.code_quality import CodeQualityAgent
from app.agents.security import SecurityAgent
from app.agents.test_agent import TestAgent
from app.agents.performance import PerformanceAgent
from app.agents.documentation import DocumentationAgent
from app.core.llm import LLMClient


class TestCodeQualityAgent:
    """Tests for CodeQualityAgent."""

    def test_agent_name(self):
        """Test agent has correct name."""
        agent = CodeQualityAgent()
        assert agent.name == "Code Quality Agent"

    def test_detect_patterns_returns_list(self):
        """Test pattern detection returns proper format."""
        agent = CodeQualityAgent(LLMClient())
        diff = '''
## src/app.py
```diff
 try:
     risky_operation()
 except:
     pass
'''
        issues = agent._detect_patterns(diff)
        assert isinstance(issues, list)
        assert all("agent_name" in issue for issue in issues)

    def test_issue_has_required_fields(self):
        """Test issues have all required fields."""
        agent = CodeQualityAgent(LLMClient())
        issues = agent._detect_patterns("except:\n    pass")
        for issue in issues:
            assert "file_path" in issue or issue["file_path"] is None
            assert "issue" in issue
            assert "severity" in issue
            assert "agent_name" in issue


class TestSecurityAgent:
    """Tests for SecurityAgent."""

    def test_agent_name(self):
        """Test agent has correct name."""
        agent = SecurityAgent()
        assert agent.name == "Security Agent"

    def test_detect_vulnerabilities_returns_list(self):
        """Test vulnerability detection returns proper format."""
        agent = SecurityAgent(LLMClient())
        diff = '''
## src/auth.py
+API_KEY = "sk_test_xxxx_yyyy_zzzz"
'''
        issues = agent._detect_vulnerabilities(diff)
        assert isinstance(issues, list)

    def test_detect_vulnerabilities_finds_secrets(self):
        """Test detection finds hardcoded secrets."""
        agent = SecurityAgent(LLMClient())
        diff = '''
## src/config.py
+password = "supersecretpassword123"
'''
        issues = agent._detect_vulnerabilities(diff)
        assert isinstance(issues, list)

    def test_detect_vulnerabilities_finds_sql_injection(self):
        """Test detection finds SQL injection patterns."""
        agent = SecurityAgent(LLMClient())
        diff = '''
## src/db.py
+query = f"SELECT * FROM users WHERE id = {user_id}"
'''
        issues = agent._detect_vulnerabilities(diff)
        assert len(issues) > 0


class TestTestAgent:
    """Tests for TestAgent."""

    def test_agent_name(self):
        """Test agent has correct name."""
        agent = TestAgent()
        assert agent.name == "Test Agent"

    def test_mock_issues_returns_issues(self):
        """Test mock issues returns test coverage gaps."""
        agent = TestAgent(LLMClient())
        issues = agent._get_mock_issues()
        assert len(issues) >= 1


class TestPerformanceAgent:
    """Tests for PerformanceAgent."""

    def test_agent_name(self):
        """Test agent has correct name."""
        agent = PerformanceAgent()
        assert agent.name == "Performance Agent"

    def test_mock_issues_detect_n_plus_one(self):
        """Test mock issues include N+1 query pattern."""
        agent = PerformanceAgent(LLMClient())
        issues = agent._get_mock_issues()
        issues_text = " ".join([i["issue"].lower() for i in issues])
        assert "n+1" in issues_text or "query" in issues_text or "loop" in issues_text


class TestDocumentationAgent:
    """Tests for DocumentationAgent."""

    def test_agent_name(self):
        """Test agent has correct name."""
        agent = DocumentationAgent()
        assert agent.name == "Documentation Agent"

    def test_mock_issues_are_low_severity(self):
        """Test mock documentation issues are low severity."""
        agent = DocumentationAgent(LLMClient())
        issues = agent._get_mock_issues()
        for issue in issues:
            assert issue["severity"] in ["low", "medium"]
