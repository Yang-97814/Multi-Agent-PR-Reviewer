'use client';

import React from 'react';
import type { Review, ReviewIssue } from '@/types';
import { IssueCard } from './IssueCard';
import { Badge } from './Badge';
import { AlertTriangle, CheckCircle2, Loader2 } from 'lucide-react';

interface ReviewCardProps {
  review: Review;
}

export function ReviewCard({ review }: ReviewCardProps) {
  const statusIcon = {
    pending: <Loader2 className="w-4 h-4 animate-spin" />,
    processing: <Loader2 className="w-4 h-4 animate-spin" />,
    completed: <CheckCircle2 className="w-4 h-4 text-green-600" />,
    failed: <AlertTriangle className="w-4 h-4 text-red-600" />,
  };

  return (
    <div className="border rounded-lg p-4 bg-white">
      <div className="flex items-start justify-between mb-4">
        <div>
          <h3 className="font-semibold text-lg">
            {review.pr_title || `PR #${review.pr_number || 'Unknown'}`}
          </h3>
          <a
            href={review.pr_url}
            target="_blank"
            rel="noopener noreferrer"
            className="text-sm text-blue-600 hover:underline"
          >
            {review.pr_url}
          </a>
        </div>
        <div className="flex items-center gap-2">
          {statusIcon[review.status]}
          <Badge variant={review.status === 'completed' ? 'low' : 'medium'}>
            {review.status}
          </Badge>
        </div>
      </div>

      <div className="grid grid-cols-4 gap-4 mb-4 text-sm">
        <div className="p-2 bg-gray-50 rounded">
          <div className="text-gray-500">Files</div>
          <div className="font-semibold">{review.changed_files_count}</div>
        </div>
        <div className="p-2 bg-green-50 rounded">
          <div className="text-gray-500">Additions</div>
          <div className="font-semibold text-green-600">+{review.additions}</div>
        </div>
        <div className="p-2 bg-red-50 rounded">
          <div className="text-gray-500">Deletions</div>
          <div className="font-semibold text-red-600">-{review.deletions}</div>
        </div>
        <div className="p-2 bg-blue-50 rounded">
          <div className="text-gray-500">Issues</div>
          <div className="font-semibold">{review.summary?.total || 0}</div>
        </div>
      </div>

      {review.summary && (
        <div className="flex gap-2 mb-4">
          {review.summary.critical > 0 && (
            <Badge variant="critical">{review.summary.critical} critical</Badge>
          )}
          {review.summary.high > 0 && (
            <Badge variant="high">{review.summary.high} high</Badge>
          )}
          {review.summary.medium > 0 && (
            <Badge variant="medium">{review.summary.medium} medium</Badge>
          )}
          {review.summary.low > 0 && (
            <Badge variant="low">{review.summary.low} low</Badge>
          )}
        </div>
      )}
    </div>
  );
}
