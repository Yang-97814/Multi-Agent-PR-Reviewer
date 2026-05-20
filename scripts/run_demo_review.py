#!/usr/bin/env python3
"""
Demo script to run review on sample diffs.

This demonstrates the multi-agent code review system with:
1. Rule-based pattern detection
2. Context-aware mock analysis
3. Multiple sample scenarios
"""
import asyncio
import sys
import os
from pathlib import Path
from datetime import datetime

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from app.agents.review_graph import ReviewGraph
from app.agents.aggregator import AggregatorAgent
from app.core.rule_engine import rule_engine
from app.core.mock_data import generate_mock_issues


# Enhanced sample diffs
SAMPLE_DIFFS = {
    "insecure_flask_app": {
        "path": "backend/sample_diffs/insecure_flask_app.diff",
        "description": "Flask app with security vulnerabilities (SQL injection, command injection, hardcoded secrets)"
    },
    "realistic_business_app": {
        "path": "backend/sample_diffs/realistic_business_app.diff",
        "description": "Business app with missing tests, N+1 queries, and weak assertions"
    },
    "performance_issues": {
        "path": "backend/sample_diffs/performance_issue.diff",
        "description": "Code with algorithmic complexity issues and inefficient I/O patterns"
    },
    "missing_tests": {
        "path": "backend/sample_diffs/missing_tests.diff",
        "description": "API endpoints and functions lacking proper documentation"
    },
}


async def run_review(sample_name: str, diff_path: str, description: str) -> str:
    """Run review on a sample diff and generate report."""
    print("\n" + "=" * 70)
    print(f"Running review on: {sample_name}")
    print(f"Description: {description}")
    print("=" * 70)

    with open(diff_path, "r") as f:
        diff_content = f.read()

    # Show diff summary
    files_changed = diff_content.count("## ")
    lines_added = diff_content.count("+")
    lines_removed = diff_content.count("-")
    print(f"\n📊 Diff Summary: {files_changed} files changed, +{lines_added}/-{lines_removed} lines")

    # Run multi-agent review
    graph = ReviewGraph()
    report = await graph.run(
        diff_content=diff_content,
        pr_title=f"Sample PR: {sample_name}",
        pr_url="local://demo/{}".format(sample_name),
    )

    # Generate markdown report
    aggregator = AggregatorAgent()
    report_md = await aggregator.generate_markdown_report(
        report,
        pr_title="Sample PR: {}".format(sample_name),
        pr_url="local://demo/{}".format(sample_name),
    )

    return report_md


async def run_rule_engine_demo(diff_path: str) -> None:
    """Demonstrate the rule-based detection engine."""
    print("\n" + "-" * 70)
    print("🔍 Rule-Based Detection Engine Results:")
    print("-" * 70)

    with open(diff_path, "r") as f:
        diff_content = f.read()

    issues = rule_engine.analyze_diff(diff_content)
    if issues:
        print(f"\nFound {len(issues)} issues via pattern matching:\n")
        for issue in issues[:10]:  # Show first 10
            print("  [{}] {}".format(
                issue["severity"].upper(),
                issue["issue"]
            ))
            print("    → {}".format(issue["suggested_fix"][:60]))
            if issue.get("cwe_id"):
                print("    → CWE: {}".format(issue["cwe_id"]))
    else:
        print("\n  No pattern-based issues detected.")


async def run_mock_data_demo(diff_path: str) -> None:
    """Demonstrate context-aware mock data generation."""
    print("\n" + "-" * 70)
    print("🤖 Context-Aware Mock Analysis Results:")
    print("-" * 70)

    with open(diff_path, "r") as f:
        diff_content = f.read()

    issues = generate_mock_issues(diff_content)
    if issues:
        print(f"\nGenerated {len(issues)} contextual issues:\n")
        for issue in issues[:5]:
            print("  [{}] {}".format(
                issue["agent_name"].upper(),
                issue["issue"]
            ))
    else:
        print("\n  No contextual issues generated.")


async def main():
    """Run all demo reviews."""
    print("\n" + "#" * 70)
    print("  MULTI-AGENT PR REVIEWER - DEMO MODE")
    print("#" * 70)
    print("\nThis demo showcases the multi-agent code review system")
    print("with enhanced pattern detection and contextual analysis.")

    base_path = Path(__file__).parent.parent
    all_reports = []

    for sample_name, info in SAMPLE_DIFFS.items():
        full_path = base_path / info["path"]
        if not full_path.exists():
            print(f"\n⚠️  Warning: {full_path} not found, skipping")
            continue

        # Run main review
        report_md = await run_review(sample_name, str(full_path), info["description"])
        all_reports.append((sample_name, report_md))

        # Show rule engine results for first sample
        if sample_name == "insecure_flask_app":
            await run_rule_engine_demo(str(full_path))
            await run_mock_data_demo(str(full_path))

    # Generate combined report
    combined = []
    combined.append("# Multi-Agent PR Reviewer - Demo Report")
    combined.append("")
    combined.append("Generated: {}".format(datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    combined.append("")

    for sample_name, report in all_reports:
        combined.append("\n---\n")
        combined.append(report)

    final_report = "\n".join(combined)

    # Save report
    output_path = base_path / "report.md"
    with open(output_path, "w") as f:
        f.write(final_report)

    # Print summary
    print("\n" + "=" * 70)
    print("  REVIEW SUMMARY")
    print("=" * 70)

    for sample_name, info in SAMPLE_DIFFS.items():
        full_path = base_path / info["path"]
        if full_path.exists():
            with open(full_path, "r") as f:
                diff = f.read()
            issues = generate_mock_issues(diff)
            rule_issues = rule_engine.analyze_diff(diff)

            print("\n📋 {}:".format(sample_name))
            print("   Description: {}".format(info["description"]))
            print("   Mock issues: {} | Rule-based: {}".format(len(issues), len(rule_issues)))

    print("\n" + "=" * 70)
    print("  Report saved to: {}".format(output_path))
    print("=" * 70)

    return final_report


if __name__ == "__main__":
    asyncio.run(main())
