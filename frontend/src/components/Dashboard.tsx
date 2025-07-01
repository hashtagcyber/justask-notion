import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import apiService from '../services/api';

function Dashboard() {
  const [notionUrl, setNotionUrl] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);
    setError(null);

    try {
      const response = await apiService.createSubmission({ notion_url: notionUrl });
      console.log('Submission created:', response.data);
      // Redirect to submissions page after successful submission
      navigate('/submissions');
    } catch (err: any) {
      // Handle specific error cases
      if (err.response?.status === 400) {
        const errorMessage = err.response.data?.detail || err.message;
        if (errorMessage.includes('API keys') || errorMessage.includes('Profile not configured')) {
          setError(`${errorMessage} Please configure your API keys in Settings first.`);
        } else {
          setError(errorMessage);
        }
      } else {
        setError(err instanceof Error ? err.message : 'Failed to submit document for review');
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="dashboard">
      <h1>Submit Document for Security Review</h1>
      <p className="dashboard-description">
        Paste a Notion document URL below to start an AI-powered security review. 
        The review will be processed in the background and you can track its progress in the Submissions page.
      </p>
      
      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label htmlFor="notionUrl">Notion Document URL</label>
          <input
            id="notionUrl"
            type="url"
            value={notionUrl}
            onChange={(e) => setNotionUrl(e.target.value)}
            placeholder="https://notion.so/your-document-page-id"
            required
            disabled={isSubmitting}
          />
          <small>
            Make sure your Notion document is publicly accessible or you have the correct API key configured.
          </small>
        </div>

        {error && (
          <div className="error-message">
            {error}
          </div>
        )}

        <button type="submit" disabled={isSubmitting}>
          {isSubmitting ? 'Submitting...' : 'Submit for Review'}
        </button>
      </form>
    </div>
  );
}

export default Dashboard; 