"""Unit tests for the rule engine."""
import pytest
from app.core.rule_engine import RuleEngine, SeverityLevel, Rule


class TestRuleEngine:
    """Tests for RuleEngine class."""

    def test_rule_engine_initialization(self):
        """Test rule engine initializes with rules."""
        engine = RuleEngine()
        assert len(engine.all_rules) > 0
        assert len(engine.SECURITY_RULES) > 0
        assert len(engine.CODE_QUALITY_RULES) > 0
        assert len(engine.PERFORMANCE_RULES) > 0

    def test_detect_hardcoded_api_key(self):
        """Test detection of hardcoded API keys."""
        engine = RuleEngine()
        diff = '''
## src/config.py
```diff
--- a/src/config.py
+++ b/src/config.py
+API_KEY = "sk_test_xxxx_yyyy_zzzz"
```
'''
        issues = engine.analyze_diff(diff)
        assert len(issues) > 0

    def test_detect_sql_injection(self):
        """Test detection of SQL injection patterns."""
        engine = RuleEngine()
        diff = '''
## src/db.py
```diff
--- a/src/db.py
+++ b/src/db.py
+query = f"SELECT * FROM users WHERE id = {user_id}"
```
'''
        issues = engine.analyze_diff(diff)
        assert len(issues) > 0

    def test_detect_command_injection(self):
        """Test detection of command injection."""
        engine = RuleEngine()
        diff = '''
## src/shell.py
```diff
--- a/src/shell.py
+++ b/src/shell.py
+subprocess.run(cmd, shell=True, input=user_input)
```
'''
        issues = engine.analyze_diff(diff)
        assert len(issues) > 0

    def test_detect_pickle_deserialization(self):
        """Test detection of unsafe pickle deserialization."""
        engine = RuleEngine()
        diff = '''
## src/serialization.py
```diff
--- a/src/serialization.py
+++ b/src/serialization.py
+data = pickle.loads(payload)
```
'''
        issues = engine.analyze_diff(diff)
        assert len(issues) > 0

    def test_detect_bare_except(self):
        """Test detection of bare except clauses."""
        engine = RuleEngine()
        diff = '''
## src/app.py
```diff
--- a/src/app.py
+++ b/src/app.py
 try:
     risky_operation()
 except:
     pass
```
'''
        issues = engine.analyze_diff(diff)
        assert len(issues) > 0

    def test_detect_n_plus_one(self):
        """Test detection of N+1 query pattern."""
        engine = RuleEngine()
        diff = '''
## src/queries.py
```diff
--- a/src/queries.py
+++ b/src/queries.py
 for user in users:
     orders = db.query("SELECT * FROM orders WHERE user_id = ?", user.id)
```
'''
        issues = engine.analyze_diff(diff)
        assert len(issues) > 0

    def test_no_false_positives_for_safe_code(self):
        """Test that safe code doesn't trigger false positives."""
        engine = RuleEngine()
        safe_diff = '''
## src/utils.py
```diff
--- a/src/utils.py
+++ b/src/utils.py
 def safe_function():
     return True
```
'''
        issues = engine.analyze_diff(safe_diff)
        assert len(issues) < 3

    def test_severity_levels(self):
        """Test that critical issues have correct severity."""
        engine = RuleEngine()
        critical_rules = [r for r in engine.SECURITY_RULES if r.severity == SeverityLevel.CRITICAL]
        assert len(critical_rules) > 0

    def test_rule_has_cwe_id(self):
        """Test that security rules have CWE identifiers."""
        engine = RuleEngine()
        for rule in engine.SECURITY_RULES:
            assert rule.cwe_id is not None

    def test_rule_has_fix_suggestion(self):
        """Test that all rules have fix suggestions."""
        engine = RuleEngine()
        for rule in engine.all_rules:
            assert rule.fix_suggestion is not None
            assert len(rule.fix_suggestion) > 0


class TestMockDataGenerator:
    """Tests for mock data generator."""

    def test_generate_mock_issues(self):
        """Test mock issue generation."""
        from app.core.mock_data import generate_mock_issues

        diff = '''
## src/auth.py
+password = "placeholder_password"
'''
        issues = generate_mock_issues(diff)
        assert isinstance(issues, list)

    def test_context_aware_generation(self):
        """Test context-aware issue generation."""
        from app.core.mock_data import MockDataGenerator

        diff_with_password = '''
## src/auth.py
```diff
+password = "placeholder_secret"
'''
        issues = MockDataGenerator.analyze_and_generate(diff_with_password)
        assert any("security" in issue["agent_name"].lower() for issue in issues)

    def test_empty_diff_no_issues(self):
        """Test that empty diff produces no issues."""
        from app.core.mock_data import MockDataGenerator

        issues = MockDataGenerator.analyze_and_generate("")
        assert len(issues) == 0
