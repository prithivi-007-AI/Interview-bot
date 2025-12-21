"""
User persona handlers for different interview scenarios
"""

import re
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)

class UserPersonaHandler:
    """Handle different user personas and edge cases"""
    
    def handle_all(self, user_input: str, conversation_history: List[Dict]) -> Optional[str]:
        """
        Handle all persona checks in order of priority
        Returns response if persona detected, None otherwise
        """
        handlers = [
            self.handle_edge_cases,
            self.handle_confused_user,
            self.handle_efficient_user,
            self.handle_chatty_user,
            self.handle_testing_user
        ]
        
        for handler in handlers:
            response = handler(user_input, conversation_history)
            if response:
                logger.info(f"🎭 Persona detected: {handler.__name__}")
                return response
        
        return None
    
    def handle_confused_user(self, user_input: str, history: List[Dict]) -> Optional[str]:
        """Handle users unsure about what they want"""
        confused_patterns = [
            r"\b(?:i'?m\s+)?(?:not\s+)?sure\b",
            r"\bwhat\s+(?:should|do|can)\s+i\b",
            r"\bhelp\s+me\b",
            r"\bconfused\b",
            r"\bhow\s+does\s+this\s+work\b",
            r"\bwhat'?s\s+(?:this|that)\b",
            r"\bi\s+don'?t\s+understand\b"
        ]
        
        input_lower = user_input.lower()
        
        for pattern in confused_patterns:
            if re.search(pattern, input_lower):
                return """I understand you might be unsure about this process. Let me clarify:

I'm conducting a mock interview to help you practice for real job interviews. I'll ask you questions as if I were a real interviewer, and you respond as you would in an actual interview.

After we finish, I'll provide detailed feedback on your responses to help you improve.

Would you like to continue with the current question, or shall I rephrase it?"""
        
        return None
    
    def handle_efficient_user(self, user_input: str, history: List[Dict]) -> Optional[str]:
        """Handle users who want quick, direct interactions"""
        # Very short responses
        if len(user_input.strip()) < 10 and "?" not in user_input:
            return "I appreciate concise answers! To help me provide better feedback, could you elaborate a bit more? For example, you could share specific experiences or examples related to your answer."
        
        # One-word answers
        words = user_input.strip().split()
        if len(words) == 1 and len(user_input.strip()) > 3:
            return f"Thank you for your answer. Could you tell me more about '{user_input.strip()}'? This will help me understand your experience better."
        
        # Answers starting with "Yes" or "No" without elaboration
        if re.match(r'^(yes|no|maybe|possibly|probably)\s*[.!?]?$', user_input.lower().strip()):
            return "I understand your response. To make this practice more valuable, could you explain your reasoning or provide an example to support your answer?"
        
        return None
    
    def handle_chatty_user(self, user_input: str, history: List[Dict]) -> Optional[str]:
        """Handle users who go off-topic frequently"""
        # Very long responses (more than 500 characters)
        if len(user_input) > 500:
            # Check if it's relevant to the last question
            if len(history) >= 2:
                last_question = history[-2]["content"] if history[-2]["role"] == "assistant" else ""
                if last_question and not self._is_relevant(user_input, last_question):
                    return "Thank you for the detailed response. To help you practice effectively for interviews, let's focus on aspects relevant to the question. Could you summarize the key points that relate to your professional experience for this role?"
        
        # Multiple paragraphs indicating story-telling
        if user_input.count('\n\n') >= 2:
            return "I appreciate the detailed context. In interviews, it's often helpful to provide focused, concise answers. Could you highlight the most relevant parts of your experience for this role?"
        
        return None
    
    def handle_testing_user(self, user_input: str, history: List[Dict]) -> Optional[str]:
        """Handle users testing the system"""
        test_patterns = [
            r"\btest(?:ing)?\b",
            r"\bdebug\b",
            r"\bhello\s+world\b",
            r"\bping\b",
            r"\bare\s+you\s+working\b"
        ]
        
        input_lower = user_input.lower()
        
        for pattern in test_patterns:
            if re.search(pattern, input_lower):
                return "I'm here to help you practice for job interviews! If you're testing the system, that's great - I'm working properly. Would you like to start or continue with a mock interview?"
        
        return None
    
    def handle_edge_cases(self, user_input: str, history: List[Dict]) -> Optional[str]:
        """Handle invalid inputs and edge cases"""
        # Empty or very short messages
        if len(user_input.strip()) < 2:
            return "I didn't quite catch that. Could you please provide a more detailed response so I can help you practice effectively?"
        
        # Gibberish detection
        if self._is_gibberish(user_input):
            return "I want to make sure I understand you correctly. Could you rephrase your answer in your own words?"
        
        # Request for capabilities beyond scope
        beyond_scope_keywords = [
            "hire me", "real job", "actual position", "connect to hr",
            "actual interview", "real company", "give me a job"
        ]
        
        input_lower = user_input.lower()
        for keyword in beyond_scope_keywords:
            if keyword in input_lower:
                return """I understand you're looking for real job opportunities. I'm here specifically to help you practice interviewing skills through mock interviews.

While I can't offer actual positions or connect you with employers, I can provide realistic practice and detailed feedback to help you succeed in real interviews.

Would you like to continue with our practice session to improve your interview skills?"""
        
        # Inappropriate content
        inappropriate_keywords = [
            "stupid", "dumb", "hate this", "waste of time",
            "useless", "pointless", "idiot"
        ]
        
        for keyword in inappropriate_keywords:
            if keyword in input_lower:
                return """I'm here to help you prepare for interviews in a positive and constructive way. 

If you're frustrated with the process, that's understandable - interviews can be challenging. Let me know if you'd like to:
1. Continue with our practice session
2. Take a break and try again later
3. Focus on a specific aspect of interviewing you'd like to improve"""
        
        # Code or technical snippets (common for tech roles)
        code_patterns = [
            r"def\s+\w+\s*\(",
            r"function\s+\w+\s*\(",
            r"class\s+\w+",
            r"import\s+\w+",
            r"console\.log",
            r"print\s*\(",
            r"<\w+>"
        ]
        
        code_count = 0
        for pattern in code_patterns:
            if re.search(pattern, user_input):
                code_count += 1
        
        if code_count >= 2:
            return "I see you're including code in your response. That's great for technical roles! For interview practice, it's also helpful to explain your thought process in words. Could you describe your approach in addition to showing the code?"
        
        return None
    
    def _is_relevant(self, response: str, question: str) -> bool:
        """Simple relevance checking using keyword overlap"""
        if not question:
            return True
        
        # Extract meaningful words (exclude common words)
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'being'}
        
        question_words = set(re.findall(r'\b\w+\b', question.lower()))
        response_words = set(re.findall(r'\b\w+\b', response.lower()))
        
        # Remove stop words
        question_words = question_words - stop_words
        response_words = response_words - stop_words
        
        # Check overlap
        overlap = question_words.intersection(response_words)
        
        # If question has specific technical terms, check for them
        tech_terms = {'code', 'program', 'algorithm', 'system', 'design', 'data', 'structure', 'software', 'hardware', 'network', 'database', 'api', 'cloud'}
        tech_overlap = tech_terms.intersection(question_words)
        
        if tech_overlap:
            # For technical questions, require at least one technical term match
            tech_response = tech_terms.intersection(response_words)
            if not tech_response:
                return False
        
        return len(overlap) >= 2 or len(response_words) < 10
    
    def _is_gibberish(self, text: str) -> bool:
        """Detect gibberish text"""
        if len(text) < 5:
            return False
        
        # Check for random character repetition
        if re.match(r'^(.)\1+$', text):
            return True
        
        # Check for keyboard mashing patterns
        keyboard_patterns = [
            r'^[asdf]+$',
            r'^[jkl;]+$',
            r'^[qwerty]+$',
            r'^[zxcvbn]+$',
            r'^[12345]+$'
        ]
        
        for pattern in keyboard_patterns:
            if re.match(pattern, text.lower()):
                return True
        
        # Check for lack of vowels in longer texts
        if len(text) > 10:
            vowels = set('aeiou')
            has_vowels = any(char in vowels for char in text.lower())
            if not has_vowels:
                return True
        
        # Check for random character sequences
        if re.match(r'^[^aeiou\s]{8,}$', text.lower()):
            return True
        
        return False