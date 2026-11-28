import os
import streamlit as st
from openai import OpenAI

st.set_page_config(
    page_title="SmartStudy AI",
    page_icon="🎓",
    layout="wide"
)

st.markdown("""
<style>
.stApp { background: #0b1224; color: #ffffff; }
[data-testid="stSidebar"] { background: #131e36; }
h1, h2, h3 { color: #a5b4fc; }
.stButton button {
    background: #6558d3;
    color: white;
    border-radius: 10px;
}
</style>
""", unsafe_allow_html=True)

if "messages" not in st.session_state:
    st.session_state.messages = []
if "tasks" not in st.session_state:
    st.session_state.tasks = []

def get_api_key():
    try:
        return st.secrets.get("OPENAI_API_KEY", os.getenv("OPENAI_API_KEY", ""))
    except Exception:
        return os.getenv("OPENAI_API_KEY", "")

def get_ai_response(messages):
    api_key = get_api_key()
    if not api_key:
        return "AI is not connected yet. Add OPENAI_API_KEY in Streamlit Cloud → App settings → Secrets."
    client = OpenAI(api_key=api_key)
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages
    )
    return response.choices[0].message.content or "I couldn't generate a response."

st.sidebar.title("🎓 SmartStudy AI")
page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "AI Study Chat", "Notes Summarizer",
     "MCQ Quiz", "Study Planner", "About"]
)
st.sidebar.caption("Your Personal Learning Partner")

if page == "Dashboard":
    st.title("🎓 Welcome to SmartStudy AI")
    st.subheader("Learn Smarter. Study Better. Achieve More.")
    col1, col2, col3 = st.columns(3)
    col1.metric("Study Tasks", len(st.session_state.tasks))
    col2.metric("Chat Messages", len(st.session_state.messages))
    col3.metric("Study Tools", 5)
    st.markdown("### Your Study Hub")
    st.write("Choose a tool from the sidebar to start learning.")
    st.info("Your personal AI-powered learning platform.")

elif page == "AI Study Chat":
    st.title("🤖 AI Study Assistant")
    st.write("Ask a question and get a simple, step-by-step explanation.")
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("Ask your study question...")
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner("Preparing your explanation..."):
                try:
                    conversation = [
                        {
                            "role": "system",
                            "content": (
                                "You are a friendly professional study teacher. "
                                "Explain topics in simple English, step by step, "
                                "and include practical examples."
                            )
                        }
                    ] + st.session_state.messages
                    answer = get_ai_response(conversation)
                except Exception as error:
                    answer = f"AI error: {error}"
                st.markdown(answer)
        st.session_state.messages.append(
            {"role": "assistant", "content": answer}
        )

elif page == "Notes Summarizer":
    st.title("📚 Notes Summarizer")
    uploaded_file = st.file_uploader("Upload your notes", type=["txt"])
    if uploaded_file:
        notes = uploaded_file.read().decode("utf-8", errors="ignore")
        st.text_area("Your Notes", notes, height=220)
        if st.button("Summarize Notes"):
            if not notes.strip():
                st.warning("The uploaded file is empty.")
            else:
                with st.spinner("Summarizing your notes..."):
                    try:
                        summary = get_ai_response([
                            {
                                "role": "system",
                                "content": (
                                    "Summarize study notes with clear headings, "
                                    "key points, simple explanations, and examples."
                                )
                            },
                            {"role": "user", "content": notes}
                        ])
                        st.markdown("### Summary")
                        st.write(summary)
                    except Exception as error:
                        st.error(f"Could not summarize notes: {error}")

elif page == "MCQ Quiz":
    st.title("📝 Practice Quiz")
    questions = [
        {
            "q": "Which language is commonly used for AI?",
            "options": ["HTML", "Python", "CSS", "XML"],
            "answer": "Python"
        },
        {
            "q": "What does HTML stand for?",
            "options": [
                "Hyper Text Markup Language",
                "High Text Machine Language",
                "Home Tool Markup Language",
                "Hyper Transfer Main Language"
            ],
            "answer": "Hyper Text Markup Language"
        },
        {
            "q": "Which of these is commonly used for classification?",
            "options": [
                "Logistic Regression",
                "Bubble Sort",
                "Linear Search",
                "Binary Search"
            ],
            "answer": "Logistic Regression"
        }
    ]
    answers = []
    for index, question in enumerate(questions):
        st.markdown(f"**Q{index + 1}. {question['q']}**")
        selected = st.radio(
            "Choose an answer:",
            question["options"],
            key=f"quiz_{index}"
        )
        answers.append(selected)

    if st.button("Submit Quiz"):
        score = sum(
            answers[index] == questions[index]["answer"]
            for index in range(len(questions))
        )
        st.success(f"Your score: {score}/{len(questions)}")

elif page == "Study Planner":
    st.title("📅 My Study Planner")
    task = st.text_input("Enter your study task")
    subject = st.text_input("Subject")
    if st.button("Add Task"):
        if task.strip():
            st.session_state.tasks.append(
                {"task": task.strip(), "subject": subject.strip()}
            )
            st.success("Task added!")
        else:
            st.warning("Please enter a task.")

    st.markdown("### My Tasks")
    if st.session_state.tasks:
        for index, item in enumerate(st.session_state.tasks, start=1):
            subject_text = item["subject"] or "No subject"
            st.write(f"{index}. {item['task']} — {subject_text}")
    else:
        st.info("No study tasks added yet.")

elif page == "About":
    st.title("About SmartStudy AI")
    st.write(
        "SmartStudy AI is a personal educational platform with an AI study "
        "assistant, notes summarizer, MCQ practice, and study planner."
    )
    st.markdown("**Learn Smarter. Study Better.**")
