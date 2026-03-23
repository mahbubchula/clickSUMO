"""
Documentation Browser
=====================

Browse SUMO documentation and tutorials.

Author: Mahbub Hassan
Copyright © 2026 Mahbub Hassan
"""

import streamlit as st
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.logger import get_logger

# Initialize
logger = get_logger(__name__)

# Page config
st.set_page_config(
    page_title="Documentation - ClickSUMO",
    page_icon="📚",
    layout="wide"
)

# Header
st.markdown('<h1>📚 Documentation</h1>', unsafe_allow_html=True)
st.markdown('<p style="color: #94a3b8; font-weight: 500;">Learn SUMO and clickSUMO</p>', unsafe_allow_html=True)

tabs = st.tabs(["📖 SUMO Docs", "🎓 Tutorials", "❓ FAQ"])

with tabs[0]:
    st.markdown("### 📖 Official SUMO Documentation")
    st.info("🚧 Documentation browser being refactored")

    st.markdown("""
    **Quick Links:**
    - [SUMO Official Website](https://sumo.dlr.de/)
    - [SUMO Wiki](https://sumo.dlr.de/docs/)
    - [SUMO User Documentation](https://sumo.dlr.de/docs/index.html)
    - [SUMO Tutorials](https://sumo.dlr.de/docs/Tutorials.html)
    """)

with tabs[1]:
    st.markdown("### 🎓 ClickSUMO Tutorials")
    st.markdown("""
    #### Getting Started
    1. **First Simulation**: Create a simple 4-way intersection
    2. **Traffic Analysis**: Analyze travel times and delays
    3. **Signal Optimization**: Use Webster's method

    #### Advanced Topics
    - Multi-modal simulation
    - Calibration techniques
    - Performance optimization
    - Research workflows
    """)

with tabs[2]:
    st.markdown("### ❓ Frequently Asked Questions")
    st.markdown("""
    **Q: What is SUMO?**
    A: SUMO (Simulation of Urban Mobility) is an open-source traffic simulation software.

    **Q: What file formats does SUMO use?**
    A: SUMO uses XML files for networks (.net.xml), routes (.rou.xml), and configuration (.sumocfg).

    **Q: How do I run a simulation?**
    A: Generate network → Create demand → Configure simulation → Run → Analyze results.

    **Q: Can I import real-world networks?**
    A: Yes, use OSM Import in Network Studio (coming in Phase 2).
    """)

logger.log_user_action("Viewed Documentation page")
