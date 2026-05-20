import type { Review, CreateReviewResponse, HealthStatus } from '@/types';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

async function fetchApi<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
    throw new Error(error.detail || `API error: ${response.status}`);
  }

  return response.json();
}

export const api = {
  async createReviewFromUrl(prUrl: string, githubToken?: string): Promise<CreateReviewResponse> {
    return fetchApi<CreateReviewResponse>('/reviews/from-url', {
      method: 'POST',
      body: JSON.stringify({ pr_url: prUrl, github_token: githubToken }),
    });
  },

  async createReviewFromDiff(
    diffContent: string,
    prTitle: string,
    repoOwner: string = 'local',
    repoName: string = 'review'
  ): Promise<CreateReviewResponse> {
    return fetchApi<CreateReviewResponse>('/reviews/from-diff', {
      method: 'POST',
      body: JSON.stringify({
        diff_content: diffContent,
        pr_title: prTitle,
        repo_owner: repoOwner,
        repo_name: repoName,
      }),
    });
  },

  async getReview(id: number): Promise<Review> {
    return fetchApi<Review>(`/reviews/${id}`);
  },

  async listReviews(page: number = 1, pageSize: number = 10, status?: string): Promise<{
    reviews: Review[];
    total: number;
    page: number;
    page_size: number;
  }> {
    const params = new URLSearchParams({
      page: page.toString(),
      page_size: pageSize.toString(),
    });
    if (status) params.append('status', status);
    return fetchApi(`/reviews/?${params.toString()}`);
  },

  async getHealth(): Promise<HealthStatus> {
    return fetchApi<HealthStatus>('/health');
  },

  async getReport(id: number): Promise<{ report: string }> {
    return fetchApi(`/reviews/${id}/report.md`);
  },
};
