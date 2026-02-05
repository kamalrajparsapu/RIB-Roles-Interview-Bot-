
# clients/streamlit_app.py
import streamlit as st
import requests

st.set_page_config(page_title="Roles Interview Bot", page_icon="🤖", layout="centered")
st.title("🤖 Roles Interview Bot")

api = st.text_input("API base URL", value="http://localhost:8000")

if "session_id" not in st.session_state:
    st.session_state.session_id = None
    st.session_state.role = None
    st.session_state.history = []

with st.sidebar:
    st.header("Start Session")
    roles_resp = []
    try:
        r = requests.get(f"{api}/roles", timeout=5)
        if r.ok:
            roles_resp = r.json()
    except Exception:
        pass
    role = st.selectbox("Role", options=roles_resp or ["python_backend", "data_engineer", "devops", "frontend_react", "qa_automation", "ml_engineer"]) 
    level = st.selectbox("Level", options=["junior", "mid", "senior"], index=1)
    mode = st.selectbox("Mode", options=["interview", "coding", "mixed"], index=2)
    if st.button("Start new session"):
        try:
            r = requests.post(f"{api}/start_session", json={"role": role, "level": level, "mode": mode})
            data = r.json()
            st.session_state.session_id = data.get("session_id")
            st.session_state.role = role
            st.session_state.history = []
            st.success(f"Session started: {st.session_state.session_id}")
        except Exception as e:
            st.error(f"Failed: {e}")

if not st.session_state.session_id:
    st.info("Start a session from the sidebar to proceed.")
    st.stop()

tab1, tab2 = st.tabs(["Interview", "Coding Task"])

import streamlit as st
import json

def render_evaluation(data: dict):
    """
    Renders evaluation response from /submit_answer in the same style as render_results():
    - Top metrics
    - Divider
    - Banner feedback
    - Expanders for details
    - Handles nested { "evaluation": { "evaluation": {...} } } responses
    - Handles error payloads
    """

    # ---- unwrap nested evaluation if necessary ----
    raw_eval = data.get("evaluation", data) or {}
    evaluation = raw_eval.get("evaluation", raw_eval) or {}

    # ---- If API returned an error (optional, but robust) ----
    # e.g. {"error": "...", "details": {...}}
    if data.get("error") or evaluation.get("error"):
        err_obj = evaluation if evaluation.get("error") else data
        err_type = err_obj.get("error", "ERROR")
        details = err_obj.get("details", {}) or {}
        stderr = details.get("stderr", "") or details.get("message", "") or ""
        raw = details.get("raw", "") or ""

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Score", err_obj.get("score", 0))
        c2.metric("Verdict", "ERROR")
        c3.metric("Skills Hit", 0)
        c4.metric("Skills Gap", 0)

        st.divider()
        st.error(f"Evaluation failed ❌  ({err_type})")

        with st.expander("Error details", expanded=True):
            if stderr:
                st.markdown("**Details**")
                st.code(stderr, language="text")
            if raw:
                st.markdown("**Raw**")
                st.code(raw, language="text")

        with st.expander("Raw response (debug)"):
            st.code(json.dumps(data, indent=2), language="json")

        return

    # ---- Top summary (same pattern as render_results) ----
    score = evaluation.get("score", 0)
    verdict = evaluation.get("verdict", "-")
    skills_hit = evaluation.get("skills_hit", []) or []
    skills_gap = evaluation.get("skills_gap", []) or []

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Score", score)
    c2.metric("Verdict", verdict)
    c3.metric("Skills Hit", len(skills_hit))
    c4.metric("Skills Gap", len(skills_gap))

    st.divider()

    # ---- Feedback banner (like your feedback banner) ----
    feedback = evaluation.get("feedback", "No feedback provided")

    v = str(verdict).lower()
    if v in ["pass", "passed", "strong", "good", "meets", "hire", "yes"]:
        st.success(feedback)
    elif v in ["fail", "failed", "weak", "poor", "does not meet", "no hire", "no"]:
        st.warning(feedback)
    else:
        st.info(feedback)

    # ---- Details (expanders like testcase expanders) ----
    with st.expander("✅ Skills Demonstrated", expanded=True):
        if skills_hit:
            for s in skills_hit:
                st.markdown(f"- {s}")
        else:
            st.write("No skills identified.")

    with st.expander("❌ Skills Gap", expanded=True):
        if skills_gap:
            for s in skills_gap:
                st.markdown(f"- {s}")
        else:
            st.write("No skill gaps identified.")

    # Optional: show raw evaluation (nice for debugging)
    with st.expander("Raw evaluation (debug)"):
        st.code(json.dumps(evaluation, indent=2), language="json")

# with tab1:
#     c1, c2 = st.columns([1,1])
#     with c1:
#         if st.button("Ask next question"):
#             r = requests.post(f"{api}/next_question", json={"session_id": st.session_state.session_id})
#             if r.ok:
#                 q = r.json()["question"]
#                 st.session_state.history.append(("assistant", q))
#             else:
#                 st.error(r.text)
#     with c2:
#         if st.button("Get report"):
#             r = requests.get(f"{api}/report/{st.session_state.session_id}")
#             if r.ok:
#                 st.json(r.json())
#     st.markdown("---")
#     for role, text in st.session_state.history:
#         if role == "assistant":
#             st.markdown(f"**Interviewer:** {text}")
#         else:
#             st.markdown(f"**You:** {text}")
#     answer = st.text_area("Your answer", height=150)
#     if st.button("Submit answer"):
#         r = requests.post(f"{api}/submit_answer", json={"session_id": st.session_state.session_id, "answer": answer})
#         if r.ok:
#             st.session_state.history.append(("human", answer))
#             st.subheader("Evaluation")
#             # st.json(r.json())
#             render_evaluation(r.json())   # <-- Aesthetic UI here
#         else:
#             st.error(r.text)


if "answer_box" not in st.session_state:
    st.session_state.answer_box = ""
if "last_eval" not in st.session_state:
    st.session_state.last_eval = None  # optional, to clear evaluation when next Q comes



from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, ListFlowable, ListItem
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

def _safe_list(x):
    return x if isinstance(x, list) else []

def _compute_average_score(report: dict):
    avg = report.get("average_score", None)
    if isinstance(avg, (int, float)):
        return avg

    vals = []
    for item in _safe_list(report.get("scores")):
        if not isinstance(item, dict):
            continue
        ev = item.get("evaluation", item)
        if isinstance(ev, dict):
            sc = ev.get("score")
            if isinstance(sc, (int, float)):
                vals.append(sc)

    return round(sum(vals) / len(vals), 2) if vals else None

def report_to_pdf_bytes(report: dict) -> bytes:
    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36,
        title="Interview Report"
    )

    styles = getSampleStyleSheet()
    title_style = styles["Title"]
    h2 = styles["Heading2"]
    normal = styles["BodyText"]

    # Custom small style
    small = ParagraphStyle(
        "small",
        parent=styles["BodyText"],
        fontSize=9,
        leading=12,
        textColor=colors.grey
    )

    story = []

    # ---------- Header ----------
    role = report.get("role", "-")
    level = report.get("level", "-")
    mode = report.get("mode", "-")
    asked = report.get("questions_asked", 0)
    avg = _compute_average_score(report)

    story.append(Paragraph("Interview Report", title_style))
    story.append(Spacer(1, 10))
    story.append(Paragraph("Summary", h2))
    story.append(Spacer(1, 6))

    summary_data = [
        ["Role", str(role)],
        ["Level", str(level)],
        ["Mode", str(mode)],
        ["Questions Asked", str(asked)],
        ["Average Score", str(avg) if avg is not None else "N/A"],
    ]

    summary_table = Table(summary_data, colWidths=[140, 360])
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.whitesmoke),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.black),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 14))

    # ---------- Detailed Evaluations ----------
    scores = _safe_list(report.get("scores"))
    if not scores:
        story.append(Paragraph("No evaluations available yet.", normal))
        doc.build(story)
        return buffer.getvalue()

    story.append(Paragraph("Detailed Evaluations", h2))
    story.append(Spacer(1, 8))

    for i, item in enumerate(scores, start=1):
        if not isinstance(item, dict):
            continue
        ev = item.get("evaluation", item)
        if not isinstance(ev, dict):
            ev = {}

        score = ev.get("score", "-")
        verdict = ev.get("verdict", "-")
        feedback = ev.get("feedback", "No feedback provided.")
        skills_hit = _safe_list(ev.get("skills_hit"))
        skills_gap = _safe_list(ev.get("skills_gap"))

        # If you have question text in your report later, plug it here:
        # q_text = item.get("question") or ev.get("question") or report.get("questions",[None])[i-1]
        q_text = None  # currently not present in your sample JSON

        story.append(Paragraph(f"Question {i}", styles["Heading3"]))
        if q_text:
            story.append(Paragraph(f"<b>Question:</b> {q_text}", normal))
            story.append(Spacer(1, 6))

        # Score/Verdict table
        q_table = Table(
            [["Score", str(score)], ["Verdict", str(verdict)]],
            colWidths=[140, 360]
        )
        q_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.whitesmoke),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("PADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(q_table)
        story.append(Spacer(1, 8))

        # Feedback
        story.append(Paragraph("<b>Feedback</b>", styles["Heading4"]))
        story.append(Paragraph(feedback, normal))
        story.append(Spacer(1, 10))

        # Skills Hit / Gap (as bullet lists)
        def bullets(items):
            if not items:
                return [Paragraph("(none)", small)]
            lf = ListFlowable(
                [ListItem(Paragraph(str(x), normal), leftIndent=14) for x in items],
                bulletType="bullet",
                start="•",
                leftIndent=18
            )
            return [lf]

        # Two-column skills section
        hit_block = [Paragraph("<b>✅ Skills Demonstrated</b>", normal)] + bullets(skills_hit)
        gap_block = [Paragraph("<b>❌ Skills Gap</b>", normal)] + bullets(skills_gap)

        skills_table = Table([[hit_block, gap_block]], colWidths=[250, 250])
        skills_table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.lightgrey),
            ("PADDING", (0, 0), (-1, -1), 8),
        ]))
        story.append(skills_table)
        story.append(Spacer(1, 16))

        # page break every ~2 questions (optional)
        if i % 2 == 0 and i != len(scores):
            story.append(PageBreak())

    doc.build(story)
    return buffer.getvalue()

import streamlit as st
import requests

# def render_report_ui(report: dict):
#     # top metrics
#     avg = report.get("average_score")
#     if avg is None:
#         avg = _compute_average_score(report)

#     c1, c2, c3, c4, c5 = st.columns(5)
#     c1.metric("Role", report.get("role", "-"))
#     c2.metric("Level", report.get("level", "-"))
#     c3.metric("Mode", report.get("mode", "-"))
#     c4.metric("Questions Asked", report.get("questions_asked", 0))
#     c5.metric("Average Score", avg if avg is not None else "N/A")

#     st.divider()

import streamlit as st

def render_report_ui(report: dict):
    avg = report.get("average_score")
    if avg is None:
        avg = _compute_average_score(report)

    role  = report.get("role", "-")
    level = report.get("level", "-")
    mode  = report.get("mode", "-")
    asked = report.get("questions_asked", 0)
    avg_display = avg if avg is not None else "N/A"

    st.markdown(
        f"""
        <style>
          .report-card {{
            border: 1px solid rgba(255,255,255,0.12);
            border-radius: 16px;
            padding: 14px 16px;
            background: rgba(255,255,255,0.03);
          }}
          .report-grid {{
            display: grid;
            grid-template-columns: 1.4fr 1fr 1fr 1fr 1.1fr;
            gap: 10px;
            align-items: stretch;
          }}
          /* Responsive: wrap into fewer columns on smaller width */
          @media (max-width: 1100px) {{
            .report-grid {{
              grid-template-columns: 1fr 1fr 1fr;
            }}
          }}
          @media (max-width: 700px) {{
            .report-grid {{
              grid-template-columns: 1fr 1fr;
            }}
          }}

          .kpi {{
            border: 1px solid rgba(255,255,255,0.08);
            border-radius: 14px;
            padding: 10px 12px;
            background: rgba(255,255,255,0.04);
          }}
          .kpi-label {{
            font-size: 0.72rem;
            opacity: 0.72;
            margin-bottom: 6px;
            letter-spacing: 0.2px;
          }}
          .kpi-value {{
            font-size: 1.02rem;
            font-weight: 700;
            line-height: 1.15;
          }}

          /* Make Average Score stand out */
          .kpi-score {{
            border: 1px solid rgba(108,92,231,0.35);
            background: rgba(108,92,231,0.10);
          }}
          .kpi-score .kpi-label {{
            font-size: 0.70rem;
            opacity: 0.80;
          }}
          .kpi-score .kpi-value {{
            font-size: 1.55rem;      /* BIG number */
            font-weight: 800;
          }}
        </style>

        <div class="report-card">
          <div class="report-grid">
            <div class="kpi">
              <div class="kpi-label">Role</div>
              <div class="kpi-value">{role}</div>
            </div>
            <div class="kpi">
              <div class="kpi-label">Level</div>
              <div class="kpi-value">{level}</div>
            </div>
            <div class="kpi">
              <div class="kpi-label">Mode</div>
              <div class="kpi-value">{mode}</div>
            </div>
            <div class="kpi">
              <div class="kpi-label">Questions Asked</div>
              <div class="kpi-value">{asked}</div>
            </div>
            <div class="kpi kpi-score">
              <div class="kpi-label">Average Score</div>
              <div class="kpi-value">{avg_display}</div>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.divider()

    # ... keep the rest of your report rendering below
    # PDF download
    pdf_bytes = report_to_pdf_bytes(report)
    st.download_button(
        "⬇️ Download Report (PDF)",
        data=pdf_bytes,
        file_name="interview_report.pdf",
        mime="application/pdf",
        use_container_width=True
    )

    st.divider()

    # question-wise display like "Question 1", "Question 2"
    scores = report.get("scores", []) or []
    for i, item in enumerate(scores, start=1):
        ev = item.get("evaluation", item) if isinstance(item, dict) else {}
        score = ev.get("score", "-")
        verdict = ev.get("verdict", "-")
        feedback = ev.get("feedback", "No feedback provided")
        skills_hit = ev.get("skills_hit", []) or []
        skills_gap = ev.get("skills_gap", []) or []

        header = f"Question {i} — Score: {score} — Verdict: {verdict}"
        with st.expander(header, expanded=(i == len(scores))):
            # feedback banner
            v = str(verdict).lower()
            if v in {"excellent","great","good","strong","pass","passed","hire"}:
                st.success(feedback)
            elif v in {"poor","weak","fail","failed","no hire"}:
                st.warning(feedback)
            else:
                st.info(feedback)

            a, b = st.columns(2)
            with a:
                st.markdown("### ✅ Skills Demonstrated")
                if skills_hit:
                    for s in skills_hit:
                        st.markdown(f"- {s}")
                else:
                    st.caption("None")

            with b:
                st.markdown("### ❌ Skills Gap")
                if skills_gap:
                    for s in skills_gap:
                        st.markdown(f"- {s}")
                else:
                    st.caption("None")
with tab1:
    c1, c2 = st.columns([1, 1])

    with c1:
        if st.button("Ask next question"):
            r = requests.post(f"{api}/next_question", json={"session_id": st.session_state.session_id})
            if r.ok:
                q = r.json()["question"]

                # ✅ add to history
                st.session_state.history.append(("assistant", q))

                # ✅ clear the answer text area
                st.session_state.answer_box = ""

                # ✅ (optional) clear previous evaluation display
                st.session_state.last_eval = None

                # # ✅ popup/toast to show the new question
                # st.toast(f"New question: {q}", icon="🧠")

                # ✅ refresh UI immediately
                st.rerun()
            else:
                st.error(r.text)

    # with c2:
    #     if st.button("Get report"):
    #         r = requests.get(f"{api}/report/{st.session_state.session_id}")
    #         if r.ok:
    #             st.json(r.json())
    #         else:
    #             st.error(r.text)

    with c2:
        if st.button("Get report"):
            r = requests.get(f"{api}/report/{st.session_state.session_id}")
            if r.ok:
                st.session_state.report_data = r.json()
                st.toast("Report generated ✅", icon="📄")
            else:
                st.error(r.text)

    # IMPORTANT: do NOT wrap this in another expander (avoid expander nesting)
    if st.session_state.get("report_data"):
        st.subheader("📄 Interview Report")
        render_report_ui(st.session_state.report_data)

    st.markdown("---")

    # Conversation history
    for role, text in st.session_state.history:
        if role == "assistant":
            st.markdown(f"**Interviewer:** {text}")
        else:
            st.markdown(f"**You:** {text}")

    # ✅ IMPORTANT: use a key so we can clear it via session_state
    answer = st.text_area("Your answer", height=150, key="answer_box")

    if st.button("Submit answer"):
        r = requests.post(
            f"{api}/submit_answer",
            json={"session_id": st.session_state.session_id, "answer": answer}
        )
        if r.ok:
            # ✅ Save your answer to history
            st.session_state.history.append(("human", answer))

            # ✅ Store evaluation so it persists across reruns
            st.session_state.last_eval = r.json()

            # ✅ popup/toast
            st.toast("Answer submitted for evaluation ✅", icon="✅")

            st.rerun()
        else:
            st.error(r.text)

    # ✅ Render evaluation if available
    if st.session_state.last_eval:
        st.subheader("Evaluation")
        render_evaluation(st.session_state.last_eval)





import streamlit as st

def render_results(data: dict):
    # ---- Top summary (same as your format) ----
    passed = data.get("passed", 0)
    total = data.get("total", 0)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Score", data.get("score", 0))
    c2.metric("Passed", passed)
    c3.metric("Total", total)

    # avoid weird 0/0 pass rate for error payloads
    if total > 0:
        pass_rate = (passed / total) * 100
    else:
        pass_rate = 0
    c4.metric("Pass Rate", f"{pass_rate:.0f}%")

    st.divider()

    # ---- If error exists, show error block in same style ----
    if data.get("error"):
        # friendly banner (uses your banner approach)
        details = data.get("details", {}) or {}
        stderr = details.get("stderr", "") or ""
        raw = details.get("raw", "") or ""

        # Extract the last traceback line (usually "NameError: ...")
        exception_line = ""
        if stderr:
            lines = [ln.strip() for ln in stderr.splitlines() if ln.strip()]
            exception_line = lines[-1] if lines else ""

        # Main error banner
        st.error(f"Execution failed ❌  ({data.get('error')})")

        # Optional extra context
        if exception_line:
            st.info(f"**Exception:** `{exception_line}`")

        # Show details in expanders (like your testcase expanders)
        with st.expander("Error details", expanded=True):
            if exception_line:
                st.markdown("**Exception**")
                st.code(exception_line, language="text")

            st.markdown("**Traceback (stderr)**")
            st.code(stderr if stderr else "(no stderr)", language="text")

            if raw:
                st.markdown("**Raw stdout**")
                st.code(raw, language="text")

        # stop here (no testcases to render in error mode)
        return

    # ---- Feedback banner (same as yours) ----
    feedback = data.get("feedback", "")
    if feedback:
        if passed == total and total > 0:
            st.success(feedback)
        else:
            st.info(feedback)

    # ---- Detailed testcases (same as yours) ----
    results = data.get("results", [])
    for i, r in enumerate(results, start=1):
        ok = r.get("ok", False)
        title = f"Test #{i} — {'✅ Passed' if ok else '❌ Failed'}"
        with st.expander(title, expanded=not ok):  # auto-expand failures
            a, b = st.columns(2)

            a.markdown("**Input**")
            a.code(repr(r.get("input")), language="python")

            b.markdown("**Expected**")
            b.code(repr(r.get("expected")), language="python")

            st.markdown("**Your Output**")
            out = r.get("output")
            st.code(repr(out), language="python")

            if not ok:
                st.error("Mismatch ❌")
            else:
                st.success("Matched ✅")


# with tab2:
#     st.subheader("Coding Task")
#     if st.button("Start coding task"):
#         r = requests.post(f"{api}/start_coding_task", json={"session_id": st.session_state.session_id, "role": st.session_state.role})
#         if r.ok:
#             prob = r.json()
#             st.session_state.problem = prob
#             st.code(prob.get("signature", ""), language="python")
#             st.write(prob.get("prompt", ""))
#         else:
#             st.error(r.text)
#     if "problem" in st.session_state:
#         # code = st.text_area("Paste your function code here", value="", height=200)
        
#     # optional default: show function signature template in editor
#         default_code = st.session_state.problem.get("starter_code", "")
#         from streamlit_ace import st_ace
#         code = st_ace(
#             value=default_code,
#             language="python",
#             theme="monokai",       # try: "github", "tomorrow", "xcode", "twilight"
#             key="code_editor",
#             height=220,
#             font_size=14,
#             tab_size=4,
#             show_gutter=True,
#             wrap=False,
#             auto_update=True,      # editor updates without button click
#             readonly=False
#         )

#         func_name = st.text_input("Function name", value=st.session_state.problem.get("signature", "def func():").split("def ")[1].split("(")[0])
#         if st.button("Submit code"):
#             payload = {
#                 "session_id": st.session_state.session_id,
#                 "problem_id": st.session_state.problem["problem_id"],
#                 "code": code,
#                 "func_name": func_name,
#             }
#             r = requests.post(f"{api}/submit_code", json=payload)
#             if r.ok:
#                 st.subheader("Results")
#                 # st.json(r.json())
#                 data = r.json()
#                 # render_submission_response(data)
#                 # render_header(data)      # Optional (Option 3)
#                 render_results(data)     # Option 1
                
#             else:
#                 st.error(r.text)

with tab2:
    st.subheader("Coding Task")

    # ---- Start coding task: fetch & store only ----
    if st.button("Start coding task", key="start_coding_task_btn"):
        r = requests.post(
            f"{api}/start_coding_task",
            json={"session_id": st.session_state.session_id, "role": st.session_state.role},
        )
        if r.ok:
            st.session_state.problem = r.json()

            # ✅ Initialize editor content ONLY once, BEFORE widget is created
            st.session_state.pop("code_editor", None)  # reset editor for new problem (optional)
            st.session_state["code_editor"] = st.session_state.problem.get("starter_code", "")

            # (Optional) reset func name too
            st.session_state.pop("func_name_input", None)

            st.toast("Coding task loaded ✅", icon="🧩")
            st.rerun()
        else:
            st.error(r.text)

    # ---- Always render problem if it exists (so it won't disappear on reruns) ----
    if "problem" in st.session_state and st.session_state.problem:
        prob = st.session_state.problem

        st.code(prob.get("signature", ""), language="python")
        st.write(prob.get("prompt", ""))

        st.markdown("---")

        # ✅ Ensure editor key exists BEFORE creating widget
        st.session_state.setdefault("code_editor", prob.get("starter_code", ""))

        from streamlit_ace import st_ace

        # NOTE:
        # - With key="code_editor", Ace updates st.session_state["code_editor"] automatically.
        # - Do NOT assign st.session_state.code_editor after this call.
        code = st_ace(
            value=st.session_state["code_editor"],
            language="python",
            theme="monokai",
            key="code_editor",
            height=260,
            font_size=14,
            tab_size=4,
            show_gutter=True,
            wrap=False,
            auto_update=False,   # smoother; avoids rerun on each keystroke
            readonly=False,
        )

        # Function name (safe key)
        default_func = prob.get("signature", "def func():").split("def ")[1].split("(")[0]
        func_name = st.text_input("Function name", value=default_func, key="func_name_input")

        # ---- Submit code ----
        if st.button("Submit code", key="submit_code_btn"):
            payload = {
                "session_id": st.session_state.session_id,
                "problem_id": prob["problem_id"],
                "code": code,  # you can also use st.session_state["code_editor"]
                "func_name": func_name,
            }
            r = requests.post(f"{api}/submit_code", json=payload)
            if r.ok:
                st.subheader("Results")
                render_results(r.json())
            else:
                st.error(r.text)
