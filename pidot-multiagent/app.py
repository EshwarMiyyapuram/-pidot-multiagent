import time
import streamlit as st
from agents import Orchestrator, Blackboard, ALL_AGENTS

st.set_page_config(
    page_title="PI DOT · Multi-Agent Learning Platform",
    page_icon="🟠",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Styling
# ---------------------------------------------------------------------------
st.markdown("""
<style>
:root{
  --pd-orange:#FF7A1A;
  --pd-dark:#14151A;
  --pd-card:#1C1E26;
  --pd-border:#2C2F3A;
}
.stApp{background:var(--pd-dark); color:#F2F2F2;}
[data-testid="stHeader"]{background:transparent;}
.pd-hero{
  padding:28px 32px; border-radius:18px;
  background:linear-gradient(135deg,#1C1E26 0%,#23181080 100%);
  border:1px solid var(--pd-border);
  margin-bottom:22px;
}
.pd-hero h1{
  font-size:34px; margin:0 0 6px 0; color:#fff; letter-spacing:.3px;
}
.pd-hero .brand{color:var(--pd-orange); font-weight:800;}
.pd-hero p{color:#B7B9C4; margin:0; font-size:15px;}

.agent-card{
  background:var(--pd-card); border:1px solid var(--pd-border);
  border-radius:14px; padding:16px 18px; margin-bottom:12px;
  transition:all .25s ease;
}
.agent-card.pending{opacity:.45;}
.agent-card.running{
  border-color:var(--pd-orange);
  box-shadow:0 0 0 1px var(--pd-orange), 0 0 18px -4px var(--pd-orange);
}
.agent-card.done{border-color:#3AAE6B;}
.agent-card.skipped{opacity:.35; border-style:dashed;}
.agent-title{font-size:15px; font-weight:700; color:#fff; margin-bottom:2px;}
.agent-role{font-size:12.5px; color:#9A9DAA;}
.agent-status{
  float:right; font-size:11px; padding:2px 10px; border-radius:20px;
  font-weight:700; letter-spacing:.3px;
}
.status-pending{background:#2C2F3A; color:#9A9DAA;}
.status-running{background:var(--pd-orange); color:#1C1200;}
.status-done{background:#3AAE6B; color:#08260F;}
.status-skipped{background:transparent; color:#6a6d78; border:1px solid #444753;}

.section-label{
  color:var(--pd-orange); font-weight:800; font-size:12px;
  letter-spacing:1.5px; text-transform:uppercase; margin:18px 0 6px 0;
}
.output-box{
  background:var(--pd-card); border:1px solid var(--pd-border);
  border-radius:14px; padding:20px 22px; margin-bottom:14px;
  line-height:1.55; color:#EDEDED; white-space:pre-wrap; font-size:14.5px;
}
.footer-note{color:#6a6d78; font-size:12px; margin-top:24px;}
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.markdown("""
<div class="pd-hero">
  <h1>🟠 <span class="brand">PI DOT</span> — Multi-Agent Learning Platform</h1>
  <p>One prompt in → specialist AI agents dynamically assemble a personalized learning experience.</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### ⚙️ Settings")
    audience = st.selectbox(
        "Audience level",
        ["Beginner / general learner", "High school student", "College student", "Working professional"],
        index=0,
    )
    st.markdown("---")
    api_key = st.text_input("Anthropic API key (optional)", type="password",
                             help="If provided, agents generate real content via Claude. "
                                  "Otherwise a built-in offline generator is used.")
    if api_key:
        import os
        os.environ["ANTHROPIC_API_KEY"] = api_key
    st.markdown("---")
    st.markdown("**Agent roster**")
    for a in ALL_AGENTS:
        st.markdown(f"{a.icon} **{a.name}**  \n<span style='color:#9A9DAA;font-size:12px'>{a.role}</span>",
                     unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Prompt input
# ---------------------------------------------------------------------------
prompt = st.text_input(
    "🎯 What do you want to learn?",
    placeholder="e.g. Photosynthesis, Recursion in programming, How compound interest works...",
)
go = st.button("🚀 Generate personalized lesson", type="primary", use_container_width=False)

placeholder = st.empty()

def render_agent_cards(statuses):
    with placeholder.container():
        cols = st.columns(len(ALL_AGENTS))
        for col, agent in zip(cols, ALL_AGENTS):
            state = statuses.get(agent.name, "pending")
            label = {"pending": "WAITING", "running": "RUNNING…", "done": "DONE", "skipped": "SKIPPED"}[state]
            with col:
                st.markdown(f"""
                <div class="agent-card {state}">
                  <span class="agent-status status-{state}">{label}</span>
                  <div class="agent-title">{agent.icon} {agent.name}</div>
                  <div class="agent-role">{agent.role}</div>
                </div>
                """, unsafe_allow_html=True)

if go and prompt.strip():
    board = Blackboard(prompt=prompt.strip(), audience=audience)
    orch = Orchestrator()
    plan = orch.plan(board)
    plan_names = {a.name for a in plan}

    statuses = {a.name: ("pending" if a.name in plan_names else "skipped") for a in ALL_AGENTS}
    render_agent_cards(statuses)

    st.markdown('<div class="section-label">Orchestrator decision</div>', unsafe_allow_html=True)
    st.info(
        f"Based on your prompt, the Orchestrator activated **{len(plan)} of {len(ALL_AGENTS)}** agents: "
        + ", ".join(f"{a.icon} {a.name}" for a in plan)
    )

    outputs = {}
    for agent in plan:
        statuses[agent.name] = "running"
        render_agent_cards(statuses)
        time.sleep(0.35)
        output = agent.run(board)
        outputs[agent.name] = output
        statuses[agent.name] = "done"
        render_agent_cards(statuses)
        time.sleep(0.15)

    final = orch.compile(board)

    st.markdown('<div class="section-label">Final personalized lesson</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="output-box">{final}</div>', unsafe_allow_html=True)

    st.download_button(
        "⬇️ Download lesson (Markdown)",
        data=final,
        file_name=f"lesson_{prompt.strip()[:30].replace(' ', '_')}.md",
        mime="text/markdown",
    )

    with st.expander("🔍 See each agent's raw contribution"):
        for name, out in outputs.items():
            st.markdown(f"**{name}**")
            st.text(out)

elif go:
    st.warning("Type a topic first — e.g. 'Newton's laws of motion'.")

st.markdown(
    '<div class="footer-note">PI DOT demo · agents run offline by default, '
    'or via Claude if an API key is supplied in the sidebar.</div>',
    unsafe_allow_html=True,
)
