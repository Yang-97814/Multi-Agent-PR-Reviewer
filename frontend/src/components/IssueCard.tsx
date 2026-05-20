'use client';

import React from 'react';
import type { ReviewIssue } from '@/types';
import { Badge } from './Badge';
import { formatDate, getSeverityColor } from '@/lib/utils';
import { AlertTriangle, FileCode, Clock } from 'lucide-react';

interface IssueCardProps {
  issue: ReviewIssue;
}

export function IssueCard({ issue }: IssueCardProps) {
  return (
    <div className="border rounded-lg p-4 hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-yellow-600" />
          <Badge variant={issue.severity as 'critical' | 'high' | 'medium' | 'low'}>
            {issue.severity.toUpperCase()}
          </Badge>
          <span className="text-sm text-gray-500">by {issue.agent_name}</span>
        </div>
      </div>

      <p className="text-gray-900 font-medium mb-2">{issue.issue}</p>

      <div className="space-y-2 text-sm">
        {issue.file_path && (
          <div className="flex items-center gap-2 text-gray-600">
            <FileCode className="w-4 h-4" />
            <span>
              {issue.file_path}
              {issue.line_number && `:${issue.line_number}`}
            </span>
          </div>
        )}

        {issue.why_it_matters && (
          <div className="p-2 bg-blue-50 rounded text-gray-700">
            <strong>Why it matters:</strong> {issue.why_it_matters}
          </div>
        )}

        {issue.suggested_fix && (
          <div className="p-2 bg-green-50 rounded text-gray-700">
            <strong>Suggested fix:</strong> {issue.suggested_fix}
          </div>
        )}
      </div>
    </div>
  );
}
