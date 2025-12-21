import os
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
env_path = Path('.') / '.env'
load_dotenv(dotenv_path=env_path)

class Config:
    # Google Gemini AI Configuration
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
    
    # Supabase Configuration (NEW STYLE)
    SUPABASE_URL = os.getenv("SUPABASE_URL")
    SUPABASE_KEY = os.getenv("SUPABASE_KEY")  # Publishable key
    
    # Application Settings
    DEBUG = os.getenv("DEBUG", "False").lower() == "true"
    MAX_INTERVIEW_QUESTIONS = int(os.getenv("MAX_INTERVIEW_QUESTIONS", "12"))
    ENABLE_VOICE = os.getenv("ENABLE_VOICE", "True").lower() == "true"
    
    # API Endpoints
    BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
    
    # Version
    __version__ = "1.0.0"
    
    @classmethod
    def validate_config(cls):
        """Validate configuration with better error messages"""
        errors = []
        
        if not cls.GOOGLE_API_KEY:
            errors.append("GOOGLE_API_KEY is not set in .env file")
        elif len(cls.GOOGLE_API_KEY) < 10:
            errors.append("GOOGLE_API_KEY seems too short")
        
        if not cls.SUPABASE_URL:
            errors.append("SUPABASE_URL is not set in .env file")
        elif not cls.SUPABASE_URL.startswith("https://"):
            errors.append("SUPABASE_URL should start with https://")
        
        if not cls.SUPABASE_KEY:
            errors.append("SUPABASE_KEY is not set in .env file")
        elif not cls.SUPABASE_KEY.startswith("sb_"):
            errors.append("SUPABASE_KEY should start with 'sb_' (new format)")
        
        if errors:
            error_msg = "\n".join([f"❌ {error}" for error in errors])
            raise ValueError(f"Configuration errors:\n{error_msg}")
        
        print("✅ Configuration validated successfully")
        print(f"   Supabase URL: {cls.SUPABASE_URL}")
        print(f"   API Key type: {'Publishable' if cls.SUPABASE_KEY.startswith('sb_publish') else 'Secret'}")
        return True

config = Config()