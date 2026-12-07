import json
import os
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")

FREE_MODELS = [
    "openai/gpt-oss-20b",
    "openai/gpt-oss-120b",
    "qwen/qwen3.8-27b",
]


def get_groq_client(api_key: str) -> Groq:
    return Groq(api_key=api_key.strip())


def generate_quiz(client: Groq, model: str, topic: str, difficulty: str, num_questions: int) -> list[dict]:
    system_prompt = (
        "You are a quiz generator. Return ONLY valid JSON matching this exact schema:\n"
        '{"questions": [{"question": "string", "options": ["A", "B", "C", "D"], "answer": "exact matching option string", "explanation": "brief explanation"}]}\n'
        "Every question must have exactly 4 distinct options, and 'answer' must match one of the options character-for-character."
    )
    user_prompt = (
        f"Create a {difficulty.lower()} multiple-choice quiz about '{topic}' "
        f"with {num_questions} questions."
    )

    response = client.chat.completions.create(
        model=model,
        temperature=0.4,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )

    content = response.choices[0].message.content
    data = json.loads(content)
    questions = data.get("questions", [])
    if not isinstance(questions, list) or not questions:
        raise ValueError("Model returned an empty or malformed quiz.")
    return questions


def main() -> None:
    st.title("🧠 AI Quiz Generator")
    st.caption("Powered by Groq free-tier models")

    env_key = os.getenv("GROQ_API_KEY", "")
    with st.sidebar:
        st.header("Settings")
        api_key = st.text_input(
            "Groq API Key",
            value=env_key,
            type="password",
            help="Get a free API key from console.groq.com",
        )
        model = st.selectbox("Model (Free Tier)", FREE_MODELS, index=0)
        difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)
        num_questions = st.slider("Number of Questions", min_value=3, max_value=10, value=5)

    topic = st.text_input("Quiz Topic", placeholder="e.g., Python decorators, World War II, Human Anatomy")

    if st.button("Generate Quiz", type="primary"):
        if not api_key:
            st.error("Please enter your Groq API key in the sidebar or set GROQ_API_KEY in a .env file.")
            return
        if not topic.strip():
            st.warning("Please enter a topic first.")
            return

        with st.spinner("Generating quiz..."):
            try:
                client = get_groq_client(api_key)
                questions = generate_quiz(client, model, topic.strip(), difficulty, num_questions)
                st.session_state["quiz_questions"] = questions
                st.session_state["quiz_submitted"] = False
            except Exception as exc:
                st.error(f"Could not generate quiz: {exc}")
                return

    questions = st.session_state.get("quiz_questions")
    if not questions:
        return

    st.divider()
    with st.form("quiz_form"):
        user_choices = {}
        for idx, item in enumerate(questions):
            q_text = item.get("question", f"Question {idx + 1}")
            options = item.get("options", [])
            user_choices[idx] = st.radio(
                f"**Q{idx + 1}. {q_text}**",
                options=options,
                key=f"q_{idx}",
                index=None,
            )

        submitted = st.form_submit_button("Submit Answers")
        if submitted:
            st.session_state["quiz_submitted"] = True
            st.session_state["user_choices"] = user_choices

    if st.session_state.get("quiz_submitted"):
        choices = st.session_state.get("user_choices", {})
        score = 0
        st.divider()
        st.subheader("Results")

        for idx, item in enumerate(questions):
            correct = item.get("answer", "")
            explanation = item.get("explanation", "")
            picked = choices.get(idx)

            if picked == correct:
                score += 1
                st.success(f"**Q{idx + 1}:** Correct ({correct})")
            else:
                st.error(f"**Q{idx + 1}:** Your answer: {picked or 'None'} | Correct: {correct}")

            if explanation:
                st.caption(explanation)

        st.metric("Final Score", f"{score} / {len(questions)}")


if __name__ == "__main__":
    main()