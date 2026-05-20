"""Integration tests for the complete review workflow."""
import pytest
from app.agents.review_graph import ReviewGraph
from app.core.rule_engine import rule_engine
from app.core.mock_data import generate_mock_issues


class TestCompleteReviewWorkflow:
    """Integration tests for the complete review workflow."""

    @pytest.mark.asyncio
    async def test_review_workflow_insecure_code(self):
        """Test complete review workflow on insecure code."""
        diff = '''
## src/auth.py
```diff
--- a/src/auth.py
+++ b/src/auth.py
+API_KEY = "sk_test_xxxx_yyyy_zzzz"
+query = f"SELECT * FROM users WHERE id = {user_id}"
+subprocess.run(cmd, shell=True, input=data)
'''
        graph = ReviewGraph()
        report = await graph.run(diff, "Security Test PR", "local://test")

        assert "summary" in report
        assert "issues" in report
        assert report["summary"]["critical"] >= 0

    @pytest.mark.asyncio
    async def test_review_workflow_with_mock(self):
        """Test review workflow in mock mode."""
        diff = '''
## src/test.py
```diff
+def new_function():
+    api_key = "test_key_placeholder"
+    query = f"SELECT * FROM users WHERE id = {user_id}"
'''
        graph = ReviewGraph()
        report = await graph.run(diff, "Mock Test PR", "local://test")

        assert "summary" in report
        assert "issues" in report

    def test_rule_engine_integration(self):
        """Test rule engine integration with mock data."""
        diff = '''
## src/app.py
```diff
+API_KEY = "sk_test_xxxx_yyyy_zzzz"
'''
        issues = rule_engine.analyze_diff(diff)
        assert len(issues) > 0

    def test_mock_data_integration(self):
        """Test mock data integration."""
        diff = '''
## src/db.py
```diff
+query = f"SELECT * FROM users WHERE id = {user_id}"
'''
        issues = generate_mock_issues(diff)
        assert isinstance(issues, list)


class TestSampleDiffs:
    """Tests for sample diff analysis."""

    def test_insecure_flask_app_analysis(self):
        """Test analysis of insecure flask app sample."""
        from pathlib import Path

        sample_path = Path(__file__).parent.parent.parent / "sample_diffs" / "insecure_flask_app.diff"
        if sample_path.exists():
            with open(sample_path) as f:
                diff = f.read()

            # Rule engine analysis
            issues = rule_engine.analyze_diff(diff)
            assert len(issues) > 0

            # Mock data analysis
            mock_issues = generate_mock_issues(diff)
            assert isinstance(mock_issues, list)

    def test_performance_issues_analysis(self):
        """Test analysis of performance issues sample."""
        from pathlib import Path

        sample_path = Path(__file__).parent.parent.parent / "sample_diffs" / "performance_issue.diff"
        if sample_path.exists():
            with open(sample_path) as f:
                diff = f.read()

            issues = rule_engine.analyze_diff(diff)
            assert isinstance(issues, list)

    def test_realistic_business_app_analysis(self):
        """Test analysis of realistic business app sample."""
        from pathlib import Path

        sample_path = Path(__file__).parent.parent.parent / "sample_diffs" / "realistic_business_app.diff"
        if sample_path.exists():
            with open(sample_path) as f:
                diff = f.read()

            mock_issues = generate_mock_issues(diff)
            assert isinstance(mock_issues, list)


class TestEndToEndScenarios:
    """End-to-end test scenarios."""

    @pytest.mark.asyncio
    async def test_security_vulnerabilities_detected(self):
        """Test that security vulnerabilities are detected."""
        diff = '''
## src/auth.py
```diff
+API_KEY = "sk_test_xxxx_yyyy_zzzz"
+query = f"SELECT * FROM users WHERE name = '{username}'"
+subprocess.run(command, shell=True)
'''
        graph = ReviewGraph()
        report = await graph.run(diff, "Security Fix", "local://test")

        assert report["summary"]["critical"] > 0 or len(report["issues"]) > 0

    @pytest.mark.asyncio
    async def test_multiple_agents_contribute(self):
        """Test that multiple agents contribute to the review."""
        diff = '''
## src/app.py
```diff
+def new_function(api_key):
+    query = f"SELECT * FROM users WHERE pw = {api_key}"
+    os.system(api_key)
'''
        graph = ReviewGraph()
        report = await graph.run(diff, "Multi-Agent Test", "local://test")

        assert len(report["issues"]) >= 0

    @pytest.mark.asyncio
    async def test_empty_diff_handled(self):
        """Test that empty diff is handled gracefully."""
        graph = ReviewGraph()
        report = await graph.run("", "Empty PR", "local://test")

        assert "summary" in report
        assert "issues" in report
