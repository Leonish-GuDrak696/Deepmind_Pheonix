"""
Streamlit Workout AI — Fitness-Themed Chat with Exercise Visuals
Integrates:
- Advanced AI Workout Agent (agent.py)
- Persistent sessions & memory
- Motivational UI/UX
- Exercise images/GIFs for each suggested exercise
"""

import streamlit as st
import uuid
import time
import traceback
import streamlit.components.v1 as components
from agent import create_agent, chat as agent_chat

# === Page config ===
st.set_page_config(
    page_title="🏋️‍♂️ Workout AI Coach",
    page_icon="💪",
    layout="wide",
    initial_sidebar_state="expanded"
)

# === Fitness-themed CSS ===
st.markdown("""
<style>
body { background-color: #F5F5F5; font-family: 'Roboto', sans-serif; }
#chatbox {
    border-radius: 16px;
    padding: 20px;
    background: linear-gradient(180deg, #FFF5F0, #FFE5D9);
    max-height: 65vh;
    overflow-y: auto;
    box-shadow: 0 8px 20px rgba(0,0,0,0.08);
}
.msg-user {
    margin-left:auto; margin-bottom:12px; padding:14px;
    border-radius:16px; background:#FFDDC1; color:#052a3a; max-width:75%;
}
.msg-assistant {
    margin-right:auto; margin-bottom:12px; padding:14px;
    border-radius:16px; background: linear-gradient(180deg,#FF5733,#FF6F3C);
    color:#FFF; font-weight:500; max-width:75%;
}
.meta { font-size:11px; color:#ffffff80; margin-top:6px; }
.input-row { margin-top:12px; display:flex; gap:8px; align-items:center; }
.send-btn { padding:12px 16px; border-radius:12px; background:#FF5733; color:white; border:none; cursor:pointer; }
.sidebar-header { font-size:18px; font-weight:bold; margin-bottom:8px; }
.metric { margin-bottom:8px; }
.exercise-img { max-width: 100%; border-radius: 12px; margin-top: 6px; margin-bottom: 12px; }
</style>
""", unsafe_allow_html=True)

# === Initialize agent ===
@st.cache_resource(show_spinner=False)
def get_agent_executor_cached():
    return create_agent()

def ensure_agent_ready():
    if st.session_state.get("agent_ready") and st.session_state.get("agent_executor"):
        return st.session_state["agent_executor"]
    agent_exec = get_agent_executor_cached()
    st.session_state["agent_executor"] = agent_exec
    st.session_state["agent_ready"] = True
    return agent_exec

# === Session state ===
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "messages" not in st.session_state:
    st.session_state.messages = []  # list of {"role","content","ts"}

if "agent_ready" not in st.session_state:
    st.session_state.agent_ready = False

if "last_error" not in st.session_state:
    st.session_state.last_error = None

# === Sidebar: stats & quick actions ===
st.sidebar.markdown('<div class="sidebar-header">📊 Workout Stats</div>', unsafe_allow_html=True)
st.sidebar.metric("Messages this session", len(st.session_state.messages)//2)
st.sidebar.metric("Session ID", st.session_state.session_id.split('-')[0])

with st.sidebar.expander("Quick Actions"):
    if st.button("Generate Weekly Plan"):
        st.session_state.messages.append({"role":"user","content":"Generate a weekly workout plan","ts":time.time()})
    if st.button("Reset Session"):
        st.session_state.messages = []
        st.session_state.session_id = str(uuid.uuid4())
        st.experimental_rerun()

# === Header ===
st.markdown(f"<h2 style='color:#FF5733'>🏋️‍♂️ Workout AI Coach</h2>", unsafe_allow_html=True)
st.markdown("Ask your AI coach about workouts, sets/reps, feedback, or weekly plans.")

# === Main chat container ===
chatbox_placeholder = st.empty()

# Example dictionary mapping exercises to GIF/image URLs
exercise_visuals = {
    "Push-ups": "https://i.imgur.com/Qr0VGZ7.gif",
    "Squats": "https://i.imgur.com/0V7XKZd.gif",
    "Plank": "https://i.imgur.com/9j2FqUE.gif",
    "Bicep Curl": "https://i.imgur.com/3fZsxv7.gif",
    "Lunges": "https://i.imgur.com/D5hO6cD.gif"
}

def render_chat_html(messages):
    html_parts = ["<div id='chatbox'>"]
    for msg in messages:
        role = msg.get("role","user")
        content = msg.get("content","")
        ts_str = time.strftime("%H:%M", time.localtime(msg.get("ts", time.time())))
        safe_content = content.replace("\n","<br>")

        if role == "user":
            html_parts.append(f"<div style='display:flex; justify-content:flex-end;'><div class='msg-user'>{safe_content}<div class='meta'>You • {ts_str}</div></div></div>")
        else:
            # Check for exercise keywords and embed images
            for exercise, img_url in exercise_visuals.items():
                if exercise.lower() in content.lower():
                    safe_content += f"<br><img class='exercise-img' src='{img_url}'/>"

            html_parts.append(f"<div style='display:flex; justify-content:flex-start;'><div class='msg-assistant'>{safe_content}<div class='meta'>AI Coach • {ts_str}</div></div></div>")
    html_parts.append("</div>")
    return "\n".join(html_parts)

chatbox_placeholder.markdown(render_chat_html(st.session_state.messages), unsafe_allow_html=True)

# === Chat input form ===
with st.form("chat_form", clear_on_submit=True):
    user_input = st.text_area("Type your message or fitness goal:", key="user_input", height=120, placeholder="E.g., 'Build muscle, 4 days/week, dumbbells'...")
    submit = st.form_submit_button("Send")

if submit and user_input and user_input.strip():
    text = user_input.strip()
    st.session_state.messages.append({"role":"user","content":text,"ts":time.time()})
    chatbox_placeholder.markdown(render_chat_html(st.session_state.messages), unsafe_allow_html=True)
    st.session_state.messages.append({"role":"assistant","content":"Thinking...", "ts":time.time()})
    chatbox_placeholder.markdown(render_chat_html(st.session_state.messages), unsafe_allow_html=True)

    # Ensure agent ready
    try:
        agent_exec = st.session_state.get("agent_executor") or ensure_agent_ready()
        start = time.time()
        response = agent_chat(text, agent_exec, st.session_state.session_id)
        if response is None: response = "I didn't get a response. Please try again."
    except Exception as e:
        response = f"⚠️ Error: {str(e)}"

    # Update assistant message
    for i in range(len(st.session_state.messages)-1, -1, -1):
        if st.session_state.messages[i]["role"]=="assistant":
            st.session_state.messages[i]["content"] = response
            st.session_state.messages[i]["ts"] = time.time()
            break
    chatbox_placeholder.markdown(render_chat_html(st.session_state.messages), unsafe_allow_html=True)

    # Scroll chatbox to bottom
    scroll_js = "<script>var cb=document.getElementById('chatbox'); if(cb){cb.scrollTop=cb.scrollHeight;}</script>"
    components.html(scroll_js, height=0)

# Initial scroll
components.html("<script>var cb=document.getElementById('chatbox'); if(cb){cb.scrollTop=cb.scrollHeight;}</script>", height=0)

# Footer
st.markdown("<div style='color:#888; font-size:12px; text-align:center; margin-top:8px;'>💡 Keep API keys in Streamlit Secrets • Built with LangChain & Groq</div>", unsafe_allow_html=True)