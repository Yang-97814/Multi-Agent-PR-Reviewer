export type Severity = 'critical' | 'high' | 'medium' | 'low';

export type ReviewStatus = 'pending' | 'processing' | 'completed' | 'failed';

export interface ReviewIssue {
  id: number;
  agent_name: string;
  file_path: string | null;
  line_number: number | null;
  issue: string;
  why_it_matters: string | null;
  suggested_fix: string | null;
  severity: Severity;
  created_at: string;
}

export interface ReviewSummary {
  total: number;
  critical: number;
  high: number;
  medium: number;
  low: number;
}

export interface Review {
  id: number;
  pr_url: string;
  pr_title: string | null;
  pr_number: number | null;
  repo_owner: string;
  repo_name: string;
  status: ReviewStatus;
  error_message: string | null;
  additions: number;
  deletions: number;
  changed_files_count: number;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
  summary: ReviewSummary | null;
  issues: ReviewIssue[];
}

export interface CreateReviewResponse {
  id: number;
  status: ReviewStatus;
  message: string;
}

export interface HealthStatus {
  status: string;
  version: string;
  llm_configured: boolean;
  mock_mode: boolean;
}
