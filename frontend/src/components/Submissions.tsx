import { useState, useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import apiService from '../services/api';

interface Submission {
  id: number;
  notion_url: string;
  status: string;
  review_comments: string | null;
  retry_count: number;
  max_retries: number;
  created_at: string;
  updated_at: string;
}

function Submissions() {
  const [submissions, setSubmissions] = useState<Submission[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [retrying, setRetrying] = useState<number | null>(null);
  const [copiedId, setCopiedId] = useState<number | null>(null);
  const pollingIntervalRef = useRef<number | null>(null);

  useEffect(() => {
    loadSubmissions();
    
    // Start polling for updates
    startPolling();
    
    // Cleanup polling on unmount
    return () => {
      if (pollingIntervalRef.current) {
        clearInterval(pollingIntervalRef.current);
      }
    };
  }, []);

  // Restart polling when submissions change
  useEffect(() => {
    const hasProcessingSubmissions = submissions.some(s => s.status === 'pending' || s.status === 'processing');
    
    if (hasProcessingSubmissions) {
      // If we have processing submissions and no polling is active, start polling
      if (!pollingIntervalRef.current) {
        startPolling();
      }
    } else {
      // If no processing submissions, stop polling
      if (pollingIntervalRef.current) {
        clearInterval(pollingIntervalRef.current);
        pollingIntervalRef.current = null;
      }
    }
  }, [submissions]);

  const startPolling = () => {
    // Clear any existing interval
    if (pollingIntervalRef.current) {
      clearInterval(pollingIntervalRef.current);
    }
    
    // Poll every 5 seconds for submissions that are still processing
    pollingIntervalRef.current = setInterval(async () => {
      const hasProcessingSubmissions = submissions.some(s => s.status === 'pending' || s.status === 'processing');
      if (hasProcessingSubmissions) {
        try {
          const response = await apiService.getSubmissions();
          setSubmissions(response.data);
        } catch (err) {
          console.error('Polling error:', err);
          // Don't show polling errors to user, just log them
        }
      }
    }, 5000);
  };

  const loadSubmissions = async () => {
    try {
      const response = await apiService.getSubmissions();
      setSubmissions(response.data);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load submissions');
      console.error('Submissions load error:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleRetry = async (submissionId: number) => {
    setRetrying(submissionId);
    try {
      await apiService.retrySubmission(submissionId);
      // Reload submissions to get updated status
      await loadSubmissions();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to retry submission');
      console.error('Retry error:', err);
    } finally {
      setRetrying(null);
    }
  };

  const handleCopyMarkdown = async (submissionId: number, markdown: string) => {
    try {
      await navigator.clipboard.writeText(markdown);
      setCopiedId(submissionId);
      setTimeout(() => setCopiedId(null), 2000); // Reset after 2 seconds
    } catch (err) {
      console.error('Failed to copy to clipboard:', err);
      // Fallback for older browsers
      const textArea = document.createElement('textarea');
      textArea.value = markdown;
      document.body.appendChild(textArea);
      textArea.select();
      document.execCommand('copy');
      document.body.removeChild(textArea);
      setCopiedId(submissionId);
      setTimeout(() => setCopiedId(null), 2000);
    }
  };

  if (loading) {
    return <div>Loading submissions...</div>;
  }

  if (error) {
    return (
      <div className="submissions">
        <div className="submissions-header">
          <h1>Review History</h1>
          <button 
            onClick={loadSubmissions}
            className="refresh-button"
            title="Refresh submissions"
          >
            ↻ Refresh
          </button>
        </div>
        <div className="error-message">
          {error}
        </div>
      </div>
    );
  }

  if (submissions.length === 0) {
    return (
      <div className="submissions">
        <div className="submissions-header">
          <h1>Review History</h1>
          <button 
            onClick={loadSubmissions}
            className="refresh-button"
            title="Refresh submissions"
          >
            ↻ Refresh
          </button>
        </div>
        <p>No submissions yet. Submit a document from the dashboard to get started.</p>
      </div>
    );
  }

  return (
    <div className="submissions">
      <div className="submissions-header">
        <h1>Review History</h1>
        <button 
          onClick={loadSubmissions}
          className="refresh-button"
          title="Refresh submissions"
        >
          ↻ Refresh
        </button>
      </div>
      <div className="submissions-list">
        {submissions.map(submission => (
          <div key={submission.id} className="submission-card">
            <h3>
              <a href={submission.notion_url} target="_blank" rel="noopener noreferrer">
                {submission.notion_url}
              </a>
            </h3>
            <div className="submission-meta">
              <div className={`status-badge status-${submission.status.toLowerCase()}`}>
                {submission.status}
                {(submission.status === 'pending' || submission.status === 'processing') && (
                  <span className="status-indicator"> ●</span>
                )}
              </div>
              <div className="retry-info">
                Attempts: {submission.retry_count}/{submission.max_retries}
              </div>
            </div>
            <p>Created: {new Date(submission.created_at).toLocaleDateString()}</p>
            {(submission.status === 'pending' || submission.status === 'processing') && (
              <p className="last-updated">
                Last updated: {new Date(submission.updated_at).toLocaleTimeString()}
              </p>
            )}
            {submission.review_comments && submission.review_comments.trim() && (
              <details>
                <summary>Review Comments</summary>
                <div className="review-comments-container">
                  <div className="review-comments-actions">
                    <button
                      onClick={() => handleCopyMarkdown(submission.id, submission.review_comments!)}
                      className="copy-button"
                      title="Copy markdown to clipboard"
                    >
                      {copiedId === submission.id ? 'Copied!' : 'Copy Markdown'}
                    </button>
                  </div>
                  <div className="review-comments-content">
                    <ReactMarkdown>{submission.review_comments}</ReactMarkdown>
                  </div>
                </div>
              </details>
            )}
            {submission.status === 'failed' && submission.retry_count < submission.max_retries && (
              <button 
                onClick={() => handleRetry(submission.id)}
                disabled={retrying === submission.id}
                className="retry-button"
              >
                {retrying === submission.id ? 'Retrying...' : 'Retry Review'}
              </button>
            )}
            {submission.status === 'failed' && submission.retry_count >= submission.max_retries && (
              <div className="max-retries-reached">
                Maximum retry attempts reached. Please create a new submission.
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

export default Submissions; 