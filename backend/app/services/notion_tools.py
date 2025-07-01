import requests
import urllib.parse
import logging
from typing import Dict, Any, Optional
from app.core.api_key_manager import APIKeyManager

class NotionTools:
    def __init__(self, api_key_manager: APIKeyManager, user_profile: Optional[dict] = None):
        self.api_key_manager = api_key_manager
        self.user_profile = user_profile
        self.notion_version = "2022-06-28"
        self.notion_api_base = "https://api.notion.com/v1"

    def _get_notion_api_key(self) -> str:
        return self.api_key_manager.get_notion_api_key(self.user_profile)

    def notion_headers(self):
        return {
            "Authorization": f"Bearer {self._get_notion_api_key()}",
            "Notion-Version": self.notion_version,
            "Content-Type": "application/json",
        }

    def read_document(self, page_id: str) -> Dict[str, Any]:
        try:
            page_url = f"{self.notion_api_base}/pages/{page_id}"
            page_resp = requests.get(page_url, headers=self.notion_headers())
            page_resp.raise_for_status()
            page_data = page_resp.json()
            children_url = f"{self.notion_api_base}/blocks/{page_id}/children"
            children_resp = requests.get(children_url, headers=self.notion_headers())
            children_resp.raise_for_status()
            children_data = children_resp.json()
            return {"page": page_data, "children": children_data}
        except Exception as e:
            logging.error(f"Error reading document {page_id}: {e}")
            return {"error": str(e)}

    def add_comment_to_document(self, page_id: str, comment: str) -> Dict[str, Any]:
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
        try:
            parsed = urllib.parse.urlparse(url)
            path = parsed.path
            if path.endswith('/'):
                path = path[:-1]
            last_segment = path.split('/')[-1]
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
            dashed = f"{page_id[0:8]}-{page_id[8:12]}-{page_id[12:16]}-{page_id[16:20]}-{page_id[20:32]}"
            return dashed
        except Exception as e:
            logging.error(f"Error extracting page ID from URL {url}: {e}")
            raise

    def get_comments(self, block_id: str) -> Dict[str, Any]:
        try:
            url = f"{self.notion_api_base}/comments"
            params = {"block_id": block_id}
            resp = requests.get(url, headers=self.notion_headers(), params=params)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            logging.error(f"Error getting comments for {block_id}: {e}")
            return {"error": str(e)} 