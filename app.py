"""
ClickSUMO: One-Click Traffic Simulation
========================================

Main entry point for ClickSUMO application.
Multi-page Streamlit application with modular architecture.

Author: Mahbub Hassan
Graduate Student & Non Asean Scholar
Department of Civil Engineering
Faculty of Engineering
Chulalongkorn University
Bangkok, Thailand

Copyright © 2026 Mahbub Hassan
"""

import streamlit as st
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

# Initialize configuration and logging
from src.utils.config import get_config
from src.utils.logger import setup_logging, get_logger
from src.ui.state import get_session_manager

# Setup application
config = get_config()
setup_logging()
logger = get_logger(__name__)
session = get_session_manager()

# =============================================================================
# PAGE CONFIGURATION
# =============================================================================

st.set_page_config(
    page_title="ClickSUMO - Traffic Simulation Platform",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'Get Help': 'https://github.com/yourusername/clicksumo',
        'Report a bug': 'https://github.com/yourusername/clicksumo/issues',
        'About': '''
        # ClickSUMO v2.0

        **AI-Powered Traffic Simulation Platform**

        Created by Mahbub Hassan
        © 2026 - All Rights Reserved
        '''
    }
)

# =============================================================================
# SHARED STYLING
# =============================================================================

st.markdown("""
<style>
/* =========================================================================
   CLICKSUMO AI THEME v2.0 - "NEBULA"
   ========================================================================= */

@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

/* RESET & BASE */
*, *::before, *::after {
    box-sizing: border-box;
}

html, body, .stApp {
    background-color: #050505;
    color: #f8fafc;
    font-family: 'Plus Jakarta Sans', sans-serif;
}

/* MAIN CONTAINER */
.main .block-container {
    padding-top: 2.5rem;
    padding-bottom: 4rem;
    max-width: 1200px;
}

/* Hide Streamlit branding */
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }

/* TYPOGRAPHY */
h1 {
    font-size: 2.75rem;
    font-weight: 700;
    background: linear-gradient(to right, #ffffff 0%, #cbd5e1 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0.5rem;
    letter-spacing: -0.02em;
}

h2 {
    font-size: 1.5rem;
    font-weight: 600;
    color: #e2e8f0;
    margin-top: 2.5rem;
    margin-bottom: 1.5rem;
}

h3 {
    font-size: 1.25rem;
    font-weight: 600;
    color: #cbd5e1;
    margin-top: 1.5rem;
    margin-bottom: 1rem;
}

/* FEATURE CARDS */
.feature-card {
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 16px;
    padding: 2rem;
    transition: transform 0.3s, box-shadow 0.3s, border-color 0.3s;
    backdrop-filter: blur(5px);
}

.feature-card:hover {
    transform: translateY(-5px);
    box-shadow: 0 20px 40px rgba(0,0,0,0.3);
    border-color: rgba(139, 92, 246, 0.3);
}

/* DIVIDER */
.divider {
    height: 1px;
    background: linear-gradient(90deg, transparent, rgba(99, 102, 241, 0.3), transparent);
    margin: 2.5rem 0;
    border: none;
}

/* BUTTONS */
.stButton > button {
    background: linear-gradient(135deg, rgba(139, 92, 246, 0.15) 0%, rgba(99, 102, 241, 0.1) 100%);
    border: 1px solid rgba(139, 92, 246, 0.3);
    color: #f8fafc;
    border-radius: 8px;
    transition: all 0.2s;
}

.stButton > button:hover {
    background: linear-gradient(135deg, rgba(139, 92, 246, 0.25) 0%, rgba(99, 102, 241, 0.2) 100%);
    border-color: #8b5cf6;
    box-shadow: 0 0 20px rgba(139, 92, 246, 0.2);
}

/* CODE BLOCKS */
code {
    background-color: #0f1014;
    color: #e2e8f0;
    padding: 0.2rem 0.4rem;
    border-radius: 4px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.9em;
    border: 1px solid rgba(255,255,255,0.1);
}

</style>
""", unsafe_allow_html=True)

# =============================================================================
# SIDEBAR
# =============================================================================

with st.sidebar:
    st.markdown("## 🚗 ClickSUMO")
    st.markdown('<p style="color: #8b5cf6; font-size: 0.85rem; font-weight: 700; margin-top: -10px; letter-spacing: 0.1em;">AI-POWERED v2.0</p>', unsafe_allow_html=True)
    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

    # Quick stats
    st.markdown("### 📊 Quick Stats")

    if session.is_network_generated():
        st.success("✅ Network Ready")
    else:
        st.info("⏳ No network yet")

    if session.is_demand_generated():
        st.success("✅ Routes Ready")
    else:
        st.info("⏳ No routes yet")

    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

    # Project info
    current_project = session.get_current_project()
    if current_project:
        st.markdown("### 📁 Current Project")
        st.markdown(f"**{current_project}**")
        if session.is_project_modified():
            st.warning("⚠️ Unsaved changes")

    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

    # Footer
    st.markdown("""
    <div style='text-align: center; margin-top: 2rem;'>
        <p style='color: #64748b; font-size: 0.75rem;'>© 2026 Mahbub Hassan</p>
    </div>
    """, unsafe_allow_html=True)

# =============================================================================
# HOME PAGE
# =============================================================================

st.markdown('<h1>🚗 ClickSUMO</h1>', unsafe_allow_html=True)
st.markdown('<p style="font-size: 1.2rem; color: #cbd5e1; font-weight: 500;">Scientific Traffic Simulation Platform</p>', unsafe_allow_html=True)
st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

# Welcome message
st.markdown("""
### Welcome to ClickSUMO v2.0!

**ClickSUMO** is a comprehensive platform for traffic simulation, analysis, and research.
Built on SUMO (Simulation of Urban Mobility), it provides an intuitive interface for:

- 🛣️ Network design and OSM import
- 🚗 Traffic demand generation
- 🚦 Signal timing optimization
- 📊 Advanced output analysis
- 🤖 AI-powered assistance
- 📈 Statistical validation for research
""")

# Feature cards
st.markdown("### 🎯 Key Features")

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("""
    <div class="feature-card">
        <h3 style="color: #8b5cf6;">🏗️ Network Studio</h3>
        <p style="color: #e2e8f0; font-size: 1rem;">Create road networks visually:</p>
        <ul style="color: #94a3b8; margin-top: 1rem;">
            <li style="margin-bottom: 0.5rem;">Pre-built templates</li>
            <li style="margin-bottom: 0.5rem;">Custom editor</li>
            <li style="margin-bottom: 0.5rem;">OSM import</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="feature-card">
        <h3 style="color: #6366f1;">📊 Analysis Tools</h3>
        <p style="color: #e2e8f0; font-size: 1rem;">Comprehensive analysis:</p>
        <ul style="color: #94a3b8; margin-top: 1rem;">
            <li style="margin-bottom: 0.5rem;">Travel time & delay</li>
            <li style="margin-bottom: 0.5rem;">Emissions analysis</li>
            <li style="margin-bottom: 0.5rem;">Statistical validation</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div class="feature-card">
        <h3 style="color: #06b6d4;">🤖 AI Assistant</h3>
        <p style="color: #e2e8f0; font-size: 1rem;">Intelligent help:</p>
        <ul style="color: #94a3b8; margin-top: 1rem;">
            <li style="margin-bottom: 0.5rem;">RAG-powered docs</li>
            <li style="margin-bottom: 0.5rem;">Troubleshooting</li>
            <li style="margin-bottom: 0.5rem;">Code generation</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

# Getting started
st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
st.markdown("### 🚀 Getting Started")

st.markdown("""
1. **Create a Network**: Navigate to 🏗️ Network Studio to design your road network
2. **Generate Demand**: Use 🚗 Demand Generator to define traffic flows
3. **Optimize Signals**: Configure traffic signals in 🚦 Signal Designer
4. **Analyze Results**: Review outputs in 📊 Output Analyzer
5. **Get Help**: Use 🤖 AI Assistant for SUMO documentation and troubleshooting
""")

# What's new
st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
st.markdown("### ✨ What's New in v2.0")

col1, col2 = st.columns(2)

with col1:
    st.markdown("""
    **Foundation Improvements:**
    - ✅ Modular multi-page architecture
    - ✅ Cross-platform configuration system
    - ✅ Comprehensive logging for reproducibility
    - ✅ Centralized state management
    """)

with col2:
    st.markdown("""
    **Coming Soon:**
    - 🔄 Real-time simulation monitoring
    - 📦 Batch experiment runner
    - 📊 Statistical validation tools
    - 🗺️ Enhanced OSM import
    """)

# Footer
st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
st.markdown("""
<div style='text-align: center; padding: 2rem 1rem; margin-top: 3rem; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.1); border-radius: 16px; backdrop-filter: blur(10px);'>
    <h2 style='background: linear-gradient(to right, #8b5cf6, #d946ef); -webkit-background-clip: text; -webkit-text-fill-color: transparent; font-size: 2rem; font-weight: 700; margin-bottom: 0.5rem;'>ClickSUMO</h2>
    <p style='color: #a78bfa; font-size: 1.2rem; font-weight: 600; margin: 0.5rem 0; letter-spacing: 0.05em;'>Created by Mahbub Hassan</p>
    <p style='color: #cbd5e1; font-size: 0.95rem; margin: 0.8rem 0 0; font-weight: 500;'>Making Traffic Simulation Accessible to Everyone</p>
    <p style='color: #64748b; font-size: 0.8rem; margin-top: 1.5rem;'>version 2.0.0 (NEBULA) | © 2026</p>
</div>
""", unsafe_allow_html=True)

# Log page view
logger.log_user_action("Viewed home page")
