import os
from .security import KeyEncryption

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
        self.company_notion_key = os.environ.get("NOTION_API_KEY")
        self.company_openai_key = os.environ.get("OPENAI_API_KEY")
        self.company_default_prompt = os.environ.get("DEFAULT_REVIEW_PROMPT", DEFAULT_SECURITY_PROMPT)

    def get_notion_api_key(self, user_profile: dict = None) -> str:
        if self.deployment_mode == "single-tenant":
            if not self.company_notion_key:
                raise ValueError("NOTION_API_KEY environment variable is required for single-tenant deployment")
            return self.company_notion_key
        else:
            if not user_profile or not user_profile.get("notion_api_key"):
                raise ValueError("User must provide their own Notion API key")
            return self.encryption.decrypt(user_profile["notion_api_key"])

    def get_openai_api_key(self, user_profile: dict = None) -> str:
        if self.deployment_mode == "single-tenant":
            if not self.company_openai_key:
                raise ValueError("OPENAI_API_KEY environment variable is required for single-tenant deployment")
            return self.company_openai_key
        else:
            if not user_profile or not user_profile.get("openai_api_key"):
                raise ValueError("User must provide their own OpenAI API key")
            return self.encryption.decrypt(user_profile["openai_api_key"])

    def is_single_tenant(self) -> bool:
        return self.deployment_mode == "single-tenant"

    def requires_user_keys(self) -> bool:
        return self.deployment_mode == "multi-tenant"

    def get_default_prompt(self) -> str:
        if self.deployment_mode == "single-tenant":
            return self.company_default_prompt
        else:
            return DEFAULT_SECURITY_PROMPT 