import streamlit as st
import requests
import json
import base64
import time
from datetime import datetime
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from config import config

# Page configuration
st.set_page_config(
    page_title="Interview Practice Partner",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'Get Help': 'https://github.com/yourusername/interview-practice-partner',
        'Report a bug': "https://github.com/yourusername/interview-practice-partner/issues",
        'About': "# Interview Practice Partner\nAI-powered mock interview platform"
    }
)

# Custom CSS
def load_css():
    st.markdown("""
    <style>
    /* Main styles */
    .main-header {
        font-size: 3rem;
        background: linear-gradient(45deg, #1E88E5, #0D47A1);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 2rem;
        font-weight: 800;
    }
    
    .sub-header {
        font-size: 1.5rem;
        color: #424242;
        margin-bottom: 1.5rem;
        font-weight: 600;
    }
    
    /* Card styles */
    .interview-card {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        border-radius: 15px;
        padding: 2rem;
        margin: 1rem 0;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        border-left: 5px solid #1E88E5;
    }
    
    .feedback-card {
        background: linear-gradient(135deg, #e3f2fd 0%, #bbdefb 100%);
        border-radius: 15px;
        padding: 2rem;
        margin: 1rem 0;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        border-left: 5px solid #4CAF50;
    }
    
    /* Message bubbles */
    .interviewer-message {
        background: #E3F2FD;
        border-radius: 15px 15px 15px 0;
        padding: 1rem;
        margin: 0.5rem 0;
        max-width: 80%;
        align-self: flex-start;
    }
    
    .user-message {
        background: #F3E5F5;
        border-radius: 15px 15px 0 15px;
        padding: 1rem;
        margin: 0.5rem 0;
        max-width: 80%;
        align-self: flex-end;
        margin-left: auto;
    }
    
    /* Button styles */
    .stButton > button {
        background: linear-gradient(45deg, #1E88E5, #0D47A1);
        color: white;
        border: none;
        padding: 0.75rem 1.5rem;
        border-radius: 25px;
        font-weight: 600;
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(30, 136, 229, 0.4);
    }
    
    /* Progress bar */
    .stProgress > div > div > div {
        background: linear-gradient(45deg, #1E88E5, #0D47A1);
    }
    
    /* Score circle */
    .score-circle {
        width: 100px;
        height: 100px;
        border-radius: 50%;
        background: linear-gradient(45deg, #4CAF50, #2E7D32);
        display: flex;
        align-items: center;
        justify-content: center;
        color: white;
        font-size: 2rem;
        font-weight: bold;
        margin: 0 auto;
    }
    
    /* Status indicators */
    .status-active {
        color: #4CAF50;
        font-weight: bold;
    }
    
    .status-completed {
        color: #FF9800;
        font-weight: bold;
    }
    </style>
    """, unsafe_allow_html=True)

# Initialize session state
def init_session_state():
    """Initialize all session state variables"""
    defaults = {
        "session_id": None,
        "conversation_history": [],
        "interview_started": False,
        "current_role": None,
        "current_experience": "mid",
        "user_name": "Anonymous",
        "current_question": 1,
        "feedback_data": None,
        "feedback_generated": False,
        "audio_bytes": None,
        "show_voice_input": False
    }
    
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

# API functions
def make_api_request(endpoint, method="POST", data=None):
    """Make API request to backend"""
    url = f"{config.BACKEND_URL}{endpoint}"
    
    try:
        if method == "POST":
            response = requests.post(url, json=data)
        else:  # GET
            response = requests.get(url, params=data)
        
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"API Error: {response.status_code} - {response.text}")
            return None
    except requests.exceptions.ConnectionError:
        st.error("⚠️ Cannot connect to backend server. Please make sure the backend is running on port 8000.")
        return None
    except Exception as e:
        st.error(f"Error: {str(e)}")
        return None

def start_interview(role, experience_level, user_name):
    """Start a new interview session"""
    data = {
        "role": role,
        "experience_level": experience_level,
        "user_name": user_name
    }
    
    response = make_api_request("/api/interview/start", data=data)
    
    if response and response.get("success"):
        st.session_state.session_id = response["session_id"]
        st.session_state.conversation_history = response["conversation_history"]
        st.session_state.interview_started = True
        st.session_state.current_role = role
        st.session_state.current_experience = experience_level
        st.session_state.user_name = user_name
        st.session_state.current_question = 1
        st.session_state.feedback_generated = False
        st.session_state.feedback_data = None
        
        st.success(f"🎯 Interview started for {role} ({experience_level} level)")
        time.sleep(1)
        st.rerun()
    else:
        st.error("Failed to start interview")

def continue_interview(user_input):
    """Continue interview with user response"""
    if not st.session_state.session_id:
        st.error("No active interview session")
        return
    
    data = {
        "session_id": st.session_state.session_id,
        "user_input": user_input
    }
    
    response = make_api_request("/api/interview/continue", data=data)
    
    if response and response.get("success"):
        st.session_state.conversation_history = response["conversation_history"]
        st.session_state.current_question = response["current_question"]
        
        if not response["should_continue"]:
            st.session_state.interview_started = False
            generate_feedback()
        else:
            st.rerun()
    else:
        st.error("Failed to continue interview")

def generate_feedback():
    """Generate feedback for completed interview"""
    if not st.session_state.session_id:
        st.error("No interview session found")
        return
    
    data = {
        "session_id": st.session_state.session_id
    }
    
    with st.spinner("🎯 Analyzing your interview and generating feedback..."):
        response = make_api_request("/api/interview/feedback", data=data)
        
        if response and response.get("success"):
            st.session_state.feedback_data = response["feedback"]
            st.session_state.feedback_generated = True
            st.session_state.interview_started = False
            st.success("✅ Feedback generated successfully!")
            time.sleep(1)
            st.rerun()
        else:
            st.error("Failed to generate feedback")

# UI Components
def show_welcome_screen():
    """Show welcome screen when no interview is active"""
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown('<h1 class="main-header">🎯 Interview Practice Partner</h1>', unsafe_allow_html=True)
        
        st.markdown("""
        <div style='text-align: center; margin-bottom: 2rem;'>
            <p style='font-size: 1.2rem; color: #666;'>
            AI-powered mock interviews to help you land your dream job
            </p>
        </div>
        """, unsafe_allow_html=True)
    
    # Features showcase
    st.markdown("### ✨ Features")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown("""
        <div style='text-align: center; padding: 1rem;'>
            <div style='font-size: 2rem;'>🤖</div>
            <h4>AI-Powered</h4>
            <p>Realistic interviews using Google Gemini AI</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div style='text-align: center; padding: 1rem;'>
            <div style='font-size: 2rem;'>🎯</div>
            <h4>Role-Specific</h4>
            <p>Tailored questions for your target role</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div style='text-align: center; padding: 1rem;'>
            <div style='font-size: 2rem;'>📊</div>
            <h4>Detailed Feedback</h4>
            <p>Comprehensive analysis of your performance</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown("""
        <div style='text-align: center; padding: 1rem;'>
            <div style='font-size: 2rem;'>🎤</div>
            <h4>Voice Support</h4>
            <p>Practice with voice or text responses</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Setup section
    st.markdown("### 🚀 Get Started")
    
    with st.form("interview_setup"):
        col1, col2 = st.columns(2)
        
        with col1:
            role = st.selectbox(
                "Select Role",
                ["Software Engineer", "Data Scientist", "Product Manager", 
                 "Sales", "Marketing", "Business Analyst", "Custom"],
                help="Choose the role you want to practice for"
            )
            
            if role == "Custom":
                role = st.text_input("Enter custom role")
        
        with col2:
            experience_level = st.select_slider(
                "Experience Level",
                options=["Junior", "Mid", "Senior", "Executive"],
                value="Mid",
                help="Select your experience level for appropriate questions"
            )
        
        user_name = st.text_input(
            "Your Name (Optional)",
            placeholder="Enter your name for session tracking",
            help="This helps us track your progress across sessions"
        )
        
        col1, col2, col3 = st.columns([1, 2, 1])
        
        with col2:
            start_button = st.form_submit_button(
                "🚀 Start Mock Interview",
                type="primary",
                use_container_width=True
            )
        
        if start_button and role:
            if user_name:
                st.session_state.user_name = user_name
            start_interview(role, experience_level, st.session_state.user_name)

def show_interview_screen():
    """Show the active interview screen"""
    st.markdown(f'<h2 class="sub-header">💬 Mock Interview: {st.session_state.current_role} ({st.session_state.current_experience} Level)</h2>', unsafe_allow_html=True)
    
    # Interview progress
    progress = min(st.session_state.current_question / 12, 1.0)
    st.progress(progress, text=f"Question {st.session_state.current_question} of ~12")
    
    # Conversation history
    st.markdown("### 📝 Conversation")
    
    chat_container = st.container()
    
    with chat_container:
        for i, msg in enumerate(st.session_state.conversation_history):
            if msg["role"] == "system":
                continue
            
            if msg["role"] == "assistant":
                st.markdown(f"""
                <div class="interviewer-message">
                    <strong>🤵 Interviewer:</strong> {msg['content']}
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="user-message">
                    <strong>👤 You:</strong> {msg['content']}
                </div>
                """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Response section
    st.markdown("### 💭 Your Response")
    
    # Voice input option (simplified for now)
    if config.ENABLE_VOICE:
        with st.expander("🎤 Voice Input (Beta)", expanded=False):
            st.info("Voice input is in beta. For now, please type your response below.")
            # In a real implementation, you would integrate audio recording here
    
    # Text input
    response = st.text_area(
        "Type your response here:",
        placeholder="Enter your answer to the interviewer's question...",
        height=150,
        key="response_input"
    )
    
    col1, col2, col3 = st.columns([2, 1, 2])
    
    with col2:
        if st.button("📤 Submit Answer", use_container_width=True, type="primary"):
            if response.strip():
                continue_interview(response.strip())
            else:
                st.warning("Please enter a response before submitting.")
    
    with col3:
        if st.button("⏹️ End Interview & Get Feedback", use_container_width=True):
            if st.session_state.current_question > 3:  # At least 3 questions answered
                st.session_state.interview_started = False
                generate_feedback()
            else:
                st.warning("Please answer at least 3 questions before ending the interview.")

def show_feedback_screen():
    """Show feedback after interview completion"""
    if not st.session_state.feedback_data:
        st.error("No feedback data available")
        return
    
    feedback = st.session_state.feedback_data
    
    st.markdown('<h1 class="main-header">📊 Interview Feedback</h1>', unsafe_allow_html=True)
    
    st.markdown(f"""
    <div style='text-align: center; margin-bottom: 2rem;'>
        <p style='font-size: 1.2rem; color: #666;'>
        Feedback for your {st.session_state.current_role} interview ({st.session_state.current_experience} level)
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Overall Score
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("### 🎯 Overall Score")
        st.markdown(f"""
        <div class="score-circle">
            {feedback.get('score', 70)}/100
        </div>
        """, unsafe_allow_html=True)
    
    # Overall Assessment
    st.markdown("### 📝 Overall Assessment")
    st.markdown(f'<div class="feedback-card">{feedback.get("overall_assessment", "No assessment available.")}</div>', unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    # Strengths
    with col1:
        st.markdown("### ✅ Strengths")
        strengths = feedback.get("strengths", [])
        if strengths:
            for strength in strengths[:5]:  # Show max 5 strengths
                st.success(f"• {strength}")
        else:
            st.info("No specific strengths identified.")
    
    # Areas for Improvement
    with col2:
        st.markdown("### 📈 Areas for Improvement")
        improvements = feedback.get("improvement_areas", [])
        if improvements:
            for improvement in improvements[:5]:  # Show max 5 improvements
                st.warning(f"• {improvement}")
        else:
            st.info("No specific improvement areas identified.")
    
    # Recommendations
    st.markdown("### 💡 Recommendations")
    recommendations = feedback.get("recommendations", [])
    if recommendations:
        for rec in recommendations[:3]:  # Show max 3 recommendations
            st.info(f"🎯 {rec}")
    else:
        st.info("No specific recommendations available.")
    
    # Detailed Analysis
    st.markdown("### 🔍 Detailed Analysis")
    detailed = feedback.get("detailed_analysis", {})
    
    if detailed:
        for category, analysis in detailed.items():
            with st.expander(f"{category.replace('_', ' ').title()}"):
                st.write(analysis)
    else:
        st.info("No detailed analysis available.")
    
    st.markdown("---")
    
    # Action buttons
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("🔄 Practice Again", use_container_width=True):
            # Reset for new interview
            for key in ["session_id", "conversation_history", "feedback_data", 
                       "interview_started", "feedback_generated"]:
                if key in st.session_state:
                    st.session_state[key] = None if key == "feedback_data" else False
            
            st.session_state.conversation_history = []
            st.rerun()
    
    with col2:
        if st.button("💾 Download Feedback", use_container_width=True):
            # Create downloadable feedback
            feedback_json = json.dumps(feedback, indent=2)
            st.download_button(
                label="Click to download",
                data=feedback_json,
                file_name=f"interview_feedback_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json",
                use_container_width=True
            )
    
    with col3:
        if st.button("🏠 Back to Home", use_container_width=True):
            # Reset everything
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()

def show_sidebar():
    """Show sidebar with session info and controls"""
    with st.sidebar:
        st.markdown("### ⚙️ Controls")
        
        if st.session_state.interview_started:
            st.markdown(f"**Session ID:** `{st.session_state.session_id}`")
            st.markdown(f"**Role:** {st.session_state.current_role}")
            st.markdown(f"**Level:** {st.session_state.current_experience}")
            st.markdown(f"**Question:** {st.session_state.current_question}")
            
            if st.button("⏹️ End Interview Early", use_container_width=True):
                if st.session_state.current_question > 2:
                    st.session_state.interview_started = False
                    generate_feedback()
                else:
                    st.warning("Please answer at least 3 questions before ending.")
        
        st.markdown("---")
        
        st.markdown("### 🎭 Test Scenarios")
        with st.expander("Try these user types"):
            st.markdown("""
            **🤔 Confused User:**
            ```
            I'm not sure what to say...
            What should I do here?
            ```
            
            **⚡ Efficient User:**
            ```
            Yes
            No
            5 years experience
            ```
            
            **💬 Chatty User:**
            Long, off-topic stories about personal experiences
            
            **🎯 Edge Cases:**
            ```
            asdfghjkl
            Can you hire me?
            Test test test
            ```
            """)
        
        st.markdown("---")
        
        st.markdown("### 📊 System Status")
        
        # Check backend connection
        try:
            response = requests.get(f"{config.BACKEND_URL}/health", timeout=2)
            if response.status_code == 200:
                st.success("✅ Backend: Connected")
            else:
                st.error("❌ Backend: Error")
        except:
            st.error("❌ Backend: Not connected")
        
        # Check Gemini API (simplified)
        if config.GOOGLE_API_KEY and len(config.GOOGLE_API_KEY) > 10:
            st.success("✅ Gemini AI: Configured")
        else:
            st.error("❌ Gemini AI: Not configured")
        
        # Check Supabase
        if config.SUPABASE_URL and config.SUPABASE_KEY:
            st.success("✅ Database: Configured")
        else:
            st.warning("⚠️ Database: Not configured")
        
        st.markdown("---")
        
        st.markdown(f"**Version:** {config.__version__}")
        st.markdown("Made with ❤️ using Streamlit & Gemini AI")

# Main application
def main():
    """Main application entry point"""
    # Load CSS
    load_css()
    
    # Initialize session state
    init_session_state()
    
    # Show sidebar
    show_sidebar()
    
    # Main content based on state
    if st.session_state.feedback_generated:
        show_feedback_screen()
    elif st.session_state.interview_started:
        show_interview_screen()
    else:
        show_welcome_screen()

if __name__ == "__main__":
    # Validate configuration
    try:
        config.validate_config()
    except ValueError as e:
        st.error(f"❌ Configuration Error: {e}")
        st.info("Please check your .env file and ensure all required variables are set.")
        st.stop()
    
    main()