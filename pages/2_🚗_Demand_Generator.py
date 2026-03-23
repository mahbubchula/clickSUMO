"""
Demand Generator
================

Define traffic demand with vehicle types, flows, and routes.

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
    page_title="Demand Generator - ClickSUMO",
    page_icon="🚗",
    layout="wide"
)

# Header
st.markdown('<h1>🚗 Demand Generator</h1>', unsafe_allow_html=True)
st.markdown('<p style="color: #94a3b8; font-weight: 500;">Define traffic demand and flow patterns</p>', unsafe_allow_html=True)

st.info("🚧 **Under Construction** - Being refactored from monolithic app.py")

st.markdown("""
### Planned Features:

1. **Vehicle Types**
   - Define custom vehicle classes
   - Set acceleration, deceleration, speeds
   - Configure driver behavior

2. **Traffic Flows**
   - Origin-Destination matrices
   - Time-dependent flows
   - Flow visualization

3. **Route Generation**
   - Automatic route finding
   - Manual route definition
   - Route distribution
""")

# Check if network is ready
if not session.is_network_generated():
    st.warning("⚠️ Please generate a network in Network Studio first!")
else:
    st.success("✅ Network is ready - demand generation will be enabled soon")

logger.log_user_action("Viewed Demand Generator page (placeholder)")
