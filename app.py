"""
Code Execution Chat - Main Application
A Streamlit chat application that executes Python and Node.js code in E2B sandboxes
"""

import streamlit as st
import logging
import atexit
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables
load_dotenv()

# Import local modules
from src.config import AppConfig, APIKeys, CUSTOM_CSS
from src.sandbox import SandboxExecutor
from src.chat import ChatHandler
from src.ui import (
    render_sidebar,
    display_code_setup,
    display_execution_result,
    display_chat_messages,
    display_execution_logs_footer
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Load configuration
config = AppConfig()

# Configure Streamlit page
st.set_page_config(
    page_title=config.page_title,
    page_icon=config.page_icon,
    layout=config.layout,
    initial_sidebar_state="expanded"
)

# Apply custom CSS
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ============================================================================
# Session State Initialization
# ============================================================================

def init_session_state():
    """Initialize all session state variables"""
    if "messages" not in st.session_state:
        st.session_state.messages = []
        logger.info("Initialized new chat session")
    
    if "api_keys" not in st.session_state:
        st.session_state.api_keys = APIKeys.from_env()
        if st.session_state.api_keys.openai_api_key:
            logger.info("OpenAI API key loaded from environment")
        if st.session_state.api_keys.e2b_api_key:
            logger.info("E2B API key loaded from environment")
    
    if "openai_client" not in st.session_state:
        if st.session_state.api_keys.openai_api_key:
            st.session_state.openai_client = OpenAI(
                api_key=st.session_state.api_keys.openai_api_key
            )
        else:
            st.session_state.openai_client = None
    
    if "executor" not in st.session_state:
        if st.session_state.api_keys.e2b_api_key:
            st.session_state.executor = SandboxExecutor(
                st.session_state.api_keys.e2b_api_key
            )
        else:
            st.session_state.executor = None
    
    if "execution_logs" not in st.session_state:
        st.session_state.execution_logs = []
    
    if "show_logs" not in st.session_state:
        st.session_state.show_logs = True


init_session_state()


# ============================================================================
# Callback Functions
# ============================================================================

def cleanup_all_sandboxes():
    """Clean up all active sandboxes"""
    try:
        if hasattr(st, 'session_state') and hasattr(st.session_state, 'executor'):
            if st.session_state.executor:
                st.session_state.executor.cleanup_all()
                logger.info("All sandboxes cleaned up")
    except Exception as e:
        pass  # Silently ignore errors during cleanup


def on_clear_chat():
    """Handle clear chat button"""
    cleanup_all_sandboxes()
    st.session_state.messages = []
    st.session_state.execution_logs = []
    logger.info("Chat history cleared by user")


def on_stop_sandboxes():
    """Handle stop sandboxes button"""
    cleanup_all_sandboxes()
    logger.info("User manually stopped all sandboxes")


def on_update_keys(openai_key: str, e2b_key: str):
    """Handle API key updates"""
    if openai_key:
        st.session_state.api_keys.openai_api_key = openai_key
        st.session_state.openai_client = OpenAI(api_key=openai_key)
        logger.info("OpenAI API key updated via UI")
    
    if e2b_key:
        st.session_state.api_keys.e2b_api_key = e2b_key
        st.session_state.executor = SandboxExecutor(e2b_key)
        logger.info("E2B API key updated via UI")


# Register cleanup on exit
atexit.register(cleanup_all_sandboxes)


# ============================================================================
# Main Application
# ============================================================================

def main():
    """Main application entry point"""
    
    # Get active sandboxes list
    active_sandboxes = []
    if st.session_state.executor:
        active_sandboxes = st.session_state.executor.active_sandboxes
    
    # Render sidebar and get settings
    model, temperature = render_sidebar(
        config=config,
        api_keys=st.session_state.api_keys,
        active_sandboxes=active_sandboxes,
        on_clear_chat=on_clear_chat,
        on_stop_sandboxes=on_stop_sandboxes,
        on_update_keys=on_update_keys
    )
    
    # Main chat interface
    st.title("💬 Code Execution Chat")
    st.markdown("Ask me to create and run applications in Python, Node.js, Express, and more!")
    
    # Check if API keys are configured
    if not st.session_state.api_keys.is_configured:
        st.warning("⚠️ Please configure your API keys in the sidebar to get started.")
        st.stop()
    
    # Display existing chat messages
    display_chat_messages(st.session_state.messages)
    
    # Chat input
    if prompt := st.chat_input("Ask me to create and run code..."):
        logger.info(f"User prompt received: {prompt[:100]}...")
        
        # Add and display user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Create chat handler
        chat_handler = ChatHandler(
            openai_client=st.session_state.openai_client,
            executor=st.session_state.executor
        )
        
        try:
            # Get AI response
            with st.spinner("🤔 Thinking..."):
                response_message = chat_handler.get_response(
                    messages=st.session_state.messages,
                    model=model,
                    temperature=temperature
                )
            
            # Check if function calling is needed
            if response_message.tool_calls:
                logger.info(f"OpenAI requested {len(response_message.tool_calls)} tool calls")
                
                # Add assistant message with tool calls
                assistant_msg = ChatHandler.format_assistant_message(response_message)
                st.session_state.messages.append(assistant_msg)
                
                # Process tool calls with UI callbacks
                st.session_state.messages = chat_handler.process_tool_calls(
                    tool_calls=response_message.tool_calls,
                    messages=st.session_state.messages,
                    on_code_setup=display_code_setup,
                    on_result=lambda r: display_execution_result(r, st.session_state.show_logs)
                )
                
                # Get final response
                with st.spinner("🤔 Analyzing results..."):
                    final_message = chat_handler.get_final_response(
                        messages=st.session_state.messages,
                        model=model,
                        temperature=temperature
                    )
                
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": final_message
                })
                
                # Display final response
                with st.chat_message("assistant"):
                    st.markdown(final_message)
            
            else:
                # Regular response without function calling
                logger.info("No tool calls needed, displaying direct response")
                assistant_message = response_message.content
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": assistant_message
                })
                
                with st.chat_message("assistant"):
                    st.markdown(assistant_message)
        
        except Exception as e:
            error_msg = f"Error: {str(e)}"
            logger.error(f"Error in chat processing: {error_msg}")
            st.error(f"❌ {error_msg}")
            st.session_state.messages.append({
                "role": "assistant",
                "content": f"I encountered an error: {str(e)}"
            })
    
    # Display execution logs footer
    display_execution_logs_footer(st.session_state.execution_logs)


if __name__ == "__main__":
    main()
