'use client';

import React, { useState } from 'react';
import type { Review, ReviewIssue } from '@/types';
import { IssueCard } from './IssueCard';
import { Badge } from './Badge';
import { Copy, Download, Filter } from 'lucide-react';
import { copyToClipboard } from '@/lib/utils';

interface ReviewDetailProps {
  review: Review;
}

export function ReviewDetail({ review }: ReviewDetailProps) {
  const [severityFilter, setSeverityFilter] = useState<string>('all');
  const [copied, setCopied] = useState(false);

  const filteredIssues = severityFilter === 'all'
    ? review.issues
    : review.issues.filter((issue) => issue.severity === severityFilter);

  const handleCopyReport = async () => {
    const reportText = generateGitHubComment(review.issues);
    await copyToClipboard(reportText);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownloadMarkdown = () => {
    const report = generateMarkdownReport(review);
    const blob = new Blob([report], { type: 'text/markdown' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `review-${review.id}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold">{review.pr_title || 'Review Details'}</h2>
        <div className="flex gap-2">
          <button
            onClick={handleCopyReport}
            className="flex items-center gap-2 px-3 py-2 border rounded-lg hover:bg-gray-50"
          >
            <Copy className="w-4 h-4" />
            {copied ? 'Copied!' : 'Copy Report'}
          </button>
          <button
            onClick={handleDownloadMarkdown}
            className="flex items-center gap-2 px-3 py-2 border rounded-lg hover:bg-gray-50"
          >
            <Download className="w-4 h-4" />
            Download MD
          </button>
        </div>
      </div>

      <div className="flex gap-2 flex-wrap">
        <button
          onClick={() => setSeverityFilter('all')}
          className={`px-3 py-1 rounded-full text-sm ${
            severityFilter === 'all'
              ? 'bg-blue-600 text-white'
              : 'bg-gray-100 hover:bg-gray-200'
          }`}
        >
          All ({review.issues.length})
        </button>
        {review.summary?.critical > 0 && (
          <button
            onClick={() => setSeverityFilter('critical')}
            className={`px-3 py-1 rounded-full text-sm ${
              severityFilter === 'critical'
                ? 'bg-red-600 text-white'
                : 'bg-red-100 hover:bg-red-200'
            }`}
          >
            Critical ({review.summary.critical})
          </button>
        )}
        {review.summary?.high > 0 && (
          <button
            onClick={() => setSeverityFilter('high')}
            className={`px-3 py-1 rounded-full text-sm ${
              severityFilter === 'high'
                ? 'bg-orange-600 text-white'
                : 'bg-orange-100 hover:bg-orange-200'
            }`}
          >
            High ({review.summary.high})
          </button>
        )}
        {review.summary?.medium > 0 && (
          <button
            onClick={() => setSeverityFilter('medium')}
            className={`px-3 py-1 rounded-full text-sm ${
              severityFilter === 'medium'
                ? 'bg-yellow-600 text-white'
                : 'bg-yellow-100 hover:bg-yellow-200'
            }`}
          >
            Medium ({review.summary.medium})
          </button>
        )}
        {review.summary?.low > 0 && (
          <button
            onClick={() => setSeverityFilter('low')}
            className={`px-3 py-1 rounded-full text-sm ${
              severityFilter === 'low'
                ? 'bg-green-600 text-white'
                : 'bg-green-100 hover:bg-green-200'
            }`}
          >
            Low ({review.summary.low})
          </button>
        )}
      </div>

      <div className="space-y-4">
        {filteredIssues.length === 0 ? (
          <div className="text-center py-12 text-gray-500">
            No issues found for this filter.
          </div>
        ) : (
          filteredIssues.map((issue) => (
            <IssueCard key={issue.id} issue={issue} />
          ))
        )}
      </div>
    </div>
  );
}

function generateGitHubComment(issues: ReviewIssue[]): string {
  const lines = ['## 🔍 Code Review Report\n'];

  for (const severity of ['critical', 'high', 'medium', 'low']) {
    const sevIssues = issues.filter((i) => i.severity === severity);
    if (sevIssues.length === 0) continue;

    const emoji = { critical: '🚨', high: '⚠️', medium: '📝', low: '💡' }[severity];
    lines.push(`### ${emoji} ${severity.toUpperCase()} (${sevIssues.length})\n');

    for (const issue of sevIssues) {
      const location = issue.file_path
        ? `${issue.file_path}${issue.line_number ? `:${issue.line_number}` : ''}`
        : 'Unknown';
      lines.push(`**${location}**`);
      lines.push(`- ${issue.issue}`);
      if (issue.why_it_matters) lines.push(`  - *Why*: ${issue.why_it_matters}`);
      if (issue.suggested_fix) lines.push(`  - *Fix*: ${issue.suggested_fix}`);
      lines.push('');
    }
  }

  if (issues.length === 0) {
    lines.push('✅ Looking good! No issues found.\n');
  }

  return lines.join('\n');
}

function generateMarkdownReport(review: Review): string {
  const lines = [
    `# Code Review Report: ${review.pr_title || 'Unknown'}`,
    '',
    `**PR**: ${review.pr_url}`,
    '',
    '## Summary',
    '',
    '| Severity | Count |',
    '|----------|-------|',
  ];

  if (review.summary) {
    for (const sev of ['critical', 'high', 'medium', 'low'] as const) {
      const count = review.summary[sev];
      if (count > 0) {
        lines.push(`| ${sev.toUpperCase()} | ${count} |`);
      }
    }
  }

  lines.push('', '## Detailed Issues', '');

  for (const issue of review.issues) {
    const location = issue.file_path
      ? `${issue.file_path}${issue.line_number ? `:${issue.line_number}` : ''}`
      : 'Unknown';
    lines.push(`### \`${location}\``);
    lines.push('');
    lines.push(`**Severity**: ${issue.severity.toUpperCase()}`);
    lines.push(`**Agent**: ${issue.agent_name}`);
    lines.push(`**Issue**: ${issue.issue}`);
    if (issue.why_it_matters) lines.push(`**Why it matters**: ${issue.why_it_matters}`);
    if (issue.suggested_fix) lines.push(`**Suggested fix**: ${issue.suggested_fix}`);
    lines.push('');
    lines.push('---');
    lines.push('');
  }

  lines.push('*Generated by Multi-Agent PR Reviewer*');
  return lines.join('\n');
}
