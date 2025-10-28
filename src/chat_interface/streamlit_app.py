"""Streamlit chat interface for the BigQuery chatbot."""

import streamlit as st
import requests
import json
import time
import uuid
from datetime import datetime
from typing import Dict, Any

# Configure Streamlit page
st.set_page_config(
    page_title="Airbnb Metrics Chatbot",
    page_icon=":house:",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API Configuration
API_BASE_URL = "http://localhost:9000"
API_KEY = "demo-key-12345"

# Custom CSS for better chat interface
st.markdown("""
<style>
    .chat-message {
        padding: 1rem;
        border-radius: 0.5rem;
        margin-bottom: 1rem;
        display: flex;
        align-items: center;
    }
    .chat-message.user {
        background-color: #2b313e;
        color: white;
    }
    .chat-message.bot {
        background-color: #f0f2f6;
        color: black;
    }
    .chat-message .avatar {
        width: 2rem;
        height: 2rem;
        border-radius: 50%;
        margin-right: 1rem;
    }
    .stButton > button {
        width: 100%;
    }
</style>
""", unsafe_allow_html=True)


def initialize_session():
    """Initialize or get existing session."""
    if "session_id" not in st.session_state or st.session_state.session_id is None:
        try:
            response = requests.post(
                f"{API_BASE_URL}/api/v1/session/new",
                headers={"X-API-Key": API_KEY},
                json={"user_type": "human"}
            )
            if response.status_code == 200:
                st.session_state.session_id = response.json()["session_id"]
            else:
                st.error("Failed to create session")
                st.session_state.session_id = None
                return None
        except Exception as e:
            st.warning(f"Failed to connect to API: {e}")
            st.warning("Using fallback session ID. Some features may not work properly.")
            # Generate a fallback session ID
            st.session_state.session_id = f"fallback_{uuid.uuid4().hex[:8]}"
    
    return st.session_state.session_id


def send_message(message: str) -> Dict[str, Any]:
    """Send message to the chatbot API."""
    try:
        # Get session_id safely
        session_id = st.session_state.get("session_id", "fallback_session")
        
        response = requests.post(
            f"{API_BASE_URL}/api/v1/chat",
            headers={"X-API-Key": API_KEY},
            json={
                "session_id": session_id,
                "message": message,
                "user_type": "human"
            }
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            return {
                "success": False,
                "response": f"API Error: {response.status_code}",
                "error": response.text
            }
    except Exception as e:
        return {
            "success": False,
            "response": f"Connection Error: {str(e)}",
            "error": str(e)
        }


def display_chat_message(message: str, is_user: bool = True):
    """Display a chat message with appropriate styling."""
    if is_user:
        st.markdown(f"""
        <div class="chat-message user">
            <div class="avatar">👤</div>
            <div>{message}</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div class="chat-message bot">
            <div class="avatar">🤖</div>
            <div>{message}</div>
        </div>
        """, unsafe_allow_html=True)


def main():
    """Main Streamlit application."""
    
    # Header
    st.title(":house: Airbnb Metrics Chatbot")
    st.markdown("Ask me anything about your Airbnb quarterly metrics data!")
    
    # Initialize session
    session_id = initialize_session()
    if not session_id:
        st.error("Unable to initialize session. Please check if the API backend is running.")
        st.stop()
    
    # Sidebar
    with st.sidebar:
        st.header("Data Overview")
        
        # Show available data
        try:
            response = requests.get(
                f"{API_BASE_URL}/api/v1/datasets",
                headers={"X-API-Key": API_KEY}
            )
            if response.status_code == 200:
                data_info = response.json()
                st.subheader("Available Categories:")
                for category in data_info.get("metric_categories", []):
                    st.write(f"• {category}")
                
                st.subheader("Available Quarters:")
                for quarter in data_info.get("available_quarters", [])[-5:]:
                    st.write(f"• {quarter}")
        except:
            st.write("Unable to load data overview")
        
        st.divider()
        
        # Session info
        st.subheader("Session Info")
        if session_id:
            st.write(f"Session ID: `{session_id[:8]}...`")
        else:
            st.write("Session ID: Not available")
        
        # Clear chat button
        if st.button("Clear Chat", type="secondary"):
            st.session_state.messages = []
            st.rerun()
    
    # Initialize chat history
    if "messages" not in st.session_state:
        st.session_state.messages = []
        
        # Add welcome message
        welcome_message = """Hello! I'm your Airbnb metrics assistant. I can help you understand your business data through natural language questions.

You can ask me things like:
• "What was our revenue in Q2 2024?"
• "How many bookings did we have last quarter?"
• "Compare our performance between Q1 and Q2 2024"
• "What are our top metrics this year?"

What would you like to know about your data?"""
        
        st.session_state.messages.append({
            "role": "assistant",
            "content": welcome_message
        })
    
    # Display chat messages
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    
    # Chat input
    if prompt := st.chat_input("Ask me about your Airbnb metrics..."):
        # Add user message to chat history
        st.session_state.messages.append({"role": "user", "content": prompt})
        
        # Display user message
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Get bot response
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                response = send_message(prompt)
                
                # Debug: Check response type
                if not isinstance(response, dict):
                    st.error(f"Unexpected response type: {type(response)}")
                    st.error(f"Response content: {response}")
                    bot_message = "Sorry, I received an unexpected response format."
                elif response.get("success", False):
                    bot_message = response.get("response", "No response received")
                else:
                    error_msg = response.get('error', response.get('response', 'Unknown error'))
                    bot_message = f"Sorry, I encountered an error: {error_msg}"
                
                st.markdown(bot_message)
                
                # Add bot response to chat history
                st.session_state.messages.append({"role": "assistant", "content": bot_message})
    
    # Footer
    st.markdown("---")
    st.markdown(
        "**Tip**: Ask specific questions about your metrics, or say 'what data do you have?' to explore available information."
    )


if __name__ == "__main__":
    main()
