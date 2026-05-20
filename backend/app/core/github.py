"""GitHub API client for fetching PR data."""
import httpx
from typing import NamedTuple, List, Dict, Optional, Tuple
from urllib.parse import urlparse

from app.core.config import get_settings


class PRInfo(NamedTuple):
    """Pull Request information."""
    title: str
    number: int
    state: str
    additions: int
    deletions: int
    changed_files: List[dict]
    diff_content: str
    body: Optional[str]
    user_login: str
    userAvatarUrl: Optional[str]


class GitHubClient:
    """GitHub REST API client."""

    BASE_URL = "https://api.github.com"

    def __init__(self, token: Optional[str] = None):
        settings = get_settings()
        self.token = token or settings.GITHUB_TOKEN
        self.headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "Multi-Agent-PR-Reviewer",
        }
        if self.token:
            self.headers["Authorization"] = "token {}".format(self.token)

    def parse_pr_url(self, url: str) -> Tuple[str, str, int]:
        """Parse GitHub PR URL into owner, repo, and PR number."""
        parsed = urlparse(url)
        parts = parsed.path.strip("/").split("/")

        if len(parts) < 4 or parts[2] != "pull":
            raise ValueError("Invalid PR URL: {}".format(url))

        owner = parts[0]
        repo = parts[1]
        pr_number = int(parts[3])

        return owner, repo, pr_number

    async def get_pr(self, url: str) -> PRInfo:
        """Fetch PR information from GitHub API."""
        owner, repo, pr_number = self.parse_pr_url(url)

        async with httpx.AsyncClient(timeout=30.0) as client:
            pr_response = await client.get(
                "{}/repos/{}/{}/pulls/{}".format(
                    self.BASE_URL, owner, repo, pr_number
                ),
                headers=self.headers,
            )
            pr_response.raise_for_status()
            pr_data = pr_response.json()

            files_response = await client.get(
                "{}/repos/{}/{}/pulls/{}/files".format(
                    self.BASE_URL, owner, repo, pr_number
                ),
                headers=self.headers,
            )
            files_response.raise_for_status()
            files_data = files_response.json()

        diff_content = self._generate_diff_content(files_data)

        return PRInfo(
            title=pr_data["title"],
            number=pr_data["number"],
            state=pr_data["state"],
            additions=pr_data.get("additions", 0),
            deletions=pr_data.get("deletions", 0),
            changed_files=files_data,
            diff_content=diff_content,
            body=pr_data.get("body"),
            user_login=pr_data["user"]["login"],
            userAvatarUrl=pr_data["user"].get("avatar_url"),
        )

    def _generate_diff_content(self, files_data: List[dict]) -> str:
        """Generate unified diff content from files data."""
        diff_lines = []
        for file_info in files_data:
            filename = file_info["filename"]
            status = file_info["status"]
            additions = file_info.get("additions", 0)
            deletions = file_info.get("deletions", 0)
            patch = file_info.get("patch", "")

            diff_lines.append(
                "## {} ({}, +{}/-{})".format(filename, status, additions, deletions)
            )
            diff_lines.append("```diff")
            diff_lines.append(patch if patch else "(binary or unsupported)")
            diff_lines.append("```")
            diff_lines.append("")

        return "\n".join(diff_lines)

    async def get_pr_comments(self, url: str) -> List[dict]:
        """Fetch PR review comments."""
        owner, repo, pr_number = self.parse_pr_url(url)

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                "{}/repos/{}/{}/pulls/{}/comments".format(
                    self.BASE_URL, owner, repo, pr_number
                ),
                headers=self.headers,
            )
            response.raise_for_status()
            return response.json()
