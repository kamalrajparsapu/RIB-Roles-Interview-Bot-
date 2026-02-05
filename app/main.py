
# app/main.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import yaml
import uuid
from typing import Dict, Any, Optional
from config import settings
from chains.interviewer import next_interview_question
from chains.scorer import score_answer
from judge.sandbox import run_python_solution

app = FastAPI(title=settings.app_name)

SESSIONS: Dict[str, Dict[str, Any]] = {}

# Load question bank
try:
    with open("data/questions.yaml", "r", encoding="utf-8") as f:
        QUESTION_BANK = yaml.safe_load(f)
except FileNotFoundError:
    QUESTION_BANK = {"roles": {}}

class StartSessionRequest(BaseModel):
    role: str
    level: str = "mid"
    mode: str = "interview"  # interview|coding|mixed
    focus_area: str = "core"

class StepRequest(BaseModel):
    session_id: str
    answer: Optional[str] = None
    focus_area: str = "core"

class CodingStartRequest(BaseModel):
    session_id: str
    problem_id: Optional[str] = None
    role: Optional[str] = None

class CodeSubmission(BaseModel):
    session_id: str
    problem_id: str
    code: str
    func_name: str

def get_role_bank(role: str) -> Dict[str, Any]:
    return QUESTION_BANK.get("roles", {}).get(role, {})

def pick_theory_question(role: str, asked_ids: set) -> Dict[str, Any] | None:
    bank = get_role_bank(role).get("theory", [])
    for q in bank:
        if q["id"] not in asked_ids:
            return q
    return None

def pick_coding_problem(role: str) -> Dict[str, Any] | None:
    bank = get_role_bank(role).get("coding", [])
    return bank[0] if bank else None

@app.get("/health")
def health():
    return {"status": "ok", "use_question_bank": settings.use_question_bank}

@app.get("/roles")
def roles():
    return sorted(list(QUESTION_BANK.get("roles", {}).keys()))

@app.post("/start_session")
def start_session(req: StartSessionRequest):
    if req.role not in QUESTION_BANK.get("roles", {}):
        # Allow role even if not in bank; will rely on LLM
        pass
    sid = str(uuid.uuid4())
    SESSIONS[sid] = {
        "role": req.role,
        "level": req.level,
        "mode": req.mode,
        "focus_area": req.focus_area,
        "history": [],
        "asked": [],
        "scores": [],
        "coding": {},
    }
    return {"session_id": sid, "message": "Session created."}

@app.post("/next_question")
def next_question(req: StepRequest):
    s = SESSIONS.get(req.session_id)
    if not s:
        raise HTTPException(404, "Invalid session id")
    role, level = s["role"], s["level"]
    if settings.use_question_bank:
        asked_ids = set(a.get("id") for a in s["asked"] if a.get("id"))
        q = pick_theory_question(role, asked_ids)
        if q:
            s["history"].append({"role": "assistant", "content": q["question"]})
            s["asked"].append(q)
            return {"question": q["question"], "question_id": q["id"], "source": "bank"}
    q_text = next_interview_question(role, level, s["history"], req.focus_area)
    s["history"].append({"role": "assistant", "content": q_text})
    s["asked"].append({"id": None, "question": q_text, "rubric": None})
    return {"question": q_text, "question_id": None, "source": "llm"}

@app.post("/submit_answer")
def submit_answer(req: StepRequest):
    s = SESSIONS.get(req.session_id)
    if not s or not s["asked"]:
        raise HTTPException(404, "Invalid session or no question asked...")
    last_q = s["asked"][-1]
    question = last_q.get("question") or last_q.get("question")
    s["history"].append({"role": "human", "content": req.answer or ""})
    rubric = last_q.get("rubric")
    scored = score_answer(
        role=s["role"],
        level=s["level"],
        question=question,
        answer=req.answer or "",
        rubric=rubric,
    )
    s["scores"].append(scored)
    return {"evaluation": scored}

@app.post("/start_coding_task")
def start_coding_task(req: CodingStartRequest):
    s = SESSIONS.get(req.session_id)
    if not s:
        raise HTTPException(404, "Invalid session id")
    role = req.role or s["role"]
    prob = None
    if req.problem_id:
        bank = get_role_bank(role).get("coding", [])
        for p in bank:
            if p["id"] == req.problem_id:
                prob = p
                break
    else:
        prob = pick_coding_problem(role)
    if not prob:
        raise HTTPException(404, "No coding problems available for role")
    s["coding"][prob["id"]] = prob
    return {
        "problem_id": prob["id"],
        "title": prob["title"],
        "prompt": prob["prompt"],
        "signature": prob["signature"],
        "note": "Submit with /submit_code",
    }

@app.post("/submit_code")
def submit_code(sub: CodeSubmission):
    s = SESSIONS.get(sub.session_id)
    if not s:
        raise HTTPException(404, "Invalid session id")
    prob = s["coding"].get(sub.problem_id)
    if not prob:
        raise HTTPException(404, "Unknown problem id")
    tests = [{"input": t["input"], "output": t["output"]} for t in prob["tests"]]
    result = run_python_solution(sub.code, sub.func_name, tests, timeout_sec=3)
    if "results" in result:
        passed = result.get("passed", 0)
        total = result.get("total", len(tests))
        score5 = int(round(5 * (passed / max(total, 1))))
        evaluation = {
            "score": score5,
            "passed": passed,
            "total": total,
            "results": result["results"],
            "feedback": "Great job!" if passed == total else "Some test cases failed. Review edge cases and types.",
        }
        s["scores"].append(evaluation)
        return evaluation
    else:
        return {"score": 1, "error": result.get("error", "Unknown"), "details": result}

@app.get("/report/{session_id}")
def report(session_id: str):
    s = SESSIONS.get(session_id)
    if not s:
        raise HTTPException(404, "Invalid session id")
    nums = [r["score"] for r in s["scores"] if isinstance(r.get("score"), int)]

    avg = round(sum(nums) / len(nums), 2) if nums else None
    return {
        "role": s["role"],
        "level": s["level"],
        "mode": s["mode"],
        "questions_asked": len(s["asked"]),
        "scores": s["scores"],
        "average_score": avg,
    }
