"""
AI Assistant
============

RAG-powered SUMO documentation assistant with troubleshooting.

Author: Mahbub Hassan
Copyright © 2026 Mahbub Hassan
"""

import streamlit as st
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ui.state import get_session_manager
from src.utils.logger import get_logger

# Initialize
load_dotenv()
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
st.markdown('<p style="color: #94a3b8; font-weight: 500;">Get intelligent help with your simulation</p>', unsafe_allow_html=True)

# Tabs
tab1, tab2, tab3 = st.tabs(["💬 Chat Assistant", "🎯 Scenario Generator", "🔧 Troubleshooter"])

# =============================================================================
# CHAT ASSISTANT TAB
# =============================================================================

with tab1:
    st.markdown("### 💬 Ask the AI Assistant")

    # Get API key
    api_key = session.get_groq_api_key()

    if not api_key:
        try:
            api_key = st.secrets.get("GROQ_API_KEY")
        except Exception:
            pass

    if not api_key:
        api_key = os.getenv('GROQ_API_KEY')

    if not api_key:
        st.warning("⚠️ Groq API key not configured")
        st.markdown("""
        **To enable AI Assistant:**

        **For Local Development:**
        1. Get a free API key from [Groq Console](https://console.groq.com)
        2. Create a `.env` file in the project root
        3. Add: `GROQ_API_KEY=your_api_key_here`
        4. Restart the application

        **For Streamlit Cloud:**
        1. Go to your app dashboard on share.streamlit.io
        2. Click "⚙️ Settings" → "Secrets"
        3. Add: `GROQ_API_KEY = "your_key_here"`
        4. Save and the app will restart automatically
        """)

        api_key = st.text_input("Or enter API key temporarily (not saved):", type="password")

        if api_key:
            session.set_groq_api_key(api_key)

    if api_key:
        try:
            from groq import Groq

            st.markdown("#### 🤖 Select AI Model")
            model_choice = st.selectbox(
                "Choose model for chat:",
                [
                    "llama-3.3-70b-versatile (Balanced, recommended)",
                    "llama-3.1-70b-versatile (Alternative 70B)",
                    "llama-3.3-70b-specdec (Speculative decoding)",
                    "mixtral-8x7b-32768 (Good context window)",
                    "gemma2-9b-it (Fast & efficient)"
                ],
                key="chat_model"
            )

            model_map = {
                "llama-3.3-70b-versatile (Balanced, recommended)": "llama-3.3-70b-versatile",
                "llama-3.1-70b-versatile (Alternative 70B)": "llama-3.1-70b-versatile",
                "llama-3.3-70b-specdec (Speculative decoding)": "llama-3.3-70b-specdec",
                "mixtral-8x7b-32768 (Good context window)": "mixtral-8x7b-32768",
                "gemma2-9b-it (Fast & efficient)": "gemma2-9b-it"
            }
            selected_model = model_map[model_choice]

            # RAG Toggle
            use_rag = st.checkbox(
                "📚 Use Official SUMO Documentation (RAG-Enhanced Answers)",
                value=True,
                help="When enabled, AI will reference official SUMO documentation to provide verified, citation-backed answers"
            )

            # Initialize RAG engine if enabled
            rag_engine = None
            rag_status_msg = ""
            if use_rag:
                try:
                    from src.rag.rag_engine import SUMORagEngine
                    rag_engine = SUMORagEngine(api_key)
                    status = rag_engine.get_status()
                    if status['ready']:
                        rag_status_msg = f"✅ Documentation database loaded ({status['total_documents']} documents indexed)"
                        session.set_rag_initialized(True)
                    else:
                        rag_status_msg = "⚠️ Documentation database not built yet. Run `python build_vector_db.py` first. Using standard mode."
                        rag_engine = None
                except Exception as e:
                    rag_status_msg = f"⚠️ Could not load documentation: {str(e)[:100]}... Using standard mode."
                    rag_engine = None

                if rag_status_msg:
                    st.info(rag_status_msg)

            st.markdown("---")

            # Chat history
            chat_history = session.get_chat_history()

            for message in chat_history:
                with st.chat_message(message["role"]):
                    st.markdown(message["content"])

            user_input = st.chat_input("Ask about SUMO simulation, network design, or traffic analysis...")

            if user_input:
                session.add_chat_message("user", user_input)
                logger.log_rag_query(user_input, 0, success=False)  # Will update on success

                with st.chat_message("user"):
                    st.markdown(user_input)

                with st.chat_message("assistant"):
                    with st.spinner("Thinking..."):
                        try:
                            # Use RAG if enabled and available
                            if rag_engine:
                                result = rag_engine.query(user_input, n_results=3, model=selected_model)
                                ai_response = result['answer']
                                st.markdown(ai_response)

                                logger.log_rag_query(user_input, len(result.get('sources', [])), success=True)

                                # Display sources
                                if result.get('sources'):
                                    with st.expander("📚 Sources from SUMO Documentation", expanded=False):
                                        for i, source in enumerate(result['sources'], 1):
                                            st.markdown(f"**{i}. {source['title']}**")
                                            st.markdown(f"*Category: {source['category']}*")
                                            st.markdown(f"```\n{source['preview'][:300]}...\n```")
                                            st.markdown(f"[View in docs]({source['url']})")
                                            if i < len(result['sources']):
                                                st.markdown("---")
                            else:
                                # Standard mode without RAG
                                client = Groq(api_key=api_key)

                                system_prompt = """You are an expert in traffic simulation using SUMO (Simulation of Urban Mobility).
                                You help users design networks, configure traffic flows, optimize signals, and analyze simulation results.
                                Provide clear, practical advice with specific parameter values when possible.
                                If asked about SUMO XML formats, provide examples.
                                Be concise but informative."""

                                messages = [{"role": "system", "content": system_prompt}]
                                # Add chat history (excluding metadata)
                                for m in chat_history:
                                    messages.append({"role": m["role"], "content": m["content"]})
                                messages.append({"role": "user", "content": user_input})

                                response = client.chat.completions.create(
                                    model=selected_model,
                                    messages=messages,
                                    temperature=0.7,
                                    max_tokens=1024,
                                )

                                ai_response = response.choices[0].message.content
                                st.markdown(ai_response)
                                logger.log_rag_query(user_input, 0, success=True)

                            session.add_chat_message("assistant", ai_response)

                        except Exception as e:
                            logger.error(f"AI chat error: {e}", exc_info=True)
                            st.error(f"❌ Error: {str(e)}")

            col1, col2 = st.columns([3, 1])
            with col2:
                if st.button("🗑️ Clear Chat History"):
                    session.clear_chat_history()
                    logger.info("Chat history cleared")
                    st.rerun()

        except ImportError:
            st.error("❌ Groq library not installed. Run: `pip install groq`")
    else:
        st.info("💡 Enter an API key to start chatting with the AI assistant")

# =============================================================================
# SCENARIO GENERATOR TAB
# =============================================================================

with tab2:
    st.markdown("### 🎯 AI-Powered Scenario Generator")
    st.markdown("Describe your simulation scenario in natural language, and AI will help generate it.")

    st.info("🚧 **Coming Soon** - Natural language scenario generation")

    st.markdown("""
    **Planned Features:**
    - Natural language scenario description
    - Automatic network configuration
    - Traffic flow suggestions
    - Signal timing recommendations
    - Complete scenario export
    """)

    st.text_area(
        "Describe your scenario:",
        placeholder="Example: I need a 4-way intersection with heavy north-south traffic during rush hour, moderate east-west traffic, and a traffic light optimized for minimal delay.",
        height=150,
        disabled=True
    )

# =============================================================================
# TROUBLESHOOTER TAB
# =============================================================================

with tab3:
    st.markdown("### 🔧 Simulation Troubleshooter")
    st.markdown("Having issues with your simulation? Describe problem and get AI-powered solutions.")

    if session.get_groq_api_key():
        issue_type = st.selectbox(
            "Issue Category:",
            ["Simulation won't run", "Network errors", "Traffic flow issues",
             "Signal timing problems", "Performance issues", "Other"]
        )

        issue_description = st.text_area(
            "Describe the issue:",
            placeholder="Example: My vehicles are getting stuck at the intersection and not moving through the green light.",
            height=150
        )

        error_log = st.text_area(
            "Error messages or log (optional):",
            placeholder="Paste any error messages here...",
            height=100
        )

        if st.button("🔍 Diagnose Problem", type="primary"):
            if issue_description:
                try:
                    from groq import Groq
                    client = Groq(api_key=session.get_groq_api_key())

                    prompt = f"""I'm having a SUMO traffic simulation issue:

**Category**: {issue_type}
**Problem**: {issue_description}
"""

                    if error_log:
                        prompt += f"\n**Error Log**:\n{error_log}\n"

                    prompt += """
Please provide:
1. **Diagnosis**: What is likely causing this issue?
2. **Solution**: Step-by-step instructions to fix it
3. **Prevention**: How to avoid this in the future
4. **Related Tips**: Any additional advice

Be specific and practical."""

                    with st.spinner("Analyzing issue..."):
                        response = client.chat.completions.create(
                            model="llama-3.3-70b-versatile",
                            messages=[{"role": "user", "content": prompt}],
                            temperature=0.3,
                            max_tokens=1500,
                        )

                        diagnosis = response.choices[0].message.content
                        st.markdown("### 🔧 Diagnosis & Solution")
                        st.markdown(diagnosis)

                        logger.info(f"Troubleshooter query: {issue_type}")

                except Exception as e:
                    logger.error(f"Troubleshooter error: {e}", exc_info=True)
                    st.error(f"❌ Error: {str(e)}")
            else:
                st.warning("Please describe the issue first")

        with st.expander("💡 Common Issues & Quick Fixes"):
            st.markdown("""
            **Vehicles stuck at intersection:**
            - Check connection definitions in network
            - Verify traffic light state strings match number of connections
            - Ensure edges are properly connected

            **High waiting times:**
            - Optimize signal timing (use Webster's method)
            - Check if traffic demand exceeds capacity
            - Consider adding more lanes

            **Simulation crashes:**
            - Validate all XML files with SUMO's netconvert
            - Check for negative values or missing required attributes
            - Ensure route edges form valid paths

            **No vehicles appearing:**
            - Check route file has flows/vehicles defined
            - Verify begin/end times match simulation duration
            - Confirm edge IDs in routes match network edges
            """)
    else:
        st.warning("⚠️ Please configure Groq API key in Chat Assistant tab first")

# Log page view
logger.log_user_action("Viewed AI Assistant page")
