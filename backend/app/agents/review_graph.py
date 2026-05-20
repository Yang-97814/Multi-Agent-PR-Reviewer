"""Multi-Agent Review Graph - orchestrates all review agents."""
import asyncio
from typing import TypedDict, List, Optional
from app.agents.code_quality import CodeQualityAgent
from app.agents.security import SecurityAgent
from app.agents.test_agent import TestAgent
from app.agents.performance import PerformanceAgent
from app.agents.documentation import DocumentationAgent
from app.agents.aggregator import AggregatorAgent, AggregatedReport
from app.agents.base import ReviewIssue
from app.core.llm import LLMClient


class ReviewGraphState(TypedDict):
    """State maintained throughout the review graph execution."""
    diff_content: str
    pr_title: str
    pr_url: str
    issues: List[ReviewIssue]
    aggregated_report: Optional[AggregatedReport]


class ReviewGraph:
    """Orchestrates parallel execution of multiple review agents."""

    def __init__(self, llm_client: Optional[LLMClient] = None):
        self.llm = llm_client or LLMClient()
        self.agents = {
            "code_quality": CodeQualityAgent(self.llm),
            "security": SecurityAgent(self.llm),
            "test": TestAgent(self.llm),
            "performance": PerformanceAgent(self.llm),
            "documentation": DocumentationAgent(self.llm),
        }
        self.aggregator = AggregatorAgent(self.llm)

    async def run(self, diff_content: str, pr_title: str, pr_url: str) -> AggregatedReport:
        """
        Execute the review graph.

        1. Run all agents in parallel
        2. Collect all issues
        3. Aggregate and deduplicate
        4. Return final report
        """
        agents_list = list(self.agents.values())

        async def run_agent(agent) -> List[ReviewIssue]:
            return await agent.review(diff_content)

        results = await asyncio.gather(
            *[run_agent(agent) for agent in agents_list],
            return_exceptions=True,
        )

        all_issues: List[ReviewIssue] = []
        for result in results:
            if isinstance(result, list):
                all_issues.extend(result)
            elif isinstance(result, Exception):
                pass

        report = await self.aggregator.aggregate(all_issues, pr_title)
        return report

    def get_agent_names(self) -> List[str]:
        """Return list of agent names."""
        return list(self.agents.keys())


def create_review_graph(llm_client: Optional[LLMClient] = None) -> ReviewGraph:
    """Factory function for ReviewGraph."""
    return ReviewGraph(llm_client)
