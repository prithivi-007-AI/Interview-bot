import google.generativeai as genai
import json
from typing import List, Dict, Optional
from datetime import datetime
import logging

from config import config
from app.utils.prompt_templates import INTERVIEW_PROMPTS, ROLE_SPECIFIC_PROMPTS
from app.utils.user_persona_handlers import UserPersonaHandler

logger = logging.getLogger(__name__)

class InterviewAgent:
    def __init__(self):
        """Initialize Google Gemini AI agent"""
        try:
            genai.configure(api_key=config.GOOGLE_API_KEY)
            
            # Try to use gemini-1.5-pro if available, otherwise use gemini-pro
            try:
                self.model = genai.GenerativeModel('gemini-1.5-pro')
                logger.info("Using gemini-1.5-pro model")
            except:
                self.model = genai.GenerativeModel('gemini-pro')
                logger.info("Using gemini-pro model")
            
            self.persona_handler = UserPersonaHandler()
            logger.info("✅ Interview Agent initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Interview Agent: {e}")
            raise
    
    def start_interview(self, role: str, experience_level: str = "mid") -> Dict:
        """
        Start a new interview for a specific role
        
        Args:
            role: The job role (e.g., "Software Engineer")
            experience_level: Junior, Mid, Senior, or Executive
            
        Returns:
            Dictionary containing first question and conversation history
        """
        try:
            # Get role-specific context
            role_context = ROLE_SPECIFIC_PROMPTS.get(role, {})
            
            # Prepare system prompt
            system_prompt = INTERVIEW_PROMPTS["system"].format(
                role=role,
                experience_level=experience_level,
                technical_areas=", ".join(role_context.get("technical_areas", ["relevant skills"])),
                behavioral_focus=", ".join(role_context.get("behavioral_focus", ["professional behavior"]))
            )
            
            # Prepare initial question prompt
            initial_prompt = f"""As a professional interviewer for a {experience_level} level {role} position, 
            please start the interview with an appropriate opening question. 
            
            Consider:
            1. Start with a friendly introduction
            2. Ask a warm-up question to make the candidate comfortable
            3. Keep it professional but engaging
            
            Your opening question:"""
            
            # Combine prompts
            full_prompt = f"{system_prompt}\n\n{initial_prompt}"
            
            # Generate response
            response = self.model.generate_content(full_prompt)
            
            # Extract the question (sometimes Gemini adds extra text)
            question_text = response.text.strip()
            if "Question:" in question_text:
                question_text = question_text.split("Question:", 1)[-1].strip()
            
            # Create conversation history
            conversation_history = [
                {"role": "system", "content": system_prompt},
                {"role": "assistant", "content": question_text}
            ]
            
            logger.info(f"✅ Interview started for {role} ({experience_level} level)")
            
            return {
                "question": question_text,
                "conversation_history": conversation_history,
                "role": role,
                "experience_level": experience_level,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ Error starting interview: {e}")
            
            # Fallback questions based on role
            fallback_questions = {
                "Software Engineer": "Can you walk me through your experience with software development and any specific technologies you're proficient in?",
                "Data Scientist": "Tell me about your experience with data analysis and machine learning projects.",
                "Product Manager": "How do you approach product strategy and working with cross-functional teams?",
                "Sales": "Can you describe your sales process and how you build relationships with clients?",
                "Marketing": "Tell me about a successful marketing campaign you've worked on and what made it successful.",
                "Business Analyst": "How do you gather requirements and ensure they align with business objectives?",
                "default": f"Tell me about yourself and why you're interested in this {role} position."
            }
            
            fallback_question = fallback_questions.get(role, fallback_questions["default"])
            
            return {
                "question": fallback_question,
                "conversation_history": [
                    {"role": "system", "content": f"Interview for {role} ({experience_level} level)"},
                    {"role": "assistant", "content": fallback_question}
                ],
                "role": role,
                "experience_level": experience_level,
                "timestamp": datetime.now().isoformat(),
                "fallback_used": True
            }
    
    def continue_interview(self, user_input: str, conversation_history: List[Dict]) -> Dict:
        """
        Continue the interview with user's response
        
        Args:
            user_input: User's response to previous question
            conversation_history: List of previous messages
            
        Returns:
            Dictionary with next question and updated history
        """
        try:
            # First, check for persona handling
            persona_response = self.persona_handler.handle_all(user_input, conversation_history)
            if persona_response:
                # Add persona response to history
                conversation_history.append({"role": "user", "content": user_input})
                conversation_history.append({"role": "assistant", "content": persona_response})
                
                return {
                    "question": persona_response,
                    "conversation_history": conversation_history,
                    "should_continue": True,
                    "persona_handled": True
                }
            
            # Prepare conversation context for AI
            conversation_text = self._format_conversation_for_ai(conversation_history)
            
            # Get system prompt from history
            system_prompt = next(
                (msg["content"] for msg in conversation_history if msg["role"] == "system"),
                INTERVIEW_PROMPTS["continue"]
            )
            
            # Prepare continuation prompt
            continuation_prompt = f"""{system_prompt}

Current Conversation:
{conversation_text}

Candidate's Latest Response: {user_input}

Your task:
1. Analyze the candidate's response
2. If it needs clarification, ask a clarifying question
3. If it's good, ask a relevant follow-up question
4. If appropriate, move to a new topic
5. Keep the conversation natural and professional

Your next question:"""
            
            # Generate response
            response = self.model.generate_content(continuation_prompt)
            
            # Extract question
            next_question = response.text.strip()
            if "Question:" in next_question:
                next_question = next_question.split("Question:", 1)[-1].strip()
            
            # Update conversation history
            conversation_history.append({"role": "user", "content": user_input})
            conversation_history.append({"role": "assistant", "content": next_question})
            
            # Check if interview should continue
            should_continue = self._should_continue_interview(conversation_history)
            
            logger.info(f"✅ Interview continued with question #{len([m for m in conversation_history if m['role'] == 'assistant'])}")
            
            return {
                "question": next_question,
                "conversation_history": conversation_history,
                "should_continue": should_continue,
                "persona_handled": False
            }
            
        except Exception as e:
            logger.error(f"❌ Error continuing interview: {e}")
            
            # Fallback follow-up question
            fallback_question = "Could you elaborate on that point? I'd like to understand your experience better."
            
            conversation_history.append({"role": "user", "content": user_input})
            conversation_history.append({"role": "assistant", "content": fallback_question})
            
            return {
                "question": fallback_question,
                "conversation_history": conversation_history,
                "should_continue": True,
                "error": str(e),
                "fallback_used": True
            }
    
    def _format_conversation_for_ai(self, conversation_history: List[Dict]) -> str:
        """Format conversation history for AI context"""
        formatted = []
        for msg in conversation_history:
            if msg["role"] == "system":
                continue  # Skip system messages in conversation context
            speaker = "Interviewer" if msg["role"] == "assistant" else "Candidate"
            formatted.append(f"{speaker}: {msg['content']}")
        
        return "\n".join(formatted)
    
    def _should_continue_interview(self, conversation_history: List[Dict]) -> bool:
        """Determine if interview should continue based on question count"""
        interviewer_messages = [msg for msg in conversation_history if msg["role"] == "assistant"]
        return len(interviewer_messages) < config.MAX_INTERVIEW_QUESTIONS