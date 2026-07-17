"""
PI DOT — Multi-Agent AI Platform for Personalized Learning
------------------------------------------------------------
Core agent framework.

Design idea (matches the project brief):
  - There is NO fixed pipeline. Given a single user prompt, the
    ORCHESTRATOR AGENT reads the request and decides, on the fly,
    which specialist agents are actually needed for it.
  - Each specialist agent focuses on one discipline of content
    creation (curriculum, research, content writing, assessment,
    visual/storytelling) — mirroring the disconnected tools an
    instructional designer normally has to juggle by hand.
  - Agents "talk" to each other through a shared Blackboard (a plain
    dict) — each agent reads what previous agents produced and adds
    its own contribution, so the final output is a genuine
    collaboration, not just parallel independent outputs.
  - If an ANTHROPIC_API_KEY is available, agents call Claude for real
    generation. Otherwise they fall back to solid rule/template based
    generation so the whole app runs with zero setup.
"""

from __future__ import annotations
import os
import re
import time
import json
from dataclasses import dataclass, field
from typing import Callable, Optional

# ---------------------------------------------------------------------------
# Optional real-LLM backend (used only if an API key is present)
# ---------------------------------------------------------------------------

def _call_claude(system: str, user: str, max_tokens: int = 700) -> Optional[str]:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return None
    try:
        import anthropic  # type: ignore
        client = anthropic.Anthropic(api_key=api_key)
        resp = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return "".join(b.text for b in resp.content if hasattr(b, "text"))
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Blackboard: shared memory all agents read from / write to
# ---------------------------------------------------------------------------

@dataclass
class Blackboard:
    prompt: str
    audience: str = "general learner"
    tone: str = "friendly"
    data: dict = field(default_factory=dict)

    def set(self, key: str, value):
        self.data[key] = value

    def get(self, key: str, default=None):
        return self.data.get(key, default)


# ---------------------------------------------------------------------------
# Base agent
# ---------------------------------------------------------------------------

class Agent:
    name: str = "Agent"
    role: str = ""
    icon: str = "🤖"

    def is_relevant(self, board: Blackboard) -> bool:
        """Decide dynamically whether this agent should run for this prompt."""
        return True

    def run(self, board: Blackboard) -> str:
        raise NotImplementedError


# ---------------------------------------------------------------------------
# Specialist agents
# ---------------------------------------------------------------------------

class CurriculumAgent(Agent):
    name = "Curriculum Agent"
    role = "Breaks the topic into a structured learning path"
    icon = "🧭"

    def is_relevant(self, board):
        return True  # every request needs a structure

    def run(self, board):
        text = _call_claude(
            "You are a curriculum designer. Given a learning topic and audience, "
            "output a short numbered list (4-6 items) of learning objectives/steps, "
            "no preamble, plain text.",
            f"Topic: {board.prompt}\nAudience: {board.audience}",
        )
        if text:
            board.set("objectives", text)
            return text

        topic = board.prompt.strip().rstrip(".")
        steps = [
            f"Understand the core idea behind {topic}",
            f"Learn the key vocabulary and building blocks of {topic}",
            f"See {topic} demonstrated through a concrete example",
            f"Practice applying {topic} with a guided exercise",
            f"Self-check understanding with a short assessment",
        ]
        text = "\n".join(f"{i+1}. {s}" for i, s in enumerate(steps))
        board.set("objectives", text)
        return text


class ResearchAgent(Agent):
    name = "Research Agent"
    role = "Gathers key facts, definitions, and context"
    icon = "🔎"

    def is_relevant(self, board):
        # Skip only for extremely short, purely procedural prompts
        return len(board.prompt.split()) > 1

    def run(self, board):
        text = _call_claude(
            "You are a research assistant for education. Given a topic, output 3-4 "
            "crisp factual bullet points (key facts / definitions) a teacher could use. "
            "Plain text, no preamble.",
            f"Topic: {board.prompt}",
        )
        if text:
            board.set("research", text)
            return text

        topic = board.prompt.strip().rstrip(".")
        bullets = [
            f"{topic} is a topic learners often meet for the first time through examples rather than definitions.",
            f"Breaking {topic} into smaller sub-concepts reduces cognitive load.",
            f"Real-world analogies make {topic} easier to remember.",
            f"Common misconceptions about {topic} are worth addressing early.",
        ]
        text = "\n".join(f"• {b}" for b in bullets)
        board.set("research", text)
        return text


class ContentAgent(Agent):
    name = "Content Agent"
    role = "Writes the actual lesson explanation"
    icon = "✍️"

    def is_relevant(self, board):
        return True

    def run(self, board):
        objectives = board.get("objectives", "")
        research = board.get("research", "")
        text = _call_claude(
            "You are an instructional content writer. Using the learning objectives and "
            "research notes provided, write a short, engaging lesson explanation "
            "(120-180 words) in a friendly tone, plain text, no headers.",
            f"Topic: {board.prompt}\nAudience: {board.audience}\n"
            f"Objectives:\n{objectives}\nResearch notes:\n{research}",
        )
        if text:
            board.set("lesson_content", text)
            return text

        topic = board.prompt.strip().rstrip(".")
        text = (
            f"Let's explore {topic}. Think of it as a skill you build step by step, "
            f"not something you either 'get' or don't. We'll start with the big picture, "
            f"then zoom into the details that usually trip learners up. Along the way, "
            f"you'll see a worked example so the idea feels concrete rather than abstract. "
            f"By the end, you should be able to explain {topic} in your own words and use "
            f"it to solve a small problem — that's the real test of understanding."
        )
        board.set("lesson_content", text)
        return text


class VisualAgent(Agent):
    name = "Visual & Storytelling Agent"
    role = "Suggests an analogy or visual to aid understanding"
    icon = "🎨"

    def is_relevant(self, board):
        # Only spin up for conceptual topics, not for pure how-to/procedural asks
        procedural = re.search(r"\b(how to|steps to|install|set ?up)\b", board.prompt.lower())
        return not procedural

    def run(self, board):
        text = _call_claude(
            "You are a visual storytelling agent for education. Suggest ONE simple "
            "analogy or visual metaphor (2-3 sentences) that would help a learner "
            "grasp this topic intuitively. Plain text.",
            f"Topic: {board.prompt}",
        )
        if text:
            board.set("visual", text)
            return text

        topic = board.prompt.strip().rstrip(".")
        text = (
            f"Picture {topic} as a set of nested boxes: the outer box is the big idea, "
            f"and each smaller box inside is a detail you only need to open once the "
            f"outer idea makes sense. A simple diagram with 3-4 labeled boxes works well here."
        )
        board.set("visual", text)
        return text


class AssessmentAgent(Agent):
    name = "Assessment Agent"
    role = "Creates a short quiz to check understanding"
    icon = "📝"

    def is_relevant(self, board):
        return True

    def run(self, board):
        text = _call_claude(
            "You are an assessment designer. Write exactly 3 short quiz questions "
            "(mix of multiple-choice and short-answer) that check understanding of "
            "this topic. Plain text, numbered, no answer key.",
            f"Topic: {board.prompt}\nLesson content:\n{board.get('lesson_content','')}",
        )
        if text:
            board.set("quiz", text)
            return text

        topic = board.prompt.strip().rstrip(".")
        text = (
            f"1. In your own words, explain what {topic} means.\n"
            f"2. Which of these best describes {topic}?\n"
            f"   a) A random fact   b) A core concept with clear rules   c) An opinion   d) None of the above\n"
            f"3. Give one real-world example where {topic} applies."
        )
        board.set("quiz", text)
        return text


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------

ALL_AGENTS: list[Agent] = [
    CurriculumAgent(),
    ResearchAgent(),
    ContentAgent(),
    VisualAgent(),
    AssessmentAgent(),
]


class Orchestrator:
    """Reads the prompt, decides which agents are needed, runs them in a
    sensible dependency order, and compiles the final personalized lesson."""

    def plan(self, board: Blackboard) -> list[Agent]:
        return [a for a in ALL_AGENTS if a.is_relevant(board)]

    def run(self, board: Blackboard, on_step: Optional[Callable[[Agent, str], None]] = None):
        plan = self.plan(board)
        for agent in plan:
            output = agent.run(board)
            if on_step:
                on_step(agent, output)
        return self.compile(board)

    def compile(self, board: Blackboard) -> str:
        parts = [f"# Personalized Lesson: {board.prompt.strip()}\n"]
        if board.get("objectives"):
            parts.append("## Learning Objectives\n" + board.get("objectives"))
        if board.get("lesson_content"):
            parts.append("\n## Lesson\n" + board.get("lesson_content"))
        if board.get("visual"):
            parts.append("\n## Analogy / Visual Aid\n" + board.get("visual"))
        if board.get("research"):
            parts.append("\n## Key Facts\n" + board.get("research"))
        if board.get("quiz"):
            parts.append("\n## Quick Check\n" + board.get("quiz"))
        return "\n".join(parts)
