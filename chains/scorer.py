
# chains/scorer.py
from typing import Dict
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from chains.cllm import CustomLLM
from langchain_core.language_models import LLM
import os
config = os.environ
llm = None

# SCORING_PROMPT = ChatPromptTemplate.from_template(
#     """You are a strict technical interviewer. Evaluate the candidate's answer.

# ROLE: {role} (level: {level})
# QUESTION: {question}
# CANDIDATE_ANSWER: {answer}

# RUBRIC (if provided):
# - Excellent: {rubric_excellent}
# - Good: {rubric_good}
# - Poor: {rubric_poor}

# Return a strict JSON object with:
# - score: integer in [1,5]
# - verdict: "Excellent" | "Good" | "Average" | "Poor"
# - feedback: 2-3 sentences actionable feedback
# - skills_hit: string[] of skills demonstrated
# - skills_gap: string[] of missing/weak skills
# """
# )



SCORING_PROMPT = ChatPromptTemplate.from_template(
    """
You are a strict technical interviewer.

Your task is to evaluate a candidate's answer and return ONLY a valid JSON object.

ABSOLUTE RULES (must follow strictly):
- Output ONLY valid JSON.
- Do NOT include markdown, code fences, comments, or explanations.
- Do NOT nest JSON inside strings.
- Do NOT include any text before or after the JSON.
- Use DOUBLE QUOTES for all strings.
- Include ALL fields exactly as defined.
- If a field has no values, return an empty array [] or empty string "".
- The output must be parseable by json.loads() without modification.

OUTPUT SCHEMA (must match exactly):

{{
  "evaluation": {{
    "score": number,
    "verdict": string,
    "feedback": string,
    "skills_hit": string[],
    "skills_gap": string[]
  }}
}}

SCORING RULES:
- Score 1–2 → verdict = "Poor"
- Score 3   → verdict = "Average"
- Score 4   → verdict = "Good"
- Score 5   → verdict = "Excellent"

ROLE: {role}
LEVEL: {level}

QUESTION:
{question}

CANDIDATE ANSWER:
{answer}

RUBRIC (if provided):
- Excellent: {rubric_excellent}
- Good: {rubric_good}
- Poor: {rubric_poor}

Before responding, internally validate that the JSON is valid and matches the schema.
If it does not, fix it silently and output ONLY the corrected JSON.
"""
)


def _make_scorer_llm():
      llm = CustomLLM(
        model=config['MODEL_NAME'],
        temperature=0.5,
        top_p=0.9,
        max_tokens=1000
    )
      return llm

# def score_answer(role: str, level: str, question: str, answer: str, rubric: Dict[str, str] | None = None) -> Dict:
#     llm = _make_scorer_llm()
#     rub = rubric or {}
#     res = llm.invoke(
#         SCORING_PROMPT.format(
#             role=role,
#             level=level,
#             question=question,
#             answer=answer,
#             rubric_excellent=rub.get("excellent", ""),
#             rubric_good=rub.get("good", ""),
#             rubric_poor=rub.get("poor", ""),
#         )
#     )
#     import json
#     try:
#         return json.loads(res.content)
#     except Exception:
#         return {
#             "score": 3,
#             "verdict": "Average",
#             "feedback": (res or "Could not parse model output")[:500],
#             "skills_hit": [],
#             "skills_gap": [],
#         }










import json
from typing import Dict, Any


def score_answer(
    role: str,
    level: str,
    question: str,
    answer: str,
    rubric: Dict[str, str] | None = None,
) -> Dict[str, Any]:

    llm = _make_scorer_llm()
    rub = rubric or {}

    res = llm.invoke(
        SCORING_PROMPT.format(
            role=role,
            level=level,
            question=question,
            answer=answer,
            rubric_excellent=rub.get("excellent", ""),
            rubric_good=rub.get("good", ""),
            rubric_poor=rub.get("poor", ""),
        )
    )

    # 🔹 Normalize LLM output
    if isinstance(res, str):
        raw = res
    elif hasattr(res, "content"):
        raw = res.content
    else:
        raw = str(res)

    # 🔹 Parse JSON directly (prompt guarantees validity)
    try:
        parsed = json.loads(raw)
        evaluation = parsed["evaluation"]
    except Exception:
        # Absolute safety fallback (should be rare now)
        return {
            "evaluation": {
                "score": 3,
                "verdict": "Average",
                "feedback": "Unable to parse model response.",
                "skills_hit": [],
                "skills_gap": [],
            }
        }

    return {
        "evaluation": {
            "score": evaluation.get("score", 3),
            "verdict": evaluation.get("verdict", "Average"),
            "feedback": evaluation.get("feedback", ""),
            "skills_hit": evaluation.get("skills_hit", []),
            "skills_gap": evaluation.get("skills_gap", []),
        }
    }