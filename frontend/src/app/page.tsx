'use client';

import React, { useState, useEffect, useCallback } from 'react';
import { api } from '@/lib/api';
import { PRForm } from '@/components/PRForm';
import { ReviewCard } from '@/components/ReviewCard';
import { ReviewDetail } from '@/components/ReviewDetail';
import type { Review, HealthStatus } from '@/types';
import { Github, RefreshCw, AlertCircle, CheckCircle } from 'lucide-react';

export default function Home() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [reviews, setReviews] = useState<Review[]>([]);
  const [selectedReview, setSelectedReview] = useState<Review | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchHealth = useCallback(async () => {
    try {
      const status = await api.getHealth();
      setHealth(status);
    } catch (err) {
      setHealth(null);
    }
  }, []);

  const fetchReviews = useCallback(async () => {
    try {
      const response = await api.listReviews(1, 10);
      setReviews(response.reviews);
    } catch (err) {
      console.error('Failed to fetch reviews:', err);
    }
  }, []);

  const pollReview = useCallback(async (reviewId: number) => {
    setIsLoading(true);
    setError(null);

    const maxAttempts = 60;
    let attempts = 0;

    const poll = async () => {
      try {
        const review = await api.getReview(reviewId);
        if (review.status === 'completed' || review.status === 'failed') {
          await fetchReviews();
          if (review.status === 'completed') {
            setSelectedReview(review);
          } else {
            setError(review.error_message || 'Review failed');
          }
          setIsLoading(false);
          return;
        }
        attempts++;
        if (attempts < maxAttempts) {
          setTimeout(poll, 2000);
        } else {
          setError('Review timed out');
          setIsLoading(false);
        }
      } catch (err) {
        attempts++;
        if (attempts < maxAttempts) {
          setTimeout(poll, 2000);
        }
      }
    };

    await poll();
  }, [fetchReviews]);

  const handleCreateReview = useCallback((reviewId: number) => {
    pollReview(reviewId);
  }, [pollReview]);

  useEffect(() => {
    fetchHealth();
    fetchReviews();
    const interval = setInterval(fetchHealth, 30000);
    return () => clearInterval(interval);
  }, [fetchHealth, fetchReviews]);

  return (
    <div className="min-h-screen">
      <header className="bg-white border-b">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Github className="w-8 h-8" />
              <h1 className="text-2xl font-bold">Multi-Agent PR Reviewer</h1>
            </div>
            <div className="flex items-center gap-4">
              {health && (
                <div className="flex items-center gap-2 text-sm">
                  {health.mock_mode ? (
                    <>
                      <AlertCircle className="w-4 h-4 text-yellow-500" />
                      <span>Mock Mode</span>
                    </>
                  ) : (
                    <>
                      <CheckCircle className="w-4 h-4 text-green-500" />
                      <span>LLM Connected</span>
                    </>
                  )}
                </div>
              )}
              <button
                onClick={() => {
                  fetchHealth();
                  fetchReviews();
                }}
                className="p-2 hover:bg-gray-100 rounded-lg"
              >
                <RefreshCw className="w-5 h-5" />
              </button>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-8">
        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg text-red-700">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          <div className="lg:col-span-1 space-y-6">
            <div className="bg-white rounded-lg border p-6">
              <h2 className="text-lg font-semibold mb-4">Start New Review</h2>
              <PRForm onSubmit={handleCreateReview} />
              {isLoading && (
                <div className="mt-4 p-3 bg-blue-50 rounded-lg text-blue-700 text-sm">
                  Processing review... This may take a minute.
                </div>
              )}
            </div>

            <div className="bg-white rounded-lg border p-6">
              <h2 className="text-lg font-semibold mb-4">Recent Reviews</h2>
              <div className="space-y-3">
                {reviews.length === 0 ? (
                  <p className="text-gray-500 text-sm">No reviews yet</p>
                ) : (
                  reviews.map((review) => (
                    <button
                      key={review.id}
                      onClick={() => setSelectedReview(review)}
                      className={`w-full text-left p-3 rounded-lg border transition-colors ${
                        selectedReview?.id === review.id
                          ? 'border-blue-500 bg-blue-50'
                          : 'hover:bg-gray-50'
                      }`}
                    >
                      <div className="font-medium text-sm truncate">
                        {review.pr_title || `PR #${review.pr_number || review.id}`}
                      </div>
                      <div className="text-xs text-gray-500">
                        {review.status} · {review.summary?.total || 0} issues
                      </div>
                    </button>
                  ))
                )}
              </div>
            </div>
          </div>

          <div className="lg:col-span-2">
            {selectedReview ? (
              <ReviewDetail review={selectedReview} />
            ) : (
              <div className="bg-white rounded-lg border p-12 text-center text-gray-500">
                <p>Select a review or create a new one to get started</p>
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
