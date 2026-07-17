# 🟠 PI DOT — Multi-Agent AI Platform for Personalized Learning

A working demo of the project brief: **given a single learning objective/topic,
the platform dynamically identifies, creates, and orchestrates the specialist
AI agents needed to build a complete personalized lesson** — instead of relying
on a fixed, hard-coded workflow.

## How it works

- **Orchestrator Agent** — reads the user's prompt and decides *at runtime*
  which specialist agents are actually relevant (e.g. a purely conceptual topic
  gets a visual/analogy agent; a "how to install X" prompt skips it).
- **Specialist agents**, each focused on one discipline of content creation:
  - 🧭 Curriculum Agent — learning objectives / structure
  - 🔎 Research Agent — key facts & context
  - ✍️ Content Agent — the actual lesson explanation
  - 🎨 Visual & Storytelling Agent — an analogy / visual metaphor
  - 📝 Assessment Agent — a short quiz to check understanding
- Agents share a **Blackboard** (common memory) so later agents build on what
  earlier agents produced — a real collaboration, not isolated outputs.
- If you supply an `ANTHROPIC_API_KEY`, agents generate real content via
  Claude. Without a key, everything still works through a built-in offline
  template generator — so the app runs out of the box, no setup required.

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

Then open the local URL Streamlit prints (usually http://localhost:8501).

Optional: paste an Anthropic API key into the sidebar to get real LLM-generated
lessons instead of the offline fallback.

## Deploy on Streamlit Community Cloud

1. Push this repo to GitHub (see below).
2. Go to [share.streamlit.io](https://share.streamlit.io), sign in with GitHub.
3. Click **New app**, pick this repo, set the main file to `app.py`, and deploy.
4. (Optional) Add `ANTHROPIC_API_KEY` under app **Settings → Secrets**.

## Project structure

```
pidot-multiagent/
├── app.py           # Streamlit frontend (agent cards, live status, output)
├── agents.py         # Orchestrator + specialist agent classes
├── requirements.txt
└── README.md
```

## Push to your own GitHub

```bash
git init
git add .
git commit -m "Initial commit: PI DOT multi-agent learning platform"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```
