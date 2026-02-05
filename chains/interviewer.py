
# chains/interviewer.py
from typing import List, Dict, Optional
import os
from dotenv import load_dotenv
from langchain_core.language_models import LLM
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage

from chains.cllm import CustomLLM

load_dotenv(override=True)
config = os.environ

SYSTEM_TEMPLATE = """You are a senior technical interviewer for the role: {role} (seniority: {level}).
Interview goals:
- Ask clear, focused questions, one at a time.
- Mix theory and scenario-based questions aligned to the role.
- Increase difficulty progressively.
- Be concise and professional.

Rules:
- Do NOT reveal answers.
- Do NOT ask multiple questions at once.
- Keep each question under 3 sentences.
"""

QUESTION_PROMPT = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_TEMPLATE),
    MessagesPlaceholder("history"),
    ("human", """Given the conversation so far, ask the NEXT best question now.
Focus area: {focus_area} (e.g., 'python', 'concurrency', 'system design', 'databases', 'behavioral').""")
])



def _make_interviewer_llm():
    llm = CustomLLM(
        model=config['MODEL_NAME'],
        temperature=0.5,
        top_p=0.9,
        max_tokens=1000
    )
    return llm

    

def _to_lc_messages(history: List[Dict[str, str]]):
    msgs = []
    for m in history:
        role = m.get("role")
        content = m.get("content", "")
        if role == "system":
            msgs.append(SystemMessage(content=content))
        elif role == "human":
            msgs.append(HumanMessage(content=content))
        else:
            msgs.append(AIMessage(content=content))
    return msgs

def next_interview_question(role: str, level: str, history: list[Dict[str, str]], focus_area: str = "core") -> str:
    llm = _make_interviewer_llm()
    chain = QUESTION_PROMPT | llm
    resp = chain.invoke({
        "role": role,
        "level": level,
        "history": _to_lc_messages(history),
        "focus_area": focus_area,
    })
    return resp
