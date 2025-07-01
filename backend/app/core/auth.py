from descope import DescopeClient
from fastapi import HTTPException, Depends, Request
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.database import User
import os

class DescopeAuth:
    def __init__(self, project_id: str):
        self.project_id = project_id
        self.client = DescopeClient(project_id=project_id)

    def validate_session_and_permissions(self, session_token: str) -> dict:
        """Validate session token and optionally check for specific permissions"""
        try:
            # Validate the session token
            jwt_response = self.client.validate_session(session_token=session_token)
            
            # Extract user info from the validated token
            user_id = jwt_response.get("sub")
            email = jwt_response.get("email")
            
            if not user_id:
                raise HTTPException(status_code=401, detail="Invalid user ID in token")
            
            # Check for required permissions if specified in environment
            required_permissions = os.environ.get("REQUIRED_PERMISSIONS")
            if required_permissions:
                # Parse comma-separated permissions
                permissions_list = [perm.strip() for perm in required_permissions.split(",")]
                
                # Validate that the user has all required permissions
                has_permissions = self.client.validate_permissions(
                    jwt_response=jwt_response,
                    permissions=permissions_list
                )
                
                if not has_permissions:
                    raise HTTPException(
                        status_code=403, 
                        detail=f"Insufficient permissions. User must have: {', '.join(permissions_list)}"
                    )
            
            return {
                "user_id": user_id,
                "email": email,
                "permissions": jwt_response.get("permissions", [])
            }
            
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=401, detail=f"Authentication failed: {str(e)}")

def get_current_user(
    request: Request,
    db: Session = Depends(get_db)
):
    """Get current user from cookie-based session token"""
    project_id = os.environ.get("DESCOPE_PROJECT_ID")
    if not project_id:
        raise HTTPException(status_code=500, detail="DESCOPE_PROJECT_ID not configured")
    
    # Try to get token from cookie first (more secure)
    session_token = request.cookies.get("DS")
    
    # Fallback to Authorization header for backward compatibility
    if not session_token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            session_token = auth_header[7:]  # Remove "Bearer " prefix
    
    if not session_token:
        raise HTTPException(status_code=401, detail="No session token found")
    
    auth = DescopeAuth(project_id)
    
    try:
        # Validate session and check permissions
        user_info = auth.validate_session_and_permissions(session_token)
        
        # Check if user exists in our database
        user = db.query(User).filter(User.id == user_info["user_id"]).first()
        
        if not user:
            # Create new user in our database
            user = User(
                id=user_info["user_id"],
                email=user_info["email"]
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        
        return {
            "user_id": user.id,
            "email": user.email,
            "permissions": user_info.get("permissions", [])
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Authentication failed: {str(e)}") 