import json
from typing import List, Dict, Optional, Any
from datetime import datetime
import logging
from supabase import create_client, Client

from config import config

logger = logging.getLogger(__name__)

class SupabaseManager:
    """Manager for Supabase database operations"""
    
    _instance = None
    _client = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SupabaseManager, cls).__new__(cls)
            cls._instance._initialize()
        return cls._instance
    
    def _initialize(self):
        """Initialize Supabase client with new API keys"""
        try:
            if not config.SUPABASE_URL or not config.SUPABASE_KEY:
                raise ValueError("Supabase URL and Key must be configured in .env file")
            
            logger.info(f"Connecting to Supabase URL: {config.SUPABASE_URL}")
            logger.info(f"Using API key starting with: {config.SUPABASE_KEY[:20]}...")
            
            # Initialize with new publishable key format
            self._client = create_client(config.SUPABASE_URL, config.SUPABASE_KEY)
            logger.info("✅ Supabase client initialized with new API key format")
            
            # Test the connection
            self._test_initial_connection()
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Supabase client: {e}")
            raise
    
    def _test_initial_connection(self):
        """Test connection on initialization"""
        try:
            # Simple query to test connection
            response = self._client.table("interview_sessions").select("*").limit(1).execute()
            logger.info("✅ Database connection test successful")
        except Exception as e:
            # If table doesn't exist yet, that's okay - we'll create it
            if "relation" in str(e).lower() and "does not exist" in str(e).lower():
                logger.warning("⚠️  interview_sessions table doesn't exist yet. Run SQL setup.")
            else:
                logger.warning(f"⚠️  Initial connection test: {str(e)[:100]}")
    
    @property
    def client(self) -> Client:
        """Get Supabase client"""
        if self._client is None:
            self._initialize()
        return self._client

# Singleton instance
supabase = SupabaseManager()

def test_connection() -> bool:
    """Test connection to Supabase"""
    try:
        # Try to query our table
        response = supabase.client.table("interview_sessions").select("*").limit(1).execute()
        return True
    except Exception as e:
        # If we get an error about table not existing, connection is working
        if "relation" in str(e).lower() and "does not exist" in str(e).lower():
            logger.info("✅ Connection works, table doesn't exist yet")
            return True
        elif "JWT" in str(e):
            logger.error(f"❌ JWT Error - Check your API key: {e}")
            return False
        else:
            logger.error(f"❌ Supabase connection test failed: {e}")
            return False

def create_tables() -> bool:
    """
    Create necessary tables in Supabase
    Note: Tables should be created via SQL in Supabase dashboard
    """
    logger.info("📝 Note: Create tables manually in Supabase SQL Editor")
    logger.info("Use the SQL from frontend/supabase_setup.sql")
    return test_connection()

def create_interview_session(session_data: Dict[str, Any]) -> Optional[Dict]:
    """Create a new interview session"""
    try:
        # Prepare data for Supabase
        data_to_insert = {
            "session_id": session_data["session_id"],
            "role": session_data["role"],
            "experience_level": session_data["experience_level"],
            "user_name": session_data.get("user_name", "Anonymous"),
            "conversation_history": json.dumps(session_data["conversation_history"]),
            "current_question": session_data.get("current_question", 1),
            "started_at": session_data.get("started_at", datetime.now().isoformat()),
            "status": session_data.get("status", "active"),
            "metadata": json.dumps({
                "fallback_used": session_data.get("fallback_used", False),
                "persona_handled": session_data.get("persona_handled", False),
                "api_key_type": "publishable"  # Track which key type we're using
            })
        }
        
        logger.info(f"Creating session: {session_data['session_id']}")
        response = supabase.client.table("interview_sessions").insert(data_to_insert).execute()
        
        if response.data:
            logger.info(f"✅ Created session {session_data['session_id']}")
            return response.data[0]
        
        logger.warning(f"No data returned when creating session {session_data['session_id']}")
        return None
        
    except Exception as e:
        logger.error(f"❌ Error creating session: {e}")
        return None

def get_interview_session(session_id: str) -> Optional[Dict]:
    """Get an interview session by ID"""
    try:
        logger.info(f"Getting session: {session_id}")
        response = supabase.client.table("interview_sessions").select("*").eq("session_id", session_id).execute()
        
        if response.data and len(response.data) > 0:
            session = response.data[0]
            
            # Parse JSON fields
            if isinstance(session.get("conversation_history"), str):
                session["conversation_history"] = json.loads(session["conversation_history"])
            
            if isinstance(session.get("metadata"), str):
                session["metadata"] = json.loads(session["metadata"])
            
            if isinstance(session.get("feedback"), str):
                session["feedback"] = json.loads(session["feedback"])
            
            logger.info(f"✅ Retrieved session {session_id}")
            return session
        
        logger.warning(f"Session {session_id} not found")
        return None
        
    except Exception as e:
        logger.error(f"❌ Error getting session {session_id}: {e}")
        return None

def update_interview_session(session_id: str, updates: Dict[str, Any]) -> Optional[Dict]:
    """Update an existing interview session"""
    try:
        # Prepare updates for Supabase
        updates_to_send = updates.copy()
        
        if "conversation_history" in updates_to_send:
            updates_to_send["conversation_history"] = json.dumps(updates_to_send["conversation_history"])
        
        if "metadata" in updates_to_send:
            updates_to_send["metadata"] = json.dumps(updates_to_send["metadata"])
        
        updates_to_send["updated_at"] = datetime.now().isoformat()
        
        logger.info(f"Updating session: {session_id}")
        response = supabase.client.table("interview_sessions")\
            .update(updates_to_send)\
            .eq("session_id", session_id)\
            .execute()
        
        if response.data:
            logger.info(f"✅ Updated session {session_id}")
            return response.data[0]
        
        logger.warning(f"No data returned when updating session {session_id}")
        return None
        
    except Exception as e:
        logger.error(f"❌ Error updating session {session_id}: {e}")
        return None

def save_feedback(feedback_data: Dict[str, Any]) -> Optional[Dict]:
    """Save feedback for a session"""
    try:
        session_id = feedback_data["session_id"]
        
        # Prepare feedback for storage
        feedback_to_save = {
            "feedback": json.dumps(feedback_data["feedback"]),
            "feedback_generated_at": feedback_data.get("generated_at", datetime.now().isoformat()),
            "has_feedback": True,
            "status": "feedback_provided",
            "completed_at": datetime.now().isoformat()
        }
        
        logger.info(f"Saving feedback for session: {session_id}")
        response = supabase.client.table("interview_sessions")\
            .update(feedback_to_save)\
            .eq("session_id", session_id)\
            .execute()
        
        if response.data:
            logger.info(f"✅ Saved feedback for session {session_id}")
            return response.data[0]
        
        logger.warning(f"No data returned when saving feedback for session {session_id}")
        return None
        
    except Exception as e:
        logger.error(f"❌ Error saving feedback: {e}")
        return None

def get_user_sessions(user_name: Optional[str] = None, limit: int = 10) -> List[Dict]:
    """Get interview sessions for a user"""
    try:
        query = supabase.client.table("interview_sessions").select("*")
        
        if user_name:
            query = query.eq("user_name", user_name)
        
        query = query.order("started_at", desc=True).limit(limit)
        response = query.execute()
        
        sessions = []
        for session in response.data:
            # Parse JSON fields
            if isinstance(session.get("conversation_history"), str):
                try:
                    session["conversation_history"] = json.loads(session["conversation_history"])
                except:
                    session["conversation_history"] = []
            
            if isinstance(session.get("feedback"), str):
                try:
                    feedback = json.loads(session["feedback"])
                    session["score"] = feedback.get("score")
                except:
                    session["score"] = None
            
            sessions.append(session)
        
        logger.info(f"✅ Retrieved {len(sessions)} sessions for user: {user_name or 'all'}")
        return sessions
        
    except Exception as e:
        logger.error(f"❌ Error getting user sessions: {e}")
        return []

def delete_session(session_id: str) -> bool:
    """Delete a session (admin function)"""
    try:
        logger.info(f"Deleting session: {session_id}")
        response = supabase.client.table("interview_sessions")\
            .delete()\
            .eq("session_id", session_id)\
            .execute()
        
        success = len(response.data) > 0
        if success:
            logger.info(f"✅ Deleted session {session_id}")
        else:
            logger.warning(f"⚠️  Session {session_id} not found for deletion")
        
        return success
        
    except Exception as e:
        logger.error(f"❌ Error deleting session {session_id}: {e}")
        return False

def get_table_schema() -> Optional[Dict]:
    """Get table schema info (for debugging)"""
    try:
        # Try to get some info about the table
        response = supabase.client.table("interview_sessions").select("*").limit(0).execute()
        logger.info("Table schema check completed")
        return {"columns": list(response.data[0].keys()) if response.data else []}
    except Exception as e:
        logger.error(f"Schema check failed: {e}")
        return None