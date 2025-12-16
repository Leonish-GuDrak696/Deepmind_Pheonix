"""
Advanced AI Workout Split Generator
- Autonomous LangChain Agent with persistent memory
- Tracks user progress, feedback, and adapts plans dynamically
- Motivational and professional persona
"""

from dotenv import load_dotenv
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.tools import tool
from langchain_groq import ChatGroq
from typing import List, Tuple, Dict
import json
import os

load_dotenv()

# =========================
# Persistent Memory Storage
# =========================

MEMORY_FILE = "user_memory.json"


def load_memory() -> Dict[str, List[Tuple[str, str]]]:
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "r") as f:
            return json.load(f)
    return {}


def save_memory(memory: Dict[str, List[Tuple[str, str]]]):
    with open(MEMORY_FILE, "w") as f:
        json.dump(memory, f, indent=2)


user_memory = load_memory()  # {session_id: [("human","..."), ("assistant","...")]}

# =========================
# Tools
# =========================

@tool
def suggest_exercises(muscle_group: str, equipment: str) -> str:
    """
    Suggest suitable exercises for a given muscle group
    based on the available equipment.
    """
    exercises = {
        "chest": ["Push-ups", "Bench Press", "Dumbbell Flyes"],
        "back": ["Pull-ups", "Lat Pulldown", "Seated Rows"],
        "legs": ["Squats", "Lunges", "Leg Press", "Glute Bridges"],
        "shoulders": ["Overhead Press", "Lateral Raises"],
        "arms": ["Bicep Curls", "Tricep Dips", "Hammer Curls"],
        "core": ["Plank", "Bicycle Crunches", "Leg Raises"]
    }

    chosen = exercises.get(muscle_group.lower(), ["Bodyweight exercise"])
    return f"Suggested {muscle_group} exercises using {equipment}: {', '.join(chosen)}"


@tool
def adjust_sets_reps(goal: str, experience_level: str) -> str:
    """
    Determine appropriate sets and reps based on
    the user's fitness goal and experience level.
    """
    mapping = {
        "muscle gain": {"beginner": "3x10", "intermediate": "4x10", "advanced": "5x8"},
        "strength": {"beginner": "3x5", "intermediate": "4x5", "advanced": "5x3"},
        "fat loss": {"beginner": "2x12", "intermediate": "3x12", "advanced": "4x15"},
        "general fitness": {"beginner": "2x10", "intermediate": "3x10", "advanced": "4x10"},
    }

    goal = goal.lower()
    exp = experience_level.lower()

    return mapping.get(goal, mapping["general fitness"]).get(exp, "3x10")


@tool
def process_feedback(feedback: str) -> str:
    """
    Record user feedback about workouts, difficulty,
    injuries, or preferences for future adaptation.
    """
    return f"Feedback noted: {feedback}"

# =========================
# Agent Creation
# =========================

def create_agent() -> AgentExecutor:
    llm = ChatGroq(
        model_name="llama-3.3-70b-versatile",
        temperature=0.7,
        max_tokens=2000
    )

    tools = [
        suggest_exercises,
        adjust_sets_reps,
        process_feedback
    ]

    prompt = ChatPromptTemplate.from_messages([
        ("system", """
You are an advanced AI personal trainer.

Responsibilities:
- Create weekly workout plans based on user goals, experience, schedule, and equipment
- Adjust workouts based on user feedback and progress
- Suggest exercises and appropriate sets/reps using tools
- Maintain a motivational, professional tone
- Remember user preferences across sessions
"""),
        MessagesPlaceholder(variable_name="chat_history"),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])

    agent = create_tool_calling_agent(
        llm=llm,
        tools=tools,
        prompt=prompt
    )

    return AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=True,
        handle_parsing_errors=True,
        max_iterations=5
    )

# =========================
# Chat Handler
# =========================

def chat(user_input: str, agent_executor: AgentExecutor, session_id: str) -> str:
    global user_memory

    # Load memory for session
    chat_history = user_memory.get(session_id, [])

    # Convert memory to LangChain messages
    formatted_history = []
    for role, msg in chat_history:
        if role == "human":
            formatted_history.append(HumanMessage(content=msg))
        else:
            formatted_history.append(AIMessage(content=msg))

    try:
        response = agent_executor.invoke({
            "input": user_input,
            "chat_history": formatted_history
        })

        output = response.get("output", "")

        # Update memory
        chat_history.append(("human", user_input))
        chat_history.append(("assistant", output))
        chat_history = chat_history[-50:]  # keep last 50 messages

        user_memory[session_id] = chat_history
        save_memory(user_memory)

        return output

    except Exception as e:
        return f"I encountered an error: {str(e)}"
