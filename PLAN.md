# Implementation root for backend: backend/app/
# Implementation Plan for justask-notion

## Project Overview
This project creates a Docker container that allows engineers to submit Notion links for AI-powered security design reviews. The system includes a React frontend with Descope authentication and a Python backend with MCP (Model Context Protocol) integration for Notion document analysis.

## Architecture Overview

```
┌─────────────────┐    ┌─────────────────┐
│   React Frontend│    │  Python Backend │
│   (Port 3000)   │◄──►│   (Port 8000)   │
│                 │    │                 │
│ - Descope Auth  │    │ - FastAPI       │
│ - User Settings │    │ - SQLite/Postgres│
│ - Submission UI │    │ - Notion Tools  │
│                 │    │ - OpenAI Agent  │
└─────────────────┘    └─────────────────┘
```

## Phase 1: Project Structure Setup

### 1.1 Directory Structure
```
── frontend/                 # React application
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── hooks/
│   │   ├── services/
│   │   └── utils/
│   ├── package.json
│   └── Dockerfile
── backend/                  # Python FastAPI server
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── services/
│   │   └── utils/
│   ├── requirements.txt
│   └── Dockerfile

── docker-compose.yml       # Multi-stage build
── .env.example
── README.md
```

### 1.2 Environment Configuration
Create `.env.example` with:
```
# Descope Configuration
DESCOPE_PROJECT_ID=your_descope_project_id
DESCOPE_MANAGEMENT_KEY=your_descope_management_key

# Database Configuration
DATABASE_URL=sqlite:///./app.db
# For PostgreSQL: postgresql://user:password@localhost/dbname

# OpenAI Configuration
OPENAI_API_KEY=your_openai_api_key

# Notion Configuration (optional - for company-wide deployment)
NOTION_API_KEY=your_notion_api_key

# OpenAI Configuration (optional - for company-wide deployment)
OPENAI_API_KEY=your_openai_api_key

# Server Configuration
BACKEND_PORT=8000
FRONTEND_PORT=3000

# Deployment Mode (optional - defaults to multi-tenant)
# Set to "single-tenant" to require all users to use the same API keys
DEPLOYMENT_MODE=multi-tenant
```

## Phase 2: Backend Implementation

### 2.1 Database Models (SQLAlchemy)
```python
# backend/app/models/database.py

class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True)  # Descope user ID
    email = Column(String, unique=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class UserProfile(Base):
    __tablename__ = "user_profiles"
    id = Column(Integer, primary_key=True)
    user_id = Column(String, ForeignKey("users.id"))
    openai_api_key = Column(String, nullable=True)  # Encrypted - only used in multi-tenant mode
    notion_api_key = Column(String, nullable=True)  # Encrypted - only used in multi-tenant mode
    review_prompt = Column(Text, nullable=False, default=DEFAULT_REVIEW_PROMPT)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Submission(Base):
    __tablename__ = "submissions"
    id = Column(Integer, primary_key=True)
    user_id = Column(String, ForeignKey("users.id"))
    notion_url = Column(String, nullable=False)
    page_id = Column(String, nullable=False)
    status = Column(Enum('pending', 'processing', 'completed', 'failed'))
    review_comments = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
```

### 2.2 API Endpoints (FastAPI)
```python
# backend/app/api/routes/

# Authentication
@app.middleware("http")
async def verify_descope_token(request: Request, call_next):
    # Verify Descope JWT token
    pass

# User Profile Management
@app.get("/api/profile")
async def get_profile(user_id: str):
    # Get user profile with encrypted API keys
    # In single-tenant mode, hide API key fields from response
    # Always include the review prompt (user's custom or default)

@app.put("/api/profile")
async def update_profile(user_id: str, profile: UserProfileUpdate):
    # Update user profile (encrypt API keys)
    # In single-tenant mode, ignore API key updates
    # Always allow review prompt updates

@app.get("/api/deployment-config")
async def get_deployment_config():
    # Return deployment mode and whether user keys are required
    return {
        "deployment_mode": api_key_manager.deployment_mode,
        "requires_user_keys": api_key_manager.requires_user_keys(),
        "is_single_tenant": api_key_manager.is_single_tenant(),
        "default_prompt": api_key_manager.get_default_prompt()
    }

# Submission Management
@app.post("/api/submissions")
async def create_submission(user_id: str, notion_url: str):
    # Create new submission and trigger review

@app.get("/api/submissions")
async def get_submissions(user_id: str):
    # Get user's submission history

@app.get("/api/submissions/{submission_id}")
async def get_submission(submission_id: int, user_id: str):
    # Get specific submission details
```

### 2.3 API Key Management Service
```python
# backend/app/services/api_key_manager.py

import os
from typing import Optional
from backend.app.core.security import KeyEncryption

# Default security review prompt
DEFAULT_SECURITY_PROMPT = """
You are a security expert reviewing technical design documents. Your task is to:

1. Read the provided Notion document thoroughly
2. Identify potential security vulnerabilities, risks, and concerns
3. Provide specific, actionable recommendations
4. Add comments directly to the Notion document highlighting issues
5. Generate a comprehensive security review summary

Focus on:
- Authentication and authorization mechanisms
- Data protection and encryption
- Input validation and sanitization
- API security
- Infrastructure security
- Compliance considerations
- Privacy and data handling
- Access control and permissions
- Error handling and logging
- Third-party integrations

Be thorough but constructive in your feedback. Provide specific examples and actionable recommendations for each issue identified.
"""

class APIKeyManager:
    def __init__(self, encryption_key: str):
        self.encryption = KeyEncryption(encryption_key)
        self.deployment_mode = os.environ.get("DEPLOYMENT_MODE", "multi-tenant")
        
        # Company-wide API keys (for single-tenant deployments)
        self.company_notion_key = os.environ.get("NOTION_API_KEY")
        self.company_openai_key = os.environ.get("OPENAI_API_KEY")
        
        # Company-wide default prompt (for single-tenant deployments)
        self.company_default_prompt = os.environ.get("DEFAULT_REVIEW_PROMPT", DEFAULT_SECURITY_PROMPT)
    
    def get_notion_api_key(self, user_profile: Optional[dict] = None) -> str:
        """Get Notion API key based on deployment mode and user profile."""
        if self.deployment_mode == "single-tenant":
            if not self.company_notion_key:
                raise ValueError("NOTION_API_KEY environment variable is required for single-tenant deployment")
            return self.company_notion_key
        else:
            # Multi-tenant mode - use user's personal key
            if not user_profile or not user_profile.get("notion_api_key"):
                raise ValueError("User must provide their own Notion API key")
            return self.encryption.decrypt(user_profile["notion_api_key"])
    
    def get_openai_api_key(self, user_profile: Optional[dict] = None) -> str:
        """Get OpenAI API key based on deployment mode and user profile."""
        if self.deployment_mode == "single-tenant":
            if not self.company_openai_key:
                raise ValueError("OPENAI_API_KEY environment variable is required for single-tenant deployment")
            return self.company_openai_key
        else:
            # Multi-tenant mode - use user's personal key
            if not user_profile or not user_profile.get("openai_api_key"):
                raise ValueError("User must provide their own OpenAI API key")
            return self.encryption.decrypt(user_profile["openai_api_key"])
    
    def is_single_tenant(self) -> bool:
        """Check if deployment is in single-tenant mode."""
        return self.deployment_mode == "single-tenant"
    
    def requires_user_keys(self) -> bool:
        """Check if users need to provide their own API keys."""
        return self.deployment_mode == "multi-tenant"
    
    def get_default_prompt(self) -> str:
        """Get the default review prompt based on deployment mode."""
        if self.deployment_mode == "single-tenant":
            return self.company_default_prompt
        else:
            return DEFAULT_SECURITY_PROMPT
```

### 2.4 Notion Tools Service
```python
# backend/app/services/notion_tools.py

import os
import requests
import urllib.parse
import logging
from typing import Dict, Any

class NotionTools:
    def __init__(self, api_key_manager: APIKeyManager, user_profile: Optional[dict] = None):
        self.api_key_manager = api_key_manager
        self.user_profile = user_profile
        self.notion_version = "2022-06-28"
        self.notion_api_base = "https://api.notion.com/v1"
    
    def _get_notion_api_key(self) -> str:
        """Get the appropriate Notion API key."""
        return self.api_key_manager.get_notion_api_key(self.user_profile)
    
    def notion_headers(self):
        return {
            "Authorization": f"Bearer {self._get_notion_api_key()}",
            "Notion-Version": self.notion_version,
            "Content-Type": "application/json",
        }
        return {
            "Authorization": f"Bearer {self.notion_api_key}",
            "Notion-Version": self.notion_version,
            "Content-Type": "application/json",
        }
    
    async def read_document(self, page_id: str) -> Dict[str, Any]:
        """Read a Notion document (page) and its block children."""
        try:
            # Get page details
            page_url = f"{self.notion_api_base}/pages/{page_id}"
            page_resp = requests.get(page_url, headers=self.notion_headers())
            page_resp.raise_for_status()
            page_data = page_resp.json()
            
            # Get page content
            children_url = f"{self.notion_api_base}/blocks/{page_id}/children"
            children_resp = requests.get(children_url, headers=self.notion_headers())
            children_resp.raise_for_status()
            children_data = children_resp.json()
            
            return {"page": page_data, "children": children_data}
        except Exception as e:
            logging.error(f"Error reading document {page_id}: {e}")
            return {"error": str(e)}
    
    async def add_comment_to_document(self, page_id: str, comment: str) -> Dict[str, Any]:
        """Add a comment to a Notion document (page)."""
        try:
            url = f"{self.notion_api_base}/comments"
            payload = {
                "parent": {"page_id": page_id},
                "rich_text": [{"text": {"content": comment}}]
            }
            resp = requests.post(url, headers=self.notion_headers(), json=payload)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            logging.error(f"Error adding comment to {page_id}: {e}")
            return {"error": str(e)}
    
    def extract_page_id_from_url(self, url: str) -> str:
        """Extract the Notion page ID from a Notion page URL."""
        try:
            # Remove query parameters and fragments
            parsed = urllib.parse.urlparse(url)
            path = parsed.path
            
            # Remove trailing slash if present
            if path.endswith('/'):
                path = path[:-1]
            
            # Get the last path segment
            last_segment = path.split('/')[-1]
            
            # Extract page ID (handles various Notion URL formats)
            if '-' in last_segment:
                undashed = last_segment.replace('-', '')
                if len(undashed) == 32 and all(c in '0123456789abcdefABCDEF' for c in undashed):
                    page_id = undashed
                else:
                    possible = last_segment.split('-')[-1]
                    if len(possible) == 32 and all(c in '0123456789abcdefABCDEF' for c in possible):
                        page_id = possible
                    else:
                        raise ValueError("Could not extract a valid Notion page ID from the provided URL.")
            else:
                if len(last_segment) == 32 and all(c in '0123456789abcdefABCDEF' for c in last_segment):
                    page_id = last_segment
                else:
                    raise ValueError("Could not extract a valid Notion page ID from the provided URL.")
            
            # Normalize to dashed format
            dashed = f"{page_id[0:8]}-{page_id[8:12]}-{page_id[12:16]}-{page_id[16:20]}-{page_id[20:32]}"
            return dashed
        except Exception as e:
            logging.error(f"Error extracting page ID from URL {url}: {e}")
            raise
    
    async def get_comments(self, block_id: str) -> Dict[str, Any]:
        """Get all comments on a Notion page or block."""
        try:
            url = f"{self.notion_api_base}/comments"
            params = {"block_id": block_id}
            resp = requests.get(url, headers=self.notion_headers(), params=params)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            logging.error(f"Error getting comments for {block_id}: {e}")
            return {"error": str(e)}
```

### 2.5 AI Review Service with OpenAI Agent
```python
# backend/app/services/review_service.py

import asyncio
from openai import OpenAI
from agents import Agent, Runner, function_tool
from typing import Dict, Any

class ReviewService:
    def __init__(self, api_key_manager: APIKeyManager, notion_tools: NotionTools, user_profile: Optional[dict] = None):
        self.api_key_manager = api_key_manager
        self.notion_tools = notion_tools
        self.user_profile = user_profile
        
        # Get the appropriate OpenAI API key
        openai_api_key = self.api_key_manager.get_openai_api_key(user_profile)
        self.openai_client = OpenAI(api_key=openai_api_key)
        
    @function_tool
    def read_notion_document(self, page_id: str) -> Dict[str, Any]:
        """Read a Notion document and return its content."""
        return asyncio.run(self.notion_tools.read_document(page_id))
    
    @function_tool
    def add_comment_to_notion(self, page_id: str, comment: str) -> Dict[str, Any]:
        """Add a comment to a Notion document."""
        return asyncio.run(self.notion_tools.add_comment_to_document(page_id, comment))
    
    @function_tool
    def extract_page_id_from_url(self, url: str) -> str:
        """Extract the Notion page ID from a Notion URL."""
        return self.notion_tools.extract_page_id_from_url(url)
    
    async def review_document(self, notion_url: str, custom_prompt: str = None) -> str:
        """Review a Notion document for security issues using OpenAI Agent."""
        try:
            # Extract page ID from URL
            page_id = self.extract_page_id_from_url(notion_url)
            
            # Create OpenAI Agent with Notion tools
            agent = Agent(
                name="Security Review Agent",
                instructions=custom_prompt or self._get_default_prompt(),
                tools=[
                    self.read_notion_document,
                    self.add_comment_to_notion,
                    self.extract_page_id_from_url
                ],
            )
            
            # Run the agent to review the document
            result = await Runner.run(
                agent, 
                input=f"Please review this Notion document for security issues: {notion_url}"
            )
            
            return result.final_output
            
        except Exception as e:
            logging.error(f"Error reviewing document: {e}")
            raise
    
    def _get_default_prompt(self) -> str:
        return """
        You are a security expert reviewing technical design documents. Your task is to:
        
        1. Read the provided Notion document thoroughly
        2. Identify potential security vulnerabilities, risks, and concerns
        3. Provide specific, actionable recommendations
        4. Add comments directly to the Notion document highlighting issues
        5. Generate a comprehensive security review summary
        
        Focus on:
        - Authentication and authorization mechanisms
        - Data protection and encryption
        - Input validation and sanitization
        - API security
        - Infrastructure security
        - Compliance considerations
        
        Be thorough but constructive in your feedback.
        """
```

## Phase 3: Frontend Implementation

### 3.1 React Application Setup
```bash
# Create React app with TypeScript
npx create-react-app frontend --template typescript
cd frontend
npm install @descope/react-sdk react-router-dom axios
```

### 3.2 Descope Integration
```typescript
// frontend/src/App.tsx
import { DescopeProvider } from '@descope/react-sdk';

function App() {
  return (
    <DescopeProvider
      projectId={process.env.REACT_APP_DESCOPE_PROJECT_ID}
      persistTokens={true}
      autoRefresh={true}
    >
      <Router>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route element={<ProtectedRoute />}>
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/settings" element={<Settings />} />
            <Route path="/submissions" element={<Submissions />} />
          </Route>
        </Routes>
      </Router>
    </DescopeProvider>
  );
}
```

### 3.3 Key Components

#### Login Component
```typescript
// frontend/src/components/Login.tsx
import { Descope, useSession } from '@descope/react-sdk';

function Login() {
  const { isAuthenticated } = useSession();
  const navigate = useNavigate();

  useEffect(() => {
    if (isAuthenticated) {
      navigate('/dashboard');
    }
  }, [isAuthenticated, navigate]);

  return (
    <div className="login-container">
      <h1>Security Review Tool</h1>
      <Descope
        flowId="sign-up-or-in"
        onSuccess={(e) => navigate('/dashboard')}
        onError={(e) => console.error('Auth error:', e)}
      />
    </div>
  );
}
```

#### Dashboard Component
```typescript
// frontend/src/components/Dashboard.tsx
function Dashboard() {
  const [notionUrl, setNotionUrl] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async () => {
    setIsSubmitting(true);
    try {
      await submitForReview(notionUrl);
      // Show success message and redirect to submissions
    } catch (error) {
      // Show error message
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="dashboard">
      <h1>Submit Document for Security Review</h1>
      <form onSubmit={handleSubmit}>
        <input
          type="url"
          value={notionUrl}
          onChange={(e) => setNotionUrl(e.target.value)}
          placeholder="Enter Notion document URL"
          required
        />
        <button type="submit" disabled={isSubmitting}>
          {isSubmitting ? 'Submitting...' : 'Submit for Review'}
        </button>
      </form>
    </div>
  );
}
```

#### Settings Component
```typescript
// frontend/src/components/Settings.tsx
function Settings() {
  const [deploymentConfig, setDeploymentConfig] = useState({
    deployment_mode: 'multi-tenant',
    requires_user_keys: true,
    is_single_tenant: false
  });
  
  const [settings, setSettings] = useState({
    openaiApiKey: '',
    notionApiKey: '',
    reviewPrompt: ''
  });

  useEffect(() => {
    // Load deployment configuration
    loadDeploymentConfig();
    // Load user settings
    loadUserSettings();
  }, []);

  const loadDeploymentConfig = async () => {
    try {
      const config = await getDeploymentConfig();
      setDeploymentConfig(config);
      // Set default prompt if user hasn't customized it
      if (!settings.reviewPrompt) {
        setSettings(prev => ({ ...prev, reviewPrompt: config.default_prompt }));
      }
    } catch (error) {
      console.error('Failed to load deployment config:', error);
    }
  };

  const loadUserSettings = async () => {
    try {
      const userSettings = await getProfile();
      setSettings(prev => ({
        ...prev,
        reviewPrompt: userSettings.review_prompt || deploymentConfig.default_prompt || ''
      }));
    } catch (error) {
      console.error('Failed to load user settings:', error);
    }
  };

  const handleSave = async () => {
    // Save settings (API keys will be encrypted on backend)
    // In single-tenant mode, only save the review prompt
    const settingsToSave = deploymentConfig.is_single_tenant 
      ? { reviewPrompt: settings.reviewPrompt }
      : settings;
    await updateProfile(settingsToSave);
  };

  return (
    <div className="settings">
      <h1>Settings</h1>
      
      {deploymentConfig.is_single_tenant && (
        <div className="deployment-notice">
          <p>🔒 Company-wide deployment: API keys are managed centrally.</p>
        </div>
      )}
      
      <form onSubmit={handleSave}>
        {!deploymentConfig.is_single_tenant && (
          <>
            <div>
              <label>OpenAI API Key</label>
              <input
                type="password"
                value={settings.openaiApiKey}
                onChange={(e) => setSettings({...settings, openaiApiKey: e.target.value})}
                placeholder="sk-..."
                required={deploymentConfig.requires_user_keys}
              />
              <small>Your personal OpenAI API key for document reviews</small>
            </div>
            <div>
              <label>Notion API Key</label>
              <input
                type="password"
                value={settings.notionApiKey}
                onChange={(e) => setSettings({...settings, notionApiKey: e.target.value})}
                placeholder="secret_..."
                required={deploymentConfig.requires_user_keys}
              />
              <small>Your personal Notion API key for document access</small>
            </div>
          </>
        )}
        
        <div>
          <label>Review Prompt</label>
          <textarea
            value={settings.reviewPrompt}
            onChange={(e) => setSettings({...settings, reviewPrompt: e.target.value})}
            rows={10}
            placeholder="Customize the security review prompt..."
          />
          <small>
            Customize how the AI reviews your documents for security issues. 
            {deploymentConfig.is_single_tenant && " This prompt can be customized per user even in company-wide deployment."}
          </small>
        </div>
        
        <button type="submit">Save Settings</button>
      </form>
    </div>
  );
}
```

#### Submissions Component
```typescript
// frontend/src/components/Submissions.tsx
function Submissions() {
  const [submissions, setSubmissions] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadSubmissions();
  }, []);

  const loadSubmissions = async () => {
    try {
      const data = await getSubmissions();
      setSubmissions(data);
    } catch (error) {
      console.error('Failed to load submissions:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="submissions">
      <h1>Review History</h1>
      {loading ? (
        <div>Loading...</div>
      ) : (
        <div className="submissions-list">
          {submissions.map(submission => (
            <div key={submission.id} className="submission-card">
              <h3>{submission.notion_url}</h3>
              <p>Status: {submission.status}</p>
              <p>Created: {new Date(submission.created_at).toLocaleDateString()}</p>
              {submission.review_comments && (
                <details>
                  <summary>Review Comments</summary>
                  <pre>{submission.review_comments}</pre>
                </details>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
```

## Phase 4: OpenAI Agent Integration

### 4.1 Agent Configuration
The backend will use OpenAI's Agent framework with the Notion tools defined as function tools:

```python
# backend/app/core/agent_config.py

from agents import Agent, Runner, function_tool
from typing import Dict, Any

class SecurityReviewAgent:
    def __init__(self, api_key_manager: APIKeyManager, notion_tools: NotionTools, user_profile: Optional[dict] = None, custom_prompt: str = None):
        self.api_key_manager = api_key_manager
        self.notion_tools = notion_tools
        self.user_profile = user_profile
        self.prompt = custom_prompt or self._get_default_prompt()
        
    def create_agent(self) -> Agent:
        """Create an OpenAI Agent with Notion tools."""
        return Agent(
            name="Security Review Agent",
            instructions=self.prompt,
            tools=[
                self._read_document_tool,
                self._add_comment_tool,
                self._extract_page_id_tool
            ],
        )
    
    @function_tool
    def _read_document_tool(self, page_id: str) -> Dict[str, Any]:
        """Read a Notion document and return its content."""
        # Create a new NotionTools instance with the user's profile for this specific operation
        user_notion_tools = NotionTools(self.api_key_manager, self.user_profile)
        return asyncio.run(user_notion_tools.read_document(page_id))
    
    @function_tool
    def _add_comment_tool(self, page_id: str, comment: str) -> Dict[str, Any]:
        """Add a comment to a Notion document."""
        # Create a new NotionTools instance with the user's profile for this specific operation
        user_notion_tools = NotionTools(self.api_key_manager, self.user_profile)
        return asyncio.run(user_notion_tools.add_comment_to_document(page_id, comment))
    
    @function_tool
    def _extract_page_id_tool(self, url: str) -> str:
        """Extract the Notion page ID from a Notion URL."""
        # Create a new NotionTools instance with the user's profile for this specific operation
        user_notion_tools = NotionTools(self.api_key_manager, self.user_profile)
        return user_notion_tools.extract_page_id_from_url(url)
    
    def _get_default_prompt(self) -> str:
        return """
        You are a security expert reviewing technical design documents. Your task is to:
        
        1. Read the provided Notion document thoroughly
        2. Identify potential security vulnerabilities, risks, and concerns
        3. Provide specific, actionable recommendations
        4. Add comments directly to the Notion document highlighting issues
        5. Generate a comprehensive security review summary
        
        Focus on:
        - Authentication and authorization mechanisms
        - Data protection and encryption
        - Input validation and sanitization
        - API security
        - Infrastructure security
        - Compliance considerations
        
        Be thorough but constructive in your feedback.
        """
```

## Phase 5: Docker Configuration

### 5.1 Multi-stage Dockerfile
```dockerfile
# Dockerfile
FROM node:18-alpine AS frontend-build
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci --only=production
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim AS backend-build
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./

FROM python:3.11-slim AS final
WORKDIR /app

# Copy built frontend
COPY --from=frontend-build /app/frontend/build ./frontend/build

# Copy backend
COPY --from=backend-build /app/backend ./backend

# Install runtime dependencies
RUN pip install --no-cache-dir fastapi uvicorn

# Copy startup script
COPY start.sh ./
RUN chmod +x start.sh

EXPOSE 8000 3000

CMD ["./start.sh"]
```

### 5.2 Docker Compose
```yaml
# docker-compose.yml
version: '3.8'

services:
  justask-notion:
    build: .
    ports:
      - "3000:3000"  # Frontend
      - "8000:8000"  # Backend API
    environment:
      - DESCOPE_PROJECT_ID=${DESCOPE_PROJECT_ID}
      - DATABASE_URL=${DATABASE_URL}
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - NOTION_API_KEY=${NOTION_API_KEY}
    volumes:
      - ./data:/app/data  # For SQLite database
    restart: unless-stopped
```

## Phase 6: Security Implementation

### 6.1 API Key Encryption
```python
# backend/app/core/security.py
from cryptography.fernet import Fernet
import base64

class KeyEncryption:
    def __init__(self, secret_key: str):
        self.cipher = Fernet(base64.urlsafe_b64encode(secret_key.encode()))
    
    def encrypt(self, data: str) -> str:
        return self.cipher.encrypt(data.encode()).decode()
    
    def decrypt(self, encrypted_data: str) -> str:
        return self.cipher.decrypt(encrypted_data.encode()).decode()
```

### 6.2 Descope Token Verification
```python
# backend/app/core/auth.py
import jwt
import requests

class DescopeAuth:
    def __init__(self, project_id: str, management_key: str):
        self.project_id = project_id
        self.management_key = management_key
    
    def verify_token(self, token: str) -> dict:
        # Verify JWT token with Descope
        # Return user information
        pass
```

## Phase 7: Testing Strategy

### 7.1 Unit Tests
- Backend API endpoints
- Notion tools service
- Database models
- Security functions

### 7.2 Integration Tests
- End-to-end submission flow
- Authentication flow
- OpenAI Agent communication

### 7.3 Frontend Tests
- Component rendering
- User interactions
- API calls

## Phase 8: Deployment

### 8.1 Development Setup
```bash
# Clone and setup
git clone <repository>
cd justask-notion
cp .env.example .env
# Edit .env with your keys

# Run with Docker Compose
docker-compose up --build
```

### 8.2 Production Considerations
- Use PostgreSQL instead of SQLite
- Implement proper logging
- Add health checks
- Configure CORS properly
- Set up monitoring
- Use secrets management
- Configure deployment mode based on environment:
  - Single-tenant: Set `DEPLOYMENT_MODE=single-tenant` and provide company API keys
  - Multi-tenant: Set `DEPLOYMENT_MODE=multi-tenant` (default) and let users provide their own keys

## Implementation Timeline

### Week 1: Foundation
- Set up project structure
- Implement basic database models
- Create Docker configuration

### Week 2: Backend Core
- Implement FastAPI server
- Add authentication middleware
- Create basic API endpoints

### Week 3: OpenAI Agent Integration
- Implement Notion tools service
- Add AI review service with OpenAI Agent
- Test agent communication

### Week 4: Frontend
- Create React application
- Implement Descope integration
- Build core components

### Week 5: Integration & Testing
- Connect frontend to backend
- Implement end-to-end flow
- Add comprehensive testing

### Week 6: Polish & Deploy
- Security hardening
- Performance optimization
- Documentation
- Production deployment

## Success Criteria

1. ✅ Users can authenticate with Descope
2. ✅ Users can submit Notion URLs for review
3. ✅ AI reviews documents and adds comments
4. ✅ Users can view submission history
5. ✅ Users can manage API keys securely (multi-tenant) or use company keys (single-tenant)
6. ✅ Users can customize review prompts
7. ✅ System runs in Docker container
8. ✅ All components communicate properly
9. ✅ Security best practices implemented
10. ✅ Comprehensive error handling
11. ✅ Flexible deployment modes (single-tenant vs multi-tenant)
12. ✅ Proper API key management based on deployment configuration

## Risk Mitigation

1. **Notion API Rate Limits**: Implement retry logic and rate limiting
2. **OpenAI API Costs**: Add usage monitoring and limits
3. **Security**: Encrypt all sensitive data, validate inputs
4. **Performance**: Implement caching for document reads
5. **Scalability**: Design for horizontal scaling with load balancers 