from pydantic import BaseModel
from typing import List, Dict, Optional
from datetime import datetime

class InterviewRequest(BaseModel):
    role: str
    experience_level: str = "mid"
    user_name: Optional[str] = "Anonymous"

class ContinueInterviewRequest(BaseModel):
    session_id: str
    user_input: str

class FeedbackRequest(BaseModel):
    session_id: str

class InterviewResponse(BaseModel):
    success: bool
    session_id: str
    question: str
    conversation_history: List[Dict]
    should_continue: bool
    current_question: int
    timestamp: Optional[str] = None

class FeedbackResponse(BaseModel):
    success: bool
    session_id: str
    feedback: Dict
    timestamp: Optional[str] = None

class SessionDetails(BaseModel):
    session_id: str
    role: str
    experience_level: str
    user_name: str
    current_question: int
    started_at: str
    status: str
    conversation_length: int

class UserSession(BaseModel):
    session_id: str
    role: str
    experience_level: str
    started_at: str
    status: str
    score: Optional[int] = None