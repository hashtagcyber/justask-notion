from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Request
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.database import User, UserProfile, Submission
from app.core.api_key_manager import APIKeyManager
from app.core.auth import get_current_user
from slowapi import Limiter
from slowapi.util import get_remote_address
import os
from datetime import datetime
import asyncio

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)

# Initialize APIKeyManager with a static secret for now (should be from env)
api_key_manager = APIKeyManager(encryption_key=os.environ.get("SECRET_KEY", "dev_secret_key_1234567890123456"))

# Configuration
MAX_RETRY_ATTEMPTS = int(os.environ.get("MAX_RETRY_ATTEMPTS", "3"))

@router.get("/profile")
async def get_profile(db: Session = Depends(get_db), user=Depends(get_current_user)):
    user_obj = db.query(User).filter(User.id == user["user_id"]).first()
    if not user_obj:
        raise HTTPException(status_code=404, detail="User not found")
    
    profile = db.query(UserProfile).filter(UserProfile.user_id == user["user_id"]).first()
    
    response = {
        "review_prompt": profile.review_prompt if profile else api_key_manager.get_default_prompt(),
        "deployment_mode": api_key_manager.deployment_mode,
        "requires_user_keys": api_key_manager.requires_user_keys()
    }
    
    if not profile:
        # No profile exists yet
        if api_key_manager.requires_user_keys():
            response["message"] = "Profile not found. Please configure your API keys."
            response["has_openai_key"] = False
            response["has_notion_key"] = False
        else:
            response["message"] = "Profile not found. Using company-wide configuration."
            response["has_openai_key"] = True  # Company-wide keys available
            response["has_notion_key"] = True  # Company-wide keys available
        return response
    
    # Profile exists - check for missing API keys in multi-tenant mode
    if api_key_manager.requires_user_keys():
        missing_keys = []
        has_openai_key = profile.openai_api_key is not None and profile.openai_api_key.strip() != ""
        has_notion_key = profile.notion_api_key is not None and profile.notion_api_key.strip() != ""
        
        # Debug logging
        print(f"DEBUG GET: Profile ID: {profile.id}")
        print(f"DEBUG GET: OpenAI key exists: {has_openai_key}")
        print(f"DEBUG GET: Notion key exists: {has_notion_key}")
        print(f"DEBUG GET: OpenAI key length: {len(profile.openai_api_key) if profile.openai_api_key else 0}")
        print(f"DEBUG GET: Notion key length: {len(profile.notion_api_key) if profile.notion_api_key else 0}")
        
        if not has_notion_key:
            missing_keys.append("Notion API key")
        if not has_openai_key:
            missing_keys.append("OpenAI API key")
        
        if missing_keys:
            response["message"] = f"Missing required API keys: {', '.join(missing_keys)}"
        else:
            response["message"] = "Profile configured with all required API keys"
        
        response["has_openai_key"] = has_openai_key
        response["has_notion_key"] = has_notion_key
    else:
        response["message"] = "Using company-wide API keys (single-tenant mode)"
        response["has_openai_key"] = True  # Company-wide keys available
        response["has_notion_key"] = True  # Company-wide keys available
    
    return response

@router.put("/profile")
@limiter.limit("4/minute")
async def update_profile(request: Request, data: dict, db: Session = Depends(get_db), user=Depends(get_current_user)):
    profile = db.query(UserProfile).filter(UserProfile.user_id == user["user_id"]).first()
    if not profile:
        # Create new profile with all provided data
        profile = UserProfile(user_id=user["user_id"], review_prompt=data.get("review_prompt", api_key_manager.get_default_prompt()))
        
        # Set API keys if provided and in multi-tenant mode
        if api_key_manager.requires_user_keys():
            if "openai_api_key" in data:
                profile.openai_api_key = api_key_manager.encryption.encrypt(data["openai_api_key"])
            if "notion_api_key" in data:
                profile.notion_api_key = api_key_manager.encryption.encrypt(data["notion_api_key"])
        
        db.add(profile)
    else:
        # Update existing profile
        if "review_prompt" in data:
            profile.review_prompt = data["review_prompt"]
        if api_key_manager.requires_user_keys():
            if "openai_api_key" in data:
                profile.openai_api_key = api_key_manager.encryption.encrypt(data["openai_api_key"])
            if "notion_api_key" in data:
                profile.notion_api_key = api_key_manager.encryption.encrypt(data["notion_api_key"])
    
    # Commit the changes first
    db.commit()
    db.refresh(profile)  # Refresh to get the updated values
    
    # Return updated profile information similar to get_profile
    response = {
        "message": "Profile updated",
        "review_prompt": profile.review_prompt,
        "deployment_mode": api_key_manager.deployment_mode,
        "requires_user_keys": api_key_manager.requires_user_keys()
    }
    
    # Check for missing API keys in multi-tenant mode
    if api_key_manager.requires_user_keys():
        missing_keys = []
        has_openai_key = profile.openai_api_key is not None and profile.openai_api_key.strip() != ""
        has_notion_key = profile.notion_api_key is not None and profile.notion_api_key.strip() != ""
        
        # Debug logging
        print(f"DEBUG PUT: Profile ID: {profile.id}")
        print(f"DEBUG PUT: OpenAI key exists: {has_openai_key}")
        print(f"DEBUG PUT: Notion key exists: {has_notion_key}")
        print(f"DEBUG PUT: OpenAI key length: {len(profile.openai_api_key) if profile.openai_api_key else 0}")
        print(f"DEBUG PUT: Notion key length: {len(profile.notion_api_key) if profile.notion_api_key else 0}")
        
        # Additional validation: try to decrypt and validate the keys
        if has_openai_key:
            try:
                decrypted_openai_key = api_key_manager.encryption.decrypt(profile.openai_api_key)
                print(f"DEBUG PUT: Decrypted OpenAI key starts with: {decrypted_openai_key[:10] if decrypted_openai_key else 'None'}")
                if not decrypted_openai_key or not decrypted_openai_key.startswith("sk-"):
                    has_openai_key = False
                    print(f"DEBUG PUT: OpenAI key validation failed")
            except Exception as e:
                has_openai_key = False
                print(f"DEBUG PUT: OpenAI key decryption failed: {e}")
        
        if has_notion_key:
            try:
                decrypted_notion_key = api_key_manager.encryption.decrypt(profile.notion_api_key)
                print(f"DEBUG PUT: Decrypted Notion key starts with: {decrypted_notion_key[:10] if decrypted_notion_key else 'None'}")
                if not decrypted_notion_key or not decrypted_notion_key.startswith("secret_"):
                    has_notion_key = False
                    print(f"DEBUG PUT: Notion key validation failed")
            except Exception as e:
                has_notion_key = False
                print(f"DEBUG PUT: Notion key decryption failed: {e}")
        
        print(f"DEBUG PUT: Final has_openai_key: {has_openai_key}")
        print(f"DEBUG PUT: Final has_notion_key: {has_notion_key}")
        
        if not has_notion_key:
            missing_keys.append("Notion API key")
        if not has_openai_key:
            missing_keys.append("OpenAI API key")
        
        if missing_keys:
            response["profile_message"] = f"Missing required API keys: {', '.join(missing_keys)}. You need both keys to create submissions."
        else:
            response["profile_message"] = "Profile configured with all required API keys"
        
        response["has_openai_key"] = has_openai_key
        response["has_notion_key"] = has_notion_key
    else:
        response["profile_message"] = "Using company-wide API keys (single-tenant mode)"
        response["has_openai_key"] = True  # Company-wide keys available
        response["has_notion_key"] = True  # Company-wide keys available
    
    return response

@router.get("/deployment-config")
async def get_deployment_config():
    return {
        "deployment_mode": api_key_manager.deployment_mode,
        "requires_user_keys": api_key_manager.requires_user_keys(),
        "is_single_tenant": api_key_manager.is_single_tenant(),
        "default_prompt": api_key_manager.get_default_prompt(),
        "max_retry_attempts": MAX_RETRY_ATTEMPTS
    }

async def run_review_agent(submission_id: int, notion_url: str, user_id: str):
    """Background task to run the review agent and update the submission"""
    try:
        # Create a new database session for the background task
        from app.core.database import SessionLocal
        background_db = SessionLocal()
        
        try:
            # Update submission status to processing
            submission = background_db.query(Submission).filter(Submission.id == submission_id).first()
            if submission:
                submission.status = "processing"
                submission.updated_at = datetime.utcnow()
                background_db.commit()
            
            # Get user profile for API keys
            profile = background_db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
            
            # Validate that we have the required API keys
            if api_key_manager.requires_user_keys():
                if not profile:
                    raise Exception("Profile not found. Please configure your API keys in settings.")
                
                missing_keys = []
                if not profile.notion_api_key:
                    missing_keys.append("Notion API key")
                if not profile.openai_api_key:
                    missing_keys.append("OpenAI API key")
                
                if missing_keys:
                    raise Exception(f"Missing required API keys: {', '.join(missing_keys)}. Please configure both keys in settings.")
            
            # Prepare user profile for API key manager
            user_profile = None
            if profile:
                user_profile = {}
                if profile.notion_api_key:
                    user_profile["notion_api_key"] = profile.notion_api_key
                if profile.openai_api_key:
                    user_profile["openai_api_key"] = profile.openai_api_key
            
            # Initialize review service
            from app.services.review_service import ReviewService
            review_service = ReviewService(api_key_manager, user_profile=user_profile)
            
            # Get review prompt
            prompt = profile.review_prompt if profile else api_key_manager.get_default_prompt()
            
            # Run the review
            result = await review_service.review_document(notion_url, custom_prompt=prompt)
            
            # Update submission with results
            submission = background_db.query(Submission).filter(Submission.id == submission_id).first()
            if submission:
                submission.status = "completed"
                submission.review_comments = result
                submission.updated_at = datetime.utcnow()
                background_db.commit()
                
        finally:
            background_db.close()
            
    except Exception as e:
        # Update submission status to failed
        try:
            from app.core.database import SessionLocal
            background_db = SessionLocal()
            submission = background_db.query(Submission).filter(Submission.id == submission_id).first()
            if submission:
                submission.status = "failed"
                submission.review_comments = f"Review failed: {str(e)}"
                submission.updated_at = datetime.utcnow()
                background_db.commit()
            background_db.close()
        except:
            pass  # Don't let error handling cause more errors

@router.post("/submissions")
@limiter.limit("4/minute")
async def create_submission(request: Request, data: dict, background_tasks: BackgroundTasks, db: Session = Depends(get_db), user=Depends(get_current_user)):
    from app.services.notion_tools import NotionTools
    notion_url = data["notion_url"]
    
    # Get user profile for API keys
    profile = db.query(UserProfile).filter(UserProfile.user_id == user["user_id"]).first()
    
    # Validate API keys are available
    if api_key_manager.requires_user_keys():
        if not profile:
            raise HTTPException(
                status_code=400, 
                detail="Profile not configured. Please set up your API keys in settings first."
            )
        
        missing_keys = []
        if not profile.notion_api_key:
            missing_keys.append("Notion API key")
        if not profile.openai_api_key:
            missing_keys.append("OpenAI API key")
        
        if missing_keys:
            raise HTTPException(
                status_code=400,
                detail=f"Missing required API keys: {', '.join(missing_keys)}. Please configure both OpenAI and Notion API keys in settings before creating submissions."
            )
    
    # Prepare user profile for API key manager
    user_profile = None
    if profile:
        user_profile = {}
        if profile.notion_api_key:
            user_profile["notion_api_key"] = profile.notion_api_key
        if profile.openai_api_key:
            user_profile["openai_api_key"] = profile.openai_api_key
    
    # Extract page_id using NotionTools
    notion_tools = NotionTools(api_key_manager, user_profile=user_profile)
    
    try:
        page_id = notion_tools.extract_page_id_from_url(notion_url)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid Notion URL: {e}")
    
    # Create submission record
    submission = Submission(
        user_id=user["user_id"],
        notion_url=notion_url,
        page_id=page_id,
        status="pending",
        retry_count=0,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.add(submission)
    db.commit()
    db.refresh(submission)
    
    # Start background task to run the review agent
    background_tasks.add_task(run_review_agent, submission.id, notion_url, user["user_id"])
    
    return {"id": submission.id, "status": submission.status, "message": "Review started"}

@router.get("/submissions")
async def get_submissions(db: Session = Depends(get_db), user=Depends(get_current_user)):
    submissions = db.query(Submission).filter(Submission.user_id == user["user_id"]).order_by(Submission.created_at.desc()).all()
    return [
        {
            "id": s.id,
            "notion_url": s.notion_url,
            "page_id": s.page_id,
            "status": s.status,
            "review_comments": s.review_comments,
            "retry_count": s.retry_count,
            "created_at": s.created_at,
            "updated_at": s.updated_at
        }
        for s in submissions
    ]

@router.post("/submissions/{submission_id}/retry")
@limiter.limit("2/minute")
async def retry_submission(request: Request, submission_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db), user=Depends(get_current_user)):
    """Retry a failed submission (limited to MAX_RETRY_ATTEMPTS)"""
    submission = db.query(Submission).filter(Submission.id == submission_id, Submission.user_id == user["user_id"]).first()
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    
    if submission.status not in ["failed", "pending"]:
        raise HTTPException(status_code=400, detail="Can only retry failed or pending submissions")
    
    # Check retry limit
    if submission.retry_count >= MAX_RETRY_ATTEMPTS:
        raise HTTPException(
            status_code=400, 
            detail=f"Maximum retry attempts ({MAX_RETRY_ATTEMPTS}) exceeded. Please create a new submission."
        )
    
    # Increment retry count and reset submission status
    submission.status = "pending"
    submission.review_comments = None
    submission.retry_count += 1
    submission.updated_at = datetime.utcnow()
    db.commit()
    
    # Start background task to run the review agent
    background_tasks.add_task(run_review_agent, submission.id, submission.notion_url, user["user_id"])
    
    return {
        "id": submission.id, 
        "status": submission.status, 
        "retry_count": submission.retry_count,
        "max_retries": MAX_RETRY_ATTEMPTS,
        "message": f"Review restarted (attempt {submission.retry_count}/{MAX_RETRY_ATTEMPTS})"
    }

@router.get("/submissions/{submission_id}")
async def get_submission(submission_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    submission = db.query(Submission).filter(Submission.id == submission_id, Submission.user_id == user["user_id"]).first()
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    return {
        "id": submission.id,
        "notion_url": submission.notion_url,
        "page_id": submission.page_id,
        "status": submission.status,
        "review_comments": submission.review_comments,
        "retry_count": submission.retry_count,
        "max_retries": MAX_RETRY_ATTEMPTS,
        "created_at": submission.created_at,
        "updated_at": submission.updated_at
    } 