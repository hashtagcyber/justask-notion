import { useState, useEffect } from 'react';
import { useSession } from '@descope/react-sdk';
import apiService from '../services/api';

interface DeploymentConfig {
  deployment_mode: string;
  requires_user_keys: boolean;
  is_single_tenant: boolean;
  default_prompt: string;
  max_retry_attempts: number;
}

interface ProfileResponse {
  review_prompt: string;
  deployment_mode: string;
  requires_user_keys: boolean;
  message: string;
  profile_message?: string;
  has_openai_key: boolean;
  has_notion_key: boolean;
  openai_api_key?: string;
  notion_api_key?: string;
}

interface Settings {
  openaiApiKey: string;
  notionApiKey: string;
  reviewPrompt: string;
}

function Settings() {
  const { isAuthenticated, isSessionLoading } = useSession();
  
  const [deploymentConfig, setDeploymentConfig] = useState<DeploymentConfig>({
    deployment_mode: 'multi-tenant',
    requires_user_keys: true,
    is_single_tenant: false,
    default_prompt: '',
    max_retry_attempts: 3
  });

  const [settings, setSettings] = useState<Settings>({
    openaiApiKey: '',
    notionApiKey: '',
    reviewPrompt: ''
  });

  const [profileMessage, setProfileMessage] = useState<string>('');
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  useEffect(() => {
    // Only load settings when auth is ready and user is authenticated
    if (!isSessionLoading && isAuthenticated) {
      loadSettings();
    }
  }, [isSessionLoading, isAuthenticated]);

  const loadSettings = async () => {
    try {
      const [configResponse, profileResponse] = await Promise.all([
        apiService.getDeploymentConfig(),
        apiService.getProfile()
      ]);

      setDeploymentConfig(configResponse.data);
      
      const profile: ProfileResponse = profileResponse.data;
      setProfileMessage(profile.message);
      
      // Use explicit boolean fields from backend instead of parsing message
      setSettings({
        openaiApiKey: profile.has_openai_key ? 'I2h0eWhhcmRlcg==' : '',
        notionApiKey: profile.has_notion_key ? 'I2h0eWhhcmRlcg==' : '',
        reviewPrompt: profile.review_prompt || configResponse.data.default_prompt
      });
    } catch (err) {
      setError('Failed to load settings');
      console.error('Settings load error:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSaving(true);
    setError(null);
    setSuccessMessage(null);

    try {
      // Only include API keys that have been changed from the placeholder
      const updateData: any = {
        review_prompt: settings.reviewPrompt
      };
      
      // Only include API keys if they're not the placeholder value
      if (settings.openaiApiKey !== 'I2h0eWhhcmRlcg==') {
        updateData.openai_api_key = settings.openaiApiKey;
      }
      if (settings.notionApiKey !== 'I2h0eWhhcmRlcg==') {
        updateData.notion_api_key = settings.notionApiKey;
      }
      
      const response = await apiService.updateProfile(updateData);
      
      // Update the profile message from the response
      if (response.data && response.data.profile_message) {
        setProfileMessage(response.data.profile_message);
      }
      
      // Update the settings state with the new key status
      if (response.data) {
        setSettings(prev => ({
          ...prev,
          openaiApiKey: response.data.has_openai_key ? 'I2h0eWhhcmRlcg==' : '',
          notionApiKey: response.data.has_notion_key ? 'I2h0eWhhcmRlcg==' : ''
        }));
      }
      
      setSuccessMessage('Settings saved successfully');
      
      // Clear any previous errors
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save settings');
      setSuccessMessage(null);
    } finally {
      setIsSaving(false);
    }
  };

  if (isLoading) {
    return <div>Loading settings...</div>;
  }

  if (isSessionLoading) {
    return <div>Loading authentication...</div>;
  }

  if (!isAuthenticated) {
    return <div>Please log in to access settings.</div>;
  }

  return (
    <div className="settings">
      <h1>Settings</h1>
      
      {deploymentConfig.is_single_tenant && (
        <div className="deployment-notice">
          <p>🔒 Company-wide deployment: API keys are managed centrally.</p>
        </div>
      )}

      {profileMessage && (
        <div className={`profile-message ${profileMessage.includes('Missing') ? 'warning' : 'info'}`}>
          {profileMessage}
        </div>
      )}

      {error && (
        <div className="error-message">
          {error}
        </div>
      )}

      {successMessage && (
        <div className="success-message">
          {successMessage}
        </div>
      )}

      <form onSubmit={handleSave}>
        {!deploymentConfig.is_single_tenant && (
          <>
            <div className="form-group">
              <label htmlFor="openaiApiKey">OpenAI API Key</label>
              <input
                id="openaiApiKey"
                type="password"
                value={settings.openaiApiKey}
                onChange={(e) => setSettings({...settings, openaiApiKey: e.target.value})}
                placeholder="sk-..."
                required={deploymentConfig.requires_user_keys}
                disabled={isSaving}
              />
              <small>Your personal OpenAI API key for document reviews</small>
            </div>

            <div className="form-group">
              <label htmlFor="notionApiKey">Notion API Key</label>
              <input
                id="notionApiKey"
                type="password"
                value={settings.notionApiKey}
                onChange={(e) => setSettings({...settings, notionApiKey: e.target.value})}
                placeholder="secret_..."
                required={deploymentConfig.requires_user_keys}
                disabled={isSaving}
              />
              <small>Your personal Notion API key for document access</small>
            </div>
          </>
        )}

        <div className="form-group">
          <label htmlFor="reviewPrompt">Review Prompt</label>
          <textarea
            id="reviewPrompt"
            value={settings.reviewPrompt}
            onChange={(e) => setSettings({...settings, reviewPrompt: e.target.value})}
            rows={10}
            placeholder="Customize the security review prompt..."
            disabled={isSaving}
          />
          <small>
            Customize how the AI reviews your documents for security issues. 
            {deploymentConfig.is_single_tenant && " This prompt can be customized per user even in company-wide deployment."}
          </small>
        </div>

        <div className="form-group">
          <label>Configuration</label>
          <div className="config-info">
            <p><strong>Deployment Mode:</strong> {deploymentConfig.deployment_mode}</p>
            <p><strong>Max Retry Attempts:</strong> {deploymentConfig.max_retry_attempts}</p>
            <p><strong>Requires User Keys:</strong> {deploymentConfig.requires_user_keys ? 'Yes' : 'No'}</p>
          </div>
        </div>

        <button type="submit" disabled={isSaving}>
          {isSaving ? 'Saving...' : 'Save Settings'}
        </button>
      </form>
    </div>
  );
}

export default Settings; 