'use client';

import React, { useState } from 'react';
import { api } from '@/lib/api';

interface PRFormProps {
  onSubmit: (reviewId: number) => void;
}

export function PRForm({ onSubmit }: PRFormProps) {
  const [prUrl, setPrUrl] = useState('');
  const [githubToken, setGithubToken] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setError(null);

    try {
      const response = await api.createReviewFromUrl(
        prUrl,
        githubToken || undefined
      );
      onSubmit(response.id);
      setPrUrl('');
      setGithubToken('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create review');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div>
        <label htmlFor="prUrl" className="block text-sm font-medium text-gray-700 mb-1">
          GitHub PR URL
        </label>
        <input
          type="url"
          id="prUrl"
          value={prUrl}
          onChange={(e) => setPrUrl(e.target.value)}
          placeholder="https://github.com/owner/repo/pull/123"
          required
          className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
        />
      </div>

      <div>
        <label htmlFor="githubToken" className="block text-sm font-medium text-gray-700 mb-1">
          GitHub Token (optional, for higher rate limits)
        </label>
        <input
          type="password"
          id="githubToken"
          value={githubToken}
          onChange={(e) => setGithubToken(e.target.value)}
          placeholder="ghp_..."
          className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
        />
      </div>

      {error && (
        <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
          {error}
        </div>
      )}

      <button
        type="submit"
        disabled={isLoading}
        className="w-full py-2 px-4 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
      >
        {isLoading ? 'Creating Review...' : 'Start Review'}
      </button>
    </form>
  );
}
