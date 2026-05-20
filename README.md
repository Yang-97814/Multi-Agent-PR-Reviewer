# Multi-Agent PR Reviewer

<div align="center">

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109-green.svg)
![Next.js](https://img.shields.io/badge/Next.js-14-black.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)
![Tests](https://img.shields.io/badge/Tests-86%20passed-brightgreen.svg)

**A production-ready, multi-agent driven GitHub Pull Request code review system powered by AI.**

</div>

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [Demo Mode](#demo-mode)
- [API Documentation](#api-documentation)
- [CLI Tool](#cli-tool)
- [Agents](#agents)
- [Sample Diffs](#sample-diffs)
- [Testing](#testing)
- [Roadmap](#roadmap)
- [Interview Highlights](#interview-highlights)

---

## Overview

**Multi-Agent PR Reviewer** transforms the code review process by leveraging specialized AI agents, each focused on a specific aspect of code quality. Instead of relying on a single AI to catch everything, this system employs 5 domain-specific agents that work in parallel, providing comprehensive and actionable feedback.

## Features

- **5 Specialized Agents**: Code Quality, Security, Test Coverage, Performance, Documentation
- **Rule-Based Detection Engine**: 30+ security patterns with CWE/OWASP references
- **Context-Aware Mock Analysis**: Realistic issues without LLM API
- **Multiple Language Support**: Python, JavaScript/TypeScript, Java, Go
- **RESTful API**: Full API for CI/CD integration
- **Web Dashboard**: Modern Next.js UI with dark mode
- **CLI Tool**: Command-line interface for local reviews
- **GitHub Integration**: Pull PRs directly from GitHub
- **Export Options**: Markdown reports and GitHub comment format

---

## Architecture

```mermaid
graph TB
    subgraph "User Interface"
        CLI[CLI Tool<br/>pr-reviewer]
        WEB[Web Dashboard<br/>Next.js]
        API[REST API<br/>FastAPI]
    end

    subgraph "Data Layer"
        Fetcher[PR Fetcher]
        GH[GitHub REST API]
        DB[(SQLite<br/>Database)]
    end

    subgraph "Multi-Agent Review Graph"
        direction TB
        CQ[📝 Code Quality]
        SEC[🔒 Security<br/>CWE/OWASP]
        TEST[🧪 Test Coverage]
        PERF[⚡ Performance]
        DOC[📚 Documentation]
        AGG[📊 Aggregator]
    end

    subgraph "Analysis Engine"
        RULE[Rule Engine<br/>30+ patterns]
        MOCK[Context-Aware<br/>Mock Generator]
    end

    CLI & WEB --> API
    API --> Fetcher
    Fetcher -->|GET PR| GH
    GH -->|diff| CQ & SEC & TEST & PERF & DOC
    RULE --> CQ & SEC & TEST & PERF & DOC
    MOCK --> CQ & SEC & TEST & PERF & DOC
    CQ & SEC & TEST & PERF & DOC --> AGG
    AGG -->|report| DB
    DB --> API
```

### Component Diagram

```mermaid
sequenceDiagram
    participant User
    participant API as FastAPI
    participant Graph as ReviewGraph
    participant Agent as Agents (5x)
    participant Rule as RuleEngine
    participant DB as SQLite

    User->>API: POST /reviews/from-diff
    API->>Graph: Run review(diff)
    Graph->>Agent: Parallel execution
    Agent->>Rule: Pattern matching
    Rule-->>Agent: Detected issues
    Agent-->>Graph: Issues
    Graph->>Graph: Aggregate & Deduplicate
    Graph->>DB: Save review
    DB-->>API: Review ID
    API-->>User: Review response
```

---

## Quick Start

### Prerequisites

- Python 3.9+
- Node.js 18+
- GitHub account (optional)
- OpenAI API key (optional)

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/multi-agent-pr-reviewer.git
cd multi-agent-pr-reviewer

# Backend setup
cd backend
pip install -r requirements.txt

# Frontend setup
cd ../frontend
npm install
```

### Running

```bash
# Start backend
cd backend
uvicorn app.main:app --reload

# Start frontend (new terminal)
cd frontend
npm run dev
```

### Docker Compose

```bash
docker-compose up --build
```

---

## Configuration

### Environment Variables

```bash
# backend/.env
GITHUB_TOKEN=ghp_your_token_here
OPENAI_API_KEY=sk-your-api-key
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o-mini
USE_MOCK_REVIEWER=true
```

### GitHub Token

Generate at https://github.com/settings/tokens with `repo` scope.

| Without Token | With Token |
|--------------|------------|
| 60 req/hour | 5,000 req/hour |

### OpenAI API

```bash
# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_BASE_URL=https://api.openai.com/v1

# Azure OpenAI
OPENAI_API_KEY=your-azure-key
OPENAI_BASE_URL=https://your-resource.openai.azure.com

# Local (LM Studio, Ollama)
OPENAI_API_KEY=not-required
OPENAI_BASE_URL=http://localhost:1234/v1
```

---

## Demo Mode

Run without API keys:

```bash
cd scripts
python run_demo_review.py
```

Or use the CLI:

```bash
python pr_reviewer_cli.py review path/to/diff.diff
```

---

## API Documentation

### Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/reviews/from-url` | Create review from GitHub PR |
| POST | `/reviews/from-diff` | Create review from diff |
| GET | `/reviews/{id}` | Get review details |
| GET | `/reviews/{id}/report.md` | Export as Markdown |
| GET | `/reviews/` | List reviews (paginated) |
| GET | `/health` | Health check |

### Example

```bash
# Create review
curl -X POST http://localhost:8000/reviews/from-diff \
  -H "Content-Type: application/json" \
  -d '{"diff_content": "## file.py\n```diff\n+code\n```"}'

# Get review
curl http://localhost:8000/reviews/1

# Export report
curl http://localhost:8000/reviews/1/report.md
```

---

## CLI Tool

```bash
# Review a diff file
python pr_reviewer_cli.py review path/to/diff.diff

# With output
python pr_reviewer_cli.py review path/to/diff.diff -o report.md

# Quick analysis
python pr_reviewer_cli.py analyze -f src/auth.py -l python

# Start API server
python pr_reviewer_cli.py serve --port 8000
```

---

## Agents

### Security Agent (🔒)

**CWE/OWASP Aligned Detection:**

| Category | CWE | Severity |
|----------|-----|----------|
| Hardcoded Secrets | CWE-798 | CRITICAL |
| SQL Injection | CWE-89 | CRITICAL |
| Command Injection | CWE-78 | CRITICAL |
| Path Traversal | CWE-22 | HIGH |
| Unsafe Deserialization | CWE-502 | CRITICAL |
| XSS | CWE-79 | HIGH |
| Weak Crypto | CWE-327 | HIGH |

### Code Quality Agent (📝)

- Complexity analysis (>50 lines, >4 nesting)
- Bare except clauses
- Dead code / TODO without tracking
- Long lines (>120 chars)
- Magic numbers

### Test Coverage Agent (🧪)

- Missing unit tests for new functions
- Untested security-critical code
- Missing edge case coverage
- Weak assertions

### Performance Agent (⚡)

- N+1 query patterns
- Memory leaks (global caches)
- O(n²) string concatenation
- Synchronous I/O in async
- Missing pagination

### Documentation Agent (📚)

- Missing docstrings
- Incomplete parameter docs
- API endpoint documentation
- TODO without explanation

---

## Sample Diffs

| File | Language | Issues |
|------|----------|---------|
| `insecure_flask_app.diff` | Python | SQL injection, command injection, hardcoded secrets |
| `realistic_business_app.diff` | Python | N+1 queries, weak assertions, missing tests |
| `performance_issue.diff` | Python | O(n³) loops, sync I/O, memory leaks |
| `react_frontend.diff` | TypeScript | XSS, CSRF, SSRF |
| `java_spring.diff` | Java | SQL injection, unsafe deserialization |
| `go_backend.diff` | Go | SQL injection, weak crypto, command injection |
| `python_fastapi.diff` | Python | Comprehensive security issues |

---

## Testing

```bash
# Run all tests
cd backend
pytest -v

# With coverage
pytest --cov=app --cov-report=html

# Specific test
pytest tests/unit/test_rule_engine.py -v
```

**Test Statistics:**
- Total: 86 tests
- Unit: 65 tests
- Integration: 21 tests
- Coverage: Core modules fully covered

---

## Roadmap

- [x] Core PR fetching
- [x] Multi-agent review graph
- [x] Rule-based detection engine
- [x] Web dashboard
- [x] Demo mode with 7 sample diffs
- [x] CLI tool
- [x] Docker deployment
- [x] GitHub Actions CI
- [ ] GitHub App integration (auto-comment)
- [ ] WebSocket real-time updates
- [ ] Custom rule configuration
- [ ] Team collaboration features
- [ ] Enterprise SSO

---

## Interview Highlights

### System Design

**Multi-Agent Architecture Benefits:**
1. **Parallel Processing**: Agents run concurrently with `asyncio.gather()`
2. **Specialization**: Focused prompts per domain
3. **Extensibility**: Add new agents easily
4. **Isolation**: Failure in one agent doesn't affect others

### Code Architecture

```python
# Simplified flow
async def review(diff_content: str) -> Report:
    # Parallel agent execution
    results = await asyncio.gather(*[
        agent.review(diff) for agent in agents
    ])

    # Aggregation
    issues = flatten(results)
    deduplicated = deduplicate(issues)
    sorted_issues = sort_by_severity(deduplicated)

    return Report(issues=sorted_issues)
```

### Security Patterns

- **30+ regex patterns** for vulnerability detection
- **CWE/OWASP alignment** for compliance
- **Severity classification** based on impact

### Performance

- **Async-first design** using FastAPI + asyncio
- **Background tasks** for long-running reviews
- **In-memory caching** for response caching
- **Connection pooling** ready (SQLAlchemy)

### Code Quality

- **Full type hints** with Pydantic validation
- **86 pytest tests** with async support
- **Clean separation** of concerns
- **Environment-based config** with Pydantic Settings

---

## License

MIT License - see LICENSE file for details.

## Contributing

Contributions welcome! Please read CONTRIBUTING.md before submitting PRs.
