"""
AI Assistant
============

RAG-powered SUMO documentation assistant with troubleshooting.

Author: Mahbub Hassan
Copyright © 2026 Mahbub Hassan
"""

import streamlit as st
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ui.state import get_session_manager
from src.utils.logger import get_logger

# Initialize
session = get_session_manager()
logger = get_logger(__name__)

# Page config
st.set_page_config(
    page_title="AI Assistant - ClickSUMO",
    page_icon="🤖",
    layout="wide"
)

# Header
st.markdown('<h1>🤖 AI Assistant</h1>', unsafe_allow_html=True)
st.markdown('<p style="color: #94a3b8; font-weight: 500;">Get AI-powered help with SUMO</p>', unsafe_allow_html=True)

st.info("🚧 **Under Construction** - RAG system being integrated with new architecture")

tabs = st.tabs(["💬 Ask Questions", "🔍 Troubleshoot", "⚙️ Settings"])

with tabs[0]:
    st.markdown("### 💬 Ask about SUMO")
    st.markdown("""
    **Features:**
    - RAG-powered documentation search
    - Context-aware answers
    - Source citations
    - Multiple AI models
    """)

    st.text_area("Your question:", placeholder="e.g., How do I create a traffic light in SUMO?", height=100)
    st.button("🔍 Get Answer", disabled=True)

    st.info("💡 AI Assistant will be enabled once RAG initialization is complete")

with tabs[1]:
    st.markdown("### 🔍 Troubleshooting")
    st.markdown("""
    **Get help with:**
    - Simulation errors
    - Network issues
    - Performance problems
    - Configuration bugs
    """)

with tabs[2]:
    st.markdown("### ⚙️ Settings")

    api_key = st.text_input(
        "Groq API Key",
        type="password",
        value=session.get_groq_api_key() or "",
        help="Get your free API key from https://console.groq.com"
    )

    if st.button("💾 Save API Key"):
        session.set_groq_api_key(api_key)
        st.success("✅ API key saved!")
        logger.info("Groq API key configured")

    st.markdown("---")
    st.markdown("""
    **RAG Configuration:**
    - Vector store: FAISS
    - Embedding model: all-MiniLM-L6-v2
    - LLM: Groq (llama-3.3-70b)
    """)

logger.log_user_action("Viewed AI Assistant page (placeholder)")
