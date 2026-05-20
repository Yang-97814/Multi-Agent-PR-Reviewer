"""Review agent base class."""
from abc import ABC, abstractmethod
from typing import TypedDict, Optional, List
from app.core.llm import LLMClient


class ReviewIssue(TypedDict):
    """Standardized review issue format."""
    file_path: Optional[str]
    line_number: Optional[int]
    issue: str
    why_it_matters: str
    suggested_fix: str
    severity: str
    agent_name: str


class BaseReviewAgent(ABC):
    """Base class for all review agents."""

    name: str
    system_prompt: str

    def __init__(self, llm_client: Optional[LLMClient] = None):
        self.llm = llm_client or LLMClient()

    @abstractmethod
    async def review(self, diff_content: str) -> List[ReviewIssue]:
        """Review diff content and return issues."""
        pass

    def _build_prompt(self, diff_content: str) -> str:
        """Build review prompt from diff content."""
        return "Review the following code changes:\n\n{}\n\nProvide your analysis in JSON format.".format(
            diff_content
        )


class MockableAgent(ABC):
    """Mixin for agents that can use mock data."""

    def get_mock_issues(self) -> List[ReviewIssue]:
        """Return mock issues for testing."""
        return []
