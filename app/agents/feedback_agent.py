import google.generativeai as genai
import json
import re
from typing import List, Dict
from datetime import datetime
import logging

from config import config
from app.utils.prompt_templates import FEEDBACK_PROMPTS

logger = logging.getLogger(__name__)

class FeedbackAgent:
    def __init__(self):
        """Initialize Google Gemini AI feedback agent"""
        try:
            genai.configure(api_key=config.GOOGLE_API_KEY)
            
            # Try to use gemini-1.5-pro if available, otherwise use gemini-pro
            try:
                self.model = genai.GenerativeModel('gemini-1.5-pro')
                logger.info("Using gemini-1.5-pro model for feedback")
            except:
                self.model = genai.GenerativeModel('gemini-pro')
                logger.info("Using gemini-pro model for feedback")
            
            logger.info("✅ Feedback Agent initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Feedback Agent: {e}")
            raise
    
    def generate_feedback(self, conversation_history: List[Dict], role: str) -> Dict:
        """
        Generate comprehensive feedback from interview conversation
        
        Args:
            conversation_history: List of conversation messages
            role: The job role interviewed for
            
        Returns:
            Dictionary containing structured feedback
        """
        try:
            # Format conversation for analysis
            conversation_text = self._format_conversation(conversation_history)
            
            # Prepare feedback prompt
            feedback_prompt = FEEDBACK_PROMPTS["system"].format(
                role=role,
                conversation=conversation_text
            )
            
            # Add structured output request
            structured_prompt = f"""{feedback_prompt}

Please provide feedback in the following structured format:

OVERALL_ASSESSMENT: [2-3 sentences overall assessment]

STRENGTHS:
1. [Strength 1]
2. [Strength 2]
3. [Strength 3]

AREAS_FOR_IMPROVEMENT:
1. [Area 1]
2. [Area 2]
3. [Area 3]

SPECIFIC_RECOMMENDATIONS:
1. [Recommendation 1]
2. [Recommendation 2]

SCORE: [Score from 1-100]

DETAILED_ANALYSIS:
Communication Skills: [Analysis]
Technical Knowledge: [Analysis]
Professionalism: [Analysis]
Answer Structure: [Analysis]"""
            
            # Generate feedback
            response = self.model.generate_content(structured_prompt)
            feedback_text = response.text
            
            # Parse structured feedback
            feedback = self._parse_feedback_response(feedback_text, conversation_history)
            
            # Add metadata
            feedback.update({
                "role": role,
                "generated_at": datetime.now().isoformat(),
                "conversation_length": len([m for m in conversation_history if m["role"] != "system"]),
                "raw_feedback": feedback_text[:500] + "..." if len(feedback_text) > 500 else feedback_text
            })
            
            logger.info(f"✅ Feedback generated for {role} interview")
            
            return feedback
            
        except Exception as e:
            logger.error(f"❌ Error generating feedback: {e}")
            return self._generate_fallback_feedback(conversation_history, role)
    
    def _format_conversation(self, history: List[Dict]) -> str:
        """Format conversation for analysis"""
        formatted = []
        for msg in history:
            if msg["role"] == "system":
                continue
            speaker = "Interviewer" if msg["role"] == "assistant" else "Candidate"
            formatted.append(f"{speaker}: {msg['content']}")
        return "\n".join(formatted)
    
    def _parse_feedback_response(self, feedback_text: str, history: List[Dict]) -> Dict:
        """Parse structured feedback response"""
        try:
            # Extract sections using regex
            overall_match = re.search(r'OVERALL_ASSESSMENT:\s*(.+?)(?=\n[A-Z_]+:|$)', feedback_text, re.DOTALL | re.IGNORECASE)
            strengths_match = re.search(r'STRENGTHS:\s*(.+?)(?=\n[A-Z_]+:|$)', feedback_text, re.DOTALL | re.IGNORECASE)
            improvements_match = re.search(r'AREAS_FOR_IMPROVEMENT:\s*(.+?)(?=\n[A-Z_]+:|$)', feedback_text, re.DOTALL | re.IGNORECASE)
            recommendations_match = re.search(r'SPECIFIC_RECOMMENDATIONS:\s*(.+?)(?=\n[A-Z_]+:|$)', feedback_text, re.DOTALL | re.IGNORECASE)
            score_match = re.search(r'SCORE:\s*(\d+)', feedback_text, re.IGNORECASE)
            
            # Parse lists
            def parse_list(text):
                if not text:
                    return []
                items = re.findall(r'\d+\.\s*(.+?)(?=\n\d+\.|\n|$)', text.strip())
                return [item.strip() for item in items if item.strip()]
            
            strengths = parse_list(strengths_match.group(1) if strengths_match else "")
            improvements = parse_list(improvements_match.group(1) if improvements_match else "")
            recommendations = parse_list(recommendations_match.group(1) if recommendations_match else "")
            
            # Calculate score if not found
            try:
                score = int(score_match.group(1)) if score_match else self._calculate_score(history)
            except:
                score = self._calculate_score(history)
            
            # Extract detailed analysis
            analysis_sections = {}
            analysis_patterns = {
                "communication_skills": r"Communication Skills:\s*(.+?)(?=\n[A-Za-z\s]+:|$)",
                "technical_knowledge": r"Technical Knowledge:\s*(.+?)(?=\n[A-Za-z\s]+:|$)",
                "professionalism": r"Professionalism:\s*(.+?)(?=\n[A-Za-z\s]+:|$)",
                "answer_structure": r"Answer Structure:\s*(.+?)(?=\n[A-Za-z\s]+:|$)"
            }
            
            for key, pattern in analysis_patterns.items():
                match = re.search(pattern, feedback_text, re.IGNORECASE | re.DOTALL)
                analysis_sections[key] = match.group(1).strip() if match else "Not analyzed"
            
            return {
                "overall_assessment": overall_match.group(1).strip() if overall_match else "Overall assessment not available.",
                "strengths": strengths[:5] if strengths else ["Good communication", "Professional demeanor"],
                "improvement_areas": improvements[:5] if improvements else ["Provide more specific examples", "Structure answers better"],
                "recommendations": recommendations[:3] if recommendations else ["Practice more", "Research the role"],
                "score": score,
                "detailed_analysis": analysis_sections
            }
            
        except Exception as e:
            logger.error(f"❌ Error parsing feedback: {e}")
            return self._generate_fallback_feedback([], "Unknown")
    
    def _calculate_score(self, history: List[Dict]) -> int:
        """Calculate a basic score based on conversation metrics"""
        try:
            candidate_responses = [msg for msg in history if msg["role"] == "user"]
            
            if not candidate_responses:
                return 50
            
            # Simple scoring based on response characteristics
            score = 60  # Base score
            
            # Add points for response length (encourages detailed answers)
            avg_length = sum(len(msg["content"]) for msg in candidate_responses) / len(candidate_responses)
            if avg_length > 100:
                score += 15
            elif avg_length > 50:
                score += 10
            
            # Add points for number of responses
            if len(candidate_responses) > 5:
                score += 10
            elif len(candidate_responses) > 3:
                score += 5
            
            # Cap at 95
            return min(95, max(50, score))
            
        except:
            return 70  # Default score
    
    def _generate_fallback_feedback(self, history: List[Dict], role: str) -> Dict:
        """Generate fallback feedback when AI fails"""
        return {
            "overall_assessment": "This was a good practice session. You demonstrated interest in the role and communicated effectively. Regular practice will help you become more confident in your interview skills.",
            "strengths": [
                "Willingness to practice and improve",
                "Engaged in the conversation",
                "Showed interest in the role"
            ],
            "improvement_areas": [
                "Practice providing more specific examples",
                "Work on structuring answers using the STAR method",
                "Prepare questions to ask the interviewer"
            ],
            "recommendations": [
                "Practice common interview questions for your industry",
                "Research companies before interviews",
                "Record yourself practicing to improve delivery"
            ],
            "score": self._calculate_score(history),
            "detailed_analysis": {
                "communication_skills": "You communicated clearly. Practice being more concise and structured.",
                "technical_knowledge": "Demonstrated basic knowledge. Research role-specific technical requirements.",
                "professionalism": "Maintained professional tone throughout.",
                "answer_structure": "Answers were conversational. Practice using structured frameworks like STAR."
            },
            "fallback_used": True,
            "role": role
        }