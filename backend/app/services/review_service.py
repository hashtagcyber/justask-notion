import asyncio
from openai import OpenAI
from agents import Agent, Runner, function_tool, set_default_openai_key
from typing import Dict, Any, Optional
from app.services.notion_tools import NotionTools
from app.core.api_key_manager import APIKeyManager
import logging

logger = logging.getLogger(__name__)

class ReviewService:
    def __init__(self, api_key_manager: APIKeyManager, user_profile: Optional[dict] = None):
        self.api_key_manager = api_key_manager
        self.user_profile = user_profile
        self.notion_tools = NotionTools(api_key_manager, user_profile)
        self.openai_api_key = self.api_key_manager.get_openai_api_key(user_profile)

    def _read_notion_document(self, page_id: str) -> Dict[str, Any]:
        """Read a Notion document and return its content"""
        try:
            result = self.notion_tools.read_document(page_id)
            if "error" in result:
                return {"error": f"Failed to read document: {result['error']}"}
            return {"success": True, "content": result}
        except Exception as e:
            return {"error": f"Exception reading document: {str(e)}"}

    def _add_comment_to_notion(self, page_id: str, comment: str) -> Dict[str, Any]:
        """Add a comment to a Notion document"""
        try:
            result = self.notion_tools.add_comment_to_document(page_id, comment)
            if "error" in result:
                return {"error": f"Failed to add comment: {result['error']}"}
            return {"success": True, "comment_id": result.get("id")}
        except Exception as e:
            return {"error": f"Exception adding comment: {str(e)}"}

    def _extract_page_id_from_url(self, url: str) -> str:
        """Extract the page ID from a Notion URL"""
        try:
            return self.notion_tools.extract_page_id_from_url(url)
        except Exception as e:
            return f"Error extracting page ID: {str(e)}"

    async def review_document(self, notion_url: str, custom_prompt: Optional[str] = None) -> str:
        """Review a Notion document for security issues"""
        try:
            # Extract page ID first using the internal method
            page_id = self._extract_page_id_from_url(notion_url)
            if page_id.startswith("Error"):
                return f"Failed to extract page ID from URL: {page_id}"
            
            # Create function tools for the agent with logging
            @function_tool
            def read_notion_document(page_id: str) -> Dict[str, Any]:
                """Read a Notion document and return its content"""
                logger.info(f"Agent calling tool: read_notion_document with page_id: {page_id}")
                result = self._read_notion_document(page_id)
                logger.info(f"Tool read_notion_document result: {'success' if 'success' in result else 'error'}")
                return result

            @function_tool
            def add_comment_to_notion(page_id: str, comment: str) -> Dict[str, Any]:
                """Add a comment to a Notion document"""
                logger.info(f"Agent calling tool: add_comment_to_notion with page_id: {page_id}, comment_length: {len(comment)}")
                result = self._add_comment_to_notion(page_id, comment)
                logger.info(f"Tool add_comment_to_notion result: {'success' if 'success' in result else 'error'}")
                return result

            @function_tool
            def extract_page_id_from_url(url: str) -> str:
                """Extract the page ID from a Notion URL"""
                logger.info(f"Agent calling tool: extract_page_id_from_url with url: {url}")
                result = self._extract_page_id_from_url(url)
                logger.info(f"Tool extract_page_id_from_url result: {'success' if not result.startswith('Error') else 'error'}")
                return result
            
            # Create the agent with enhanced instructions
            instructions = custom_prompt or self.api_key_manager.get_default_prompt()
            enhanced_instructions = f"""
{instructions}

IMPORTANT INSTRUCTIONS:
1. First read the document thoroughly using the read_notion_document tool. Keep track of the page id and any concerns you have.
2. Analyze the content for security vulnerabilities, risks, and concerns
3. Add specific, actionable comments directly to the Notion document using the add_comment_to_notion tool
4. Provide a comprehensive summary of your findings
5. Be thorough but constructive in your feedback
6. Focus on practical, actionable recommendations
7. CRITICAL: you must use the add_comment_to_notion tool to add comments to the Notion document for each security issue you find
Please proceed with the security review of: {notion_url}
"""
            set_default_openai_key(self.openai_api_key)
            agent = Agent(
                name="Security Review Agent",
                instructions=enhanced_instructions,
                tools=[
                    read_notion_document,
                    add_comment_to_notion,
                    extract_page_id_from_url
                ],
            )
            
            logger.info(f"Starting security review for URL: {notion_url}")
            
            # Run the agent
            result = await Runner.run(
                agent,
                input=f"Please conduct a comprehensive security review of this Notion document: {notion_url}"
            )
            
            logger.info(f"Security review completed for URL: {notion_url}")
            return result.final_output
            
        except Exception as e:
            logger.error(f"Review failed for {notion_url}: {str(e)}")
            return f"Review failed with error: {str(e)}" 