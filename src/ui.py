"""
UI Components Module
Streamlit UI components for the Code Execution Chat
"""

import streamlit as st
import base64
import json
import logging
from typing import Dict, List, Any, Optional

from .sandbox import ExecutionResult

logger = logging.getLogger(__name__)


def render_sidebar(
    config,
    api_keys,
    active_sandboxes: List[str],
    on_clear_chat,
    on_stop_sandboxes,
    on_update_keys
) -> tuple:
    """
    Render the sidebar with configuration options
    
    Returns:
        Tuple of (model, temperature)
    """
    import os
    
    with st.sidebar:
        st.title("💻 Code Execution Chat")
        st.markdown("---")
        
        # API Keys configuration
        st.subheader("⚙️ Configuration")
        
        openai_key = st.text_input(
            "OpenAI API Key",
            value=api_keys.openai_api_key or "",
            type="password",
            help="Your OpenAI API key"
        )
        
        e2b_key = st.text_input(
            "E2B API Key",
            value=api_keys.e2b_api_key or "",
            type="password",
            help="Your E2B API key for sandbox execution"
        )
        
        if st.button("Update Keys"):
            on_update_keys(openai_key, e2b_key)
            st.success("Keys updated successfully!")
        
        st.markdown("---")
        
        # Active sandboxes indicator
        st.subheader("🖥️ Active Sandboxes")
        if active_sandboxes:
            st.info(f"**{len(active_sandboxes)}** sandbox(es) running")
            with st.expander("View Sandbox IDs"):
                for sandbox_id in active_sandboxes:
                    st.code(sandbox_id, language=None)
        else:
            st.success("No active sandboxes")
        
        st.markdown("---")
        
        # Logs toggle
        st.subheader("🔍 Debug Logs")
        show_logs = st.checkbox(
            "Show execution logs",
            value=st.session_state.get("show_logs", True),
            help="Display detailed logs during code execution"
        )
        st.session_state.show_logs = show_logs
        
        if st.button("📄 View Log File", use_container_width=True):
            if os.path.exists("app.log"):
                with open("app.log", "r") as f:
                    log_content = f.read()
                st.text_area("Application Logs", log_content, height=300)
            else:
                st.info("No log file found yet")
        
        st.markdown("---")
        
        # Model selection
        st.subheader("🤖 Model Settings")
        model = st.selectbox(
            "Select Model",
            list(config.available_models),
            index=0
        )
        
        temperature = st.slider(
            "Temperature",
            min_value=0.0,
            max_value=2.0,
            value=config.default_temperature,
            step=0.1,
            help="Higher values make output more random"
        )
        
        st.markdown("---")
        
        # Supported environments
        st.subheader("🛠️ Supported Environments")
        st.markdown("""
        - 🐍 Python (with pip packages)
        - 🟢 Node.js (with npm packages)
        - 🚀 Express.js applications
        - 📦 Any system packages
        """)
        
        st.markdown("---")
        
        # Clear chat button
        if st.button("🗑️ Clear Chat", use_container_width=True):
            on_clear_chat()
            st.rerun()
        
        # Stop all sandboxes button
        if st.button("🛑 Stop All Sandboxes", use_container_width=True, type="secondary"):
            on_stop_sandboxes()
            st.success("All active sandboxes stopped")
        
        st.markdown("---")
        st.markdown("Currently supports python and javascript (nodejs) code execution.")
        st.markdown("### Examples:")
        st.markdown("""
        - "Create a Python app that plots a sine wave"
        - "Write a Python script to analyze CSV data"
        - "Create a web scraper with requests"
        """)
    
    return model, temperature


def display_code_setup(function_args: Dict[str, Any]) -> None:
    """Display the code being executed"""
    with st.chat_message("assistant"):
        st.markdown("### 🔧 Setting up execution environment...")
        
        # Show dependencies if any
        if function_args.get("dependencies"):
            st.markdown("#### 📦 Dependencies to install:")
            for dep in function_args["dependencies"]:
                st.markdown(f"- `{dep}`")
        
        # Show the code
        st.markdown("#### 💻 Code to execute:")
        st.code(function_args["code"], language=function_args["language"])


def display_execution_result(result: Dict[str, Any], show_logs: bool = True) -> None:
    """Display the execution result"""
    with st.chat_message("assistant"):
        # Setup logs
        if result.get("setup_logs"):
            with st.expander("📋 Setup Logs", expanded=False):
                for log in result["setup_logs"]:
                    st.text(log)
        
        if result.get("success", False):
            st.success("✅ Execution completed successfully!")
            
            # Display text output
            if result.get("output"):
                st.markdown("#### 📤 Output:")
                st.code(result["output"], language="text")
            
            # Display images (matplotlib plots, etc.)
            if result.get("images"):
                st.markdown("#### 📊 Generated Images:")
                for i, img_base64 in enumerate(result["images"]):
                    try:
                        img_bytes = base64.b64decode(img_base64)
                        st.image(img_bytes, caption=f"Output Image {i+1}")
                        logger.info(f"Displayed image {i+1}")
                    except Exception as e:
                        logger.error(f"Error displaying image: {e}")
                        st.warning(f"Could not display image {i+1}")
            
            # Display SVG images
            if result.get("svgs"):
                st.markdown("#### 📊 SVG Graphics:")
                for i, svg in enumerate(result["svgs"]):
                    st.image(svg, caption=f"SVG Output {i+1}")
            
            # Display HTML outputs
            if result.get("html_outputs"):
                st.markdown("#### 📄 HTML Output:")
                for i, html in enumerate(result["html_outputs"]):
                    st.components.v1.html(html, height=400, scrolling=True)
            
            # Show execution logs
            if result.get("execution_logs"):
                with st.expander("📋 Execution Logs", expanded=False):
                    for log in result["execution_logs"]:
                        st.text(log)
        else:
            st.error("❌ Execution failed")
            if result.get("error"):
                st.markdown("#### ⚠️ Error:")
                st.code(result["error"], language="text")
        
        # Show detailed logs if enabled
        if show_logs and st.session_state.get("execution_logs"):
            with st.expander("🔍 Detailed Execution Logs", expanded=False):
                st.text(st.session_state.execution_logs[-1])


def display_chat_messages(messages: List[Dict[str, Any]]) -> None:
    """Display all chat messages"""
    for message in messages:
        if message["role"] in ["user", "assistant"]:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])


def display_execution_logs_footer(execution_logs: List[str]) -> None:
    """Display all execution logs at the bottom"""
    if st.session_state.get("show_logs", True) and execution_logs:
        with st.expander("📊 All Execution Logs", expanded=False):
            for i, log in enumerate(execution_logs):
                st.text(f"Execution #{i+1}\n{log}")
                st.markdown("---")
