from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Optional
import logging
import uuid
from datetime import datetime

from config import config
from app.agents.interview_agent import InterviewAgent
from app.agents.feedback_agent import FeedbackAgent
from app.models.database import (
    create_interview_session,
    get_interview_session,
    update_interview_session,
    save_feedback,
    get_user_sessions
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize app
app = FastAPI(
    title="Interview Practice Partner API",
    description="AI-powered mock interview platform",
    version=config.__version__,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize agents
interview_agent = InterviewAgent()
feedback_agent = FeedbackAgent()

# Pydantic models
class InterviewRequest(BaseModel):
    role: str
    experience_level: str = "mid"
    user_name: Optional[str] = "Anonymous"

class ContinueInterviewRequest(BaseModel):
    session_id: str
    user_input: str

class FeedbackRequest(BaseModel):
    session_id: str

# Health check endpoint
@app.get("/")
async def root():
    return {
        "service": "Interview Practice Partner API",
        "version": config.__version__,
        "status": "running",
        "documentation": "/docs"
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "ai_service": "Google Gemini",
        "database": "Supabase"
    }

@app.post("/api/interview/start")
async def start_interview(request: InterviewRequest):
    """
    Start a new mock interview session
    """
    try:
        logger.info(f"Starting interview for role: {request.role}, level: {request.experience_level}")
        
        # Generate session ID
        session_id = str(uuid.uuid4())
        
        # Start interview with AI agent
        initial_response = interview_agent.start_interview(
            role=request.role,
            experience_level=request.experience_level
        )
        
        # Create session data
        session_data = {
            "session_id": session_id,
            "role": request.role,
            "experience_level": request.experience_level,
            "user_name": request.user_name,
            "conversation_history": initial_response["conversation_history"],
            "current_question": 1,
            "started_at": datetime.now().isoformat(),
            "status": "active"
        }
        
        # Save to database
        create_interview_session(session_data)
        
        return {
            "success": True,
            "session_id": session_id,
            "question": initial_response["question"],
            "conversation_history": initial_response["conversation_history"],
            "should_continue": True,
            "current_question": 1
        }
        
    except Exception as e:
        logger.error(f"Error starting interview: {str(e)}")
        raise HTTPException(status_code=500, detail={
            "success": False,
            "error": str(e),
            "message": "Failed to start interview. Please try again."
        })

@app.post("/api/interview/continue")
async def continue_interview(request: ContinueInterviewRequest):
    """
    Continue an existing interview session
    """
    try:
        # Get session from database
        session = get_interview_session(request.session_id)
        if not session:
            raise HTTPException(status_code=404, detail={
                "success": False,
                "error": "Session not found"
            })
        
        # Continue interview with AI
        response = interview_agent.continue_interview(
            user_input=request.user_input,
            conversation_history=session["conversation_history"]
        )
        
        # Update session in database
        update_data = {
            "conversation_history": response["conversation_history"],
            "current_question": session["current_question"] + 1,
            "updated_at": datetime.now().isoformat()
        }
        
        if not response["should_continue"]:
            update_data["status"] = "completed"
        
        update_interview_session(request.session_id, update_data)
        
        return {
            "success": True,
            "session_id": request.session_id,
            "question": response["question"],
            "conversation_history": response["conversation_history"],
            "should_continue": response["should_continue"],
            "current_question": session["current_question"] + 1
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error continuing interview: {str(e)}")
        raise HTTPException(status_code=500, detail={
            "success": False,
            "error": str(e),
            "message": "Failed to continue interview"
        })

@app.post("/api/interview/feedback")
async def generate_feedback(request: FeedbackRequest):
    """
    Generate comprehensive feedback for completed interview
    """
    try:
        # Get session from database
        session = get_interview_session(request.session_id)
        if not session:
            raise HTTPException(status_code=404, detail={
                "success": False,
                "error": "Session not found"
            })
        
        # Generate feedback with AI
        feedback = feedback_agent.generate_feedback(
            conversation_history=session["conversation_history"],
            role=session["role"]
        )
        
        # Save feedback to database
        feedback_data = {
            "session_id": request.session_id,
            "feedback": feedback,
            "generated_at": datetime.now().isoformat()
        }
        
        save_feedback(feedback_data)
        
        # Update session status
        update_interview_session(request.session_id, {
            "status": "feedback_provided",
            "feedback_generated": True
        })
        
        return {
            "success": True,
            "session_id": request.session_id,
            "feedback": feedback
        }
        
    except Exception as e:
        logger.error(f"Error generating feedback: {str(e)}")
        raise HTTPException(status_code=500, detail={
            "success": False,
            "error": str(e),
            "message": "Failed to generate feedback"
        })

@app.get("/api/interview/session/{session_id}")
async def get_session_details(session_id: str):
    """
    Get details of a specific interview session
    """
    try:
        session = get_interview_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail={
                "success": False,
                "error": "Session not found"
            })
        
        return {
            "success": True,
            "session": session
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting session: {str(e)}")
        raise HTTPException(status_code=500, detail={
            "success": False,
            "error": str(e)
        })

@app.get("/api/interview/sessions")
async def list_sessions(user_name: Optional[str] = None, limit: int = 10):
    """
    List interview sessions, optionally filtered by user
    """
    try:
        sessions = get_user_sessions(user_name, limit)
        
        return {
            "success": True,
            "sessions": sessions,
            "count": len(sessions)
        }
        
    except Exception as e:
        logger.error(f"Error listing sessions: {str(e)}")
        raise HTTPException(status_code=500, detail={
            "success": False,
            "error": str(e)
        })

if __name__ == "__main__":
    import uvicorn
    
    # Validate configuration
    try:
        config.validate_config()
        logger.info("✅ Configuration validated successfully")
    except ValueError as e:
        logger.error(f"❌ Configuration error: {e}")
        exit(1)
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )