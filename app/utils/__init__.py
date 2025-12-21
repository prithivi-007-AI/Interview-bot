"""
Utility modules for Interview Practice Partner
"""

from app.utils.prompt_templates import (
    INTERVIEW_PROMPTS,
    FEEDBACK_PROMPTS,
    ROLE_SPECIFIC_PROMPTS
)

from app.utils.voice_utils import (
    process_audio_input,
    generate_audio_response,
    is_voice_enabled
)

from app.utils.user_persona_handlers import UserPersonaHandler

__all__ = [
    "INTERVIEW_PROMPTS",
    "FEEDBACK_PROMPTS",
    "ROLE_SPECIFIC_PROMPTS",
    "process_audio_input",
    "generate_audio_response",
    "is_voice_enabled",
    "UserPersonaHandler"
]