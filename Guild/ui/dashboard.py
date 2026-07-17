import streamlit as st
import pandas as pd
import sys
from pathlib import Path

# Add project root to sys path so we can import from bus and memory
sys.path.append(str(Path(__file__).parent.parent))

from bus.message_bus import MessageBus
from memory.queries import MemoryStore

st.set_page_config(page_title="Guild AI Swarm", layout="wide")

@st.cache_resource
def get_bus():
    return MessageBus()

@st.cache_resource
def get_memory():
    return MemoryStore()

bus = get_bus()
memory = get_memory()

st.title("Guild AI Swarm Dashboard")
st.markdown("Live observability into the OpenSwarm agent network and Guild Memory capabilities.")

tab1, tab2, tab3 = st.tabs(["Message Bus (Live Activity)", "Agent Profiles (Guild Memory)", "Override / Reset Panel"])

with tab1:
    st.header("Live Activity Feed")
    st.button("Refresh Feed")
    
    messages = bus.get_all_messages(limit=100)
    
    if not messages:
        st.info("No messages on the bus yet. Run `python main.py` to start the swarm!")
    else:
        df_msgs = pd.DataFrame(messages)
        # Reorder columns for readability
        cols = ["timestamp", "type", "agent_id", "project_id", "task_id"]
        if "payload" in df_msgs.columns:
            cols.append("payload")
            # Truncate payload for better viewing in table
            df_msgs["payload"] = df_msgs["payload"].astype(str).apply(lambda x: x[:100] + "..." if len(x) > 100 else x)
            
        st.dataframe(df_msgs[cols], use_container_width=True, hide_index=True)

with tab2:
    st.header("Agent Capability Profiles")
    st.button("Refresh Profiles", key="refresh_profiles")
    
    profiles = memory.get_all_profiles()
    
    if not profiles:
        st.info("No agent profiles found. Run some tasks or `python seed_memory.py` to generate observations!")
    else:
        df_profs = pd.DataFrame(profiles)
        # Format the rates as percentages
        df_profs["success_rate"] = (df_profs["success_rate"] * 100).map("{:.1f}%".format)
        df_profs["flag_rate"] = (df_profs["flag_rate"] * 100).map("{:.1f}%".format)
        
        # Color code confidence
        def highlight_confidence(val):
            color = 'green' if val == 'HIGH' else 'orange' if val == 'MEDIUM' else 'red'
            return f'color: {color}'

        st.dataframe(
            df_profs.style.map(highlight_confidence, subset=['confidence']),
            use_container_width=True,
            hide_index=True
        )

with tab3:
    st.header("Guild Memory Override & Reset")
    st.markdown("Manually override success rates or clear history for specific agents and task types.")
    
    col1, col2 = st.columns(2)
    with col1:
        agent_id = st.text_input("Agent ID", value="builder_1")
    with col2:
        task_type = st.text_input("Task Type", value="frontend")
        
    action_type = st.radio("Choose Action", ["Set Success Rate Override", "Reset Profile History"])
    
    if action_type == "Set Success Rate Override":
        override_rate = st.slider("Override Success Rate", 0.0, 1.0, 0.8, step=0.05)
        if st.button("Apply Override"):
            memory.set_override(agent_id, task_type, override_rate)
            st.success(f"Successfully set success rate override for {agent_id} ({task_type}) to {override_rate * 100:.1f}%!")
            
    else:
        st.markdown("⚠️ **Warning**: Resetting will delete all observation history for this task type.")
        if st.button("Reset Profile"):
            memory.reset_profile(agent_id, task_type)
            st.success(f"Successfully reset profile history for {agent_id} ({task_type})!")

