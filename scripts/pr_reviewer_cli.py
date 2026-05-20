#!/usr/bin/env python3
"""
CLI tool for local code review.

Usage:
    pr-reviewer review path/to/diff.diff
    pr-reviewer review path/to/diff.diff --output report.md
    pr-reviewer analyze --file src/auth.py --language python
    pr-reviewer serve --port 8000
"""
import argparse
import asyncio
import sys
import json
from pathlib import Path
from typing import Optional

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from app.agents.review_graph import ReviewGraph
from app.agents.aggregator import AggregatorAgent
from app.core.rule_engine import rule_engine
from app.core.mock_data import generate_mock_issues


class Colors:
    """ANSI color codes for terminal output."""
    RESET = "\033[0m"
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    BOLD = "\033[1m"


def colorize(text: str, color: str) -> str:
    """Add color to text."""
    return "{}{}{}".format(color, text, Colors.RESET)


def print_banner():
    """Print CLI banner."""
    banner = """
╔═══════════════════════════════════════════════════════════╗
║           Multi-Agent PR Reviewer - CLI Tool              ║
╚═══════════════════════════════════════════════════════════╝
    """
    print(colorize(banner, Colors.CYAN))


async def review_file(filepath: str, output: Optional[str] = None, verbose: bool = False):
    """Review a diff file."""
    path = Path(filepath)
    if not path.exists():
        print(colorize(f"Error: File not found: {filepath}", Colors.RED))
        sys.exit(1)

    print(colorize(f"\n📂 Loading: {filepath}", Colors.BLUE))
    diff_content = path.read_text()

    # Analyze with rule engine
    print(colorize("\n🔍 Running Rule-Based Analysis...", Colors.YELLOW))
    rule_issues = rule_engine.analyze_diff(diff_content)
    print(colorize(f"   Found {len(rule_issues)} issues via pattern matching", Colors.GREEN))

    # Analyze with mock data
    print(colorize("\n🤖 Running Context-Aware Analysis...", Colors.YELLOW))
    mock_issues = generate_mock_issues(diff_content)
    print(colorize(f"   Generated {len(mock_issues)} contextual issues", Colors.GREEN))

    # Run full review
    print(colorize("\n⚙️  Running Multi-Agent Review...", Colors.YELLOW))
    graph = ReviewGraph()
    report = await graph.run(
        diff_content=diff_content,
        pr_title=path.stem,
        pr_url="local://{}".format(filepath)
    )

    # Print summary
    print_summary(report)

    # Generate report
    if output:
        await save_report(report, path.stem, output)
    else:
        await print_report(report, path.stem)


def print_summary(report: dict):
    """Print review summary."""
    summary = report.get("summary", {})
    print(colorize("\n" + "=" * 50, Colors.CYAN))
    print(colorize("📊 REVIEW SUMMARY", Colors.BOLD))
    print("=" * 50)

    total = sum(summary.values())
    print(f"\n  Total Issues: {colorize(str(total), Colors.BOLD)}")

    if summary.get("critical", 0) > 0:
        print(f"  {colorize('🔴 CRITICAL:', Colors.RED)} {summary['critical']}")
    if summary.get("high", 0) > 0:
        print(f"  {colorize('🟠 HIGH:', Colors.YELLOW)} {summary['high']}")
    if summary.get("medium", 0) > 0:
        print(f"  {colorize('🟡 MEDIUM:', Colors.YELLOW)} {summary['medium']}")
    if summary.get("low", 0) > 0:
        print(f"  {colorize('🟢 LOW:', Colors.GREEN)} {summary['low']}")

    print()


async def print_report(report: dict, title: str):
    """Print detailed report to console."""
    aggregator = AggregatorAgent()
    md = await aggregator.generate_markdown_report(
        report,
        pr_title=title,
        pr_url="local"
    )
    print(colorize("\n" + "=" * 50, Colors.CYAN))
    print(colorize("📋 DETAILED REPORT", Colors.BOLD))
    print("=" * 50)
    print(md)


async def save_report(report: dict, title: str, output_path: str):
    """Save report to file."""
    aggregator = AggregatorAgent()
    md = await aggregator.generate_markdown_report(
        report,
        pr_title=title,
        pr_url="local"
    )

    path = Path(output_path)
    path.write_text(md)
    print(colorize(f"\n✅ Report saved to: {output_path}", Colors.GREEN))


def analyze_file(filepath: str, language: str = "python"):
    """Quick analysis of a single file."""
    print(colorize(f"\n📂 Analyzing: {filepath}", Colors.BLUE))

    path = Path(filepath)
    if not path.exists():
        print(colorize(f"Error: File not found: {filepath}", Colors.RED))
        sys.exit(1)

    content = path.read_text()
    issues = rule_engine.analyze_diff(content)

    if not issues:
        print(colorize("\n✅ No issues detected!", Colors.GREEN))
        return

    print(colorize(f"\n⚠️  Found {len(issues)} potential issues:\n", Colors.YELLOW))
    for issue in issues:
        severity = issue.get("severity", "medium").upper()
        color = getattr(Colors, severity.lower().replace("-", "_").upper(), Colors.YELLOW)
        print(f"  [{colorize(severity, color)}] {issue.get('issue', 'Unknown')}")
        print(f"    → {issue.get('suggested_fix', 'Fix suggested')[:60]}...")
        if issue.get("cwe_id"):
            print(f"    → CWE: {issue.get('cwe_id')}")
        print()


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Multi-Agent PR Reviewer CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  pr-reviewer review path/to/diff.diff
  pr-reviewer review path/to/diff.diff --output report.md
  pr-reviewer analyze --file src/auth.py --language python
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # Review command
    review_parser = subparsers.add_parser("review", help="Review a diff file")
    review_parser.add_argument("file", help="Path to diff file")
    review_parser.add_argument("-o", "--output", help="Output file path")
    review_parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")

    # Analyze command
    analyze_parser = subparsers.add_parser("analyze", help="Quick analysis of a file")
    analyze_parser.add_argument("-f", "--file", required=True, help="File to analyze")
    analyze_parser.add_argument("-l", "--language", default="python", help="Programming language")

    # Serve command
    serve_parser = subparsers.add_parser("serve", help="Start API server")
    serve_parser.add_argument("-p", "--port", type=int, default=8000, help="Port number")
    serve_parser.add_argument("--host", default="0.0.0.0", help="Host address")

    args = parser.parse_args()

    if not args.command:
        print_banner()
        parser.print_help()
        return

    if args.command == "review":
        asyncio.run(review_file(args.file, args.output, args.verbose))
    elif args.command == "analyze":
        analyze_file(args.file, args.language)
    elif args.command == "serve":
        print(colorize(f"\n🚀 Starting API server on {args.host}:{args.port}...", Colors.CYAN))
        import uvicorn
        from app.main import app
        uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
