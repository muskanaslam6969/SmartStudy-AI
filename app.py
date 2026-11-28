import re
import random
from collections import Counter
from io import BytesIO

import streamlit as st
from pypdf import PdfReader

st.set_page_config(
    page_title="SmartStudy AI - Free Study Hub",
    page_icon="🎓",
    layout="wide",
)

# -------------------- Styling --------------------
st.markdown(
    """
    <style>
    .stApp { background: #0b1224; color: #f8fafc; }
    [data-testid="stSidebar"] { background: #131e36; }
    h1, h2, h3 { color: #a5b4fc; }
    div[data-testid="stMetric"] {
        background: #172443;
        padding: 14px;
        border-radius: 12px;
    }
    .stButton button {
        background: #6558d3;
        color: white;
        border-radius: 9px;
        border: 0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# -------------------- Session data --------------------
defaults = {
    "tasks": [],
    "notes_text": "",
    "notes_title": "",
    "quiz_questions": [],
    "quiz_submitted": False,
    "flashcards": [],
    "card_index": 0,
    "completed_tasks": [],
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# -------------------- Offline study helpers --------------------
STOP_WORDS = {
    "about", "above", "after", "again", "against", "also", "among", "because",
    "before", "being", "below", "between", "both", "could", "does", "doing",
    "during", "each", "from", "further", "have", "having", "here", "hers",
    "himself", "into", "itself", "more", "most", "other", "over", "same",
    "should", "some", "such", "than", "that", "their", "theirs", "them",
    "themselves", "then", "there", "these", "they", "this", "those", "through",
    "under", "until", "very", "what", "when", "where", "which", "while",
    "with", "would", "your", "from", "were", "been", "will", "shall",
    "the", "and", "for", "are", "was", "you", "but", "not", "can", "its",
    "has", "had", "his", "her", "she", "him", "our", "out", "use", "used",
    "using", "one", "two", "may", "per", "all", "any", "how", "why",
    "who", "whom", "whose", "a", "an", "of", "to", "in", "on", "at", "by",
    "is", "it", "as", "or", "if", "be", "we", "i",
}


def clean_text(text):
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [p.strip() for p in parts if len(p.strip().split()) >= 5]


def keywords(text, limit=12):
    words = re.findall(r"\b[A-Za-z][A-Za-z'-]{3,}\b", text.lower())
    useful = [w for w in words if w not in STOP_WORDS]
    return [word for word, _ in Counter(useful).most_common(limit)]


def make_summary(text, sentence_count=5):
    sentences = split_sentences(text)
    if not sentences:
        return "Please add more detailed notes (at least a few complete sentences)."
    all_words = re.findall(r"\b[A-Za-z][A-Za-z'-]{3,}\b", text.lower())
    useful_words = [w for w in all_words if w not in STOP_WORDS]
    frequencies = Counter(useful_words)
    scored = []
    for index, sentence in enumerate(sentences):
        words = re.findall(r"\b[A-Za-z][A-Za-z'-]{3,}\b", sentence.lower())
        score = sum(frequencies[w] for w in words if w not in STOP_WORDS)
        score = score / max(len(words), 1)
        scored.append((score, index, sentence))
    selected = sorted(scored, reverse=True)[: min(sentence_count, len(scored))]
    selected = sorted(selected, key=lambda item: item[1])
    return "\n\n".join(f"• {sentence}" for _, _, sentence in selected)


def make_flashcards(text, limit=10):
    sentences = split_sentences(text)
    cards = []
    for sentence in sentences:
        terms = keywords(sentence, limit=1)
        if not terms:
            continue
        term = terms[0]
        pattern = re.compile(r"\b" + re.escape(term) + r"\b", re.IGNORECASE)
        question = pattern.sub("________", sentence, count=1)
        if question != sentence:
            cards.append({"question": question, "answer": term})
        if len(cards) >= limit:
            break
    return cards


def make_quiz(text, count=5):
    sentences = split_sentences(text)
    pool = keywords(text, limit=30)
    questions = []
    for sentence in sentences:
        sentence_terms = keywords(sentence, limit=5)
        if not sentence_terms:
            continue
        answer = sentence_terms[0]
        pattern = re.compile(r"\b" + re.escape(answer) + r"\b", re.IGNORECASE)
        question_text = pattern.sub("________", sentence, count=1)
        if question_text == sentence:
            continue
        distractors = [word for word in pool if word.lower() != answer.lower()]
        random.shuffle(distractors)
        options = [answer] + distractors[:3]
        if len(options) < 4:
            continue
        random.shuffle(options)
        questions.append({
            "question": question_text,
            "options": options,
            "answer": answer,
        })
        if len(questions) >= count:
            break
    return questions


def extract_uploaded_text(uploaded_file):
    suffix = uploaded_file.name.lower().rsplit(".", 1)[-1]
    if suffix == "txt":
        return uploaded_file.getvalue().decode("utf-8", errors="ignore")
    if suffix == "pdf":
        reader = PdfReader(BytesIO(uploaded_file.getvalue()))
        pages = []
        for page in reader.pages:
            pages.append(page.extract_text() or "")
        return "\n".join(pages)
    raise ValueError("Please upload a TXT or PDF file.")


# -------------------- Sidebar --------------------
st.sidebar.title("🎓 SmartStudy AI")
st.sidebar.caption("Your free personal study hub")
page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "My Notes",
        "Notes Summary",
        "Practice Quiz",
        "Flashcards",
        "Study Planner",
        "Study Tips",
        "About",
    ],
)
st.sidebar.markdown("---")
st.sidebar.caption("Free tools • No paid API required")

# -------------------- Dashboard --------------------
if page == "Dashboard":
    st.title("🎓 Welcome to SmartStudy AI")
    st.subheader("Learn Smarter. Study Better. Achieve More.")
    c1, c2, c3 = st.columns(3)
    c1.metric("Study tasks", len(st.session_state.tasks))
    c2.metric("Notes saved this session", 1 if st.session_state.notes_text else 0)
    c3.metric("Flashcards created", len(st.session_state.flashcards))

    st.markdown("### Your Study Hub")
    st.write("Choose a tool from the left menu to begin.")
    st.info(
        "This version uses built-in study tools. It does not call a paid AI API. "
        "Its summaries and quizzes are generated from the notes you provide."
    )
    st.markdown("### Quick start")
    st.markdown(
        """
        1. Open **My Notes** and paste notes or upload a TXT/PDF file.
        2. Open **Notes Summary** to create a short extractive summary.
        3. Open **Practice Quiz** to make a quiz from your notes.
        4. Open **Flashcards** to practise key terms.
        5. Use **Study Planner** to track your study tasks.
        """
    )

# -------------------- My Notes --------------------
elif page == "My Notes":
    st.title("📚 My Notes")
    st.write("Paste your notes or upload a TXT/PDF file. Your notes are kept in this browser session.")
    uploaded = st.file_uploader("Upload notes", type=["txt", "pdf"])
    if uploaded is not None:
        try:
            extracted = clean_text(extract_uploaded_text(uploaded))
            if extracted:
                st.session_state.notes_text = extracted
                st.session_state.notes_title = uploaded.name
                st.success(f"Loaded: {uploaded.name}")
            else:
                st.warning("No readable text was found. Scanned/image-only PDFs may need OCR.")
        except Exception as error:
            st.error(f"Could not read this file: {error}")

    title = st.text_input(
        "Notes title",
        value=st.session_state.notes_title or "My Study Notes",
    )
    pasted = st.text_area(
        "Or paste your notes here",
        value=st.session_state.notes_text,
        height=280,
        placeholder="Paste your class notes here...",
    )
    if st.button("Save Notes"):
        st.session_state.notes_text = clean_text(pasted)
        st.session_state.notes_title = title.strip() or "My Study Notes"
        st.session_state.quiz_questions = []
        st.session_state.quiz_submitted = False
        st.session_state.flashcards = []
        st.success("Notes saved for this session.")
    if st.session_state.notes_text:
        st.caption(
            f"Current notes: {st.session_state.notes_title} • "
            f"{len(st.session_state.notes_text.split())} words"
        )

# -------------------- Notes Summary --------------------
elif page == "Notes Summary":
    st.title("🧠 Notes Summary")
    st.write(
        "This free tool selects important sentences from your notes. "
        "It is an extractive summary, not an AI-generated explanation."
    )
    if not st.session_state.notes_text:
        st.info("First add notes in the My Notes section.")
    else:
        number = st.slider("Number of summary points", 3, 10, 5)
        if st.button("Create Summary"):
            st.session_state.summary = make_summary(
                st.session_state.notes_text, number
            )
        if "summary" in st.session_state:
            st.markdown("### Summary")
            st.write(st.session_state.summary)
            st.download_button(
                "Download summary",
                st.session_state.summary,
                file_name="smartstudy_summary.txt",
                mime="text/plain",
            )
        st.markdown("### Important keywords")
        st.write(", ".join(keywords(st.session_state.notes_text, 15)) or "No keywords found.")

# -------------------- Practice Quiz --------------------
elif page == "Practice Quiz":
    st.title("📝 Practice Quiz")
    st.write("Create fill-in-the-blank MCQs automatically from your saved notes.")
    if not st.session_state.notes_text:
        st.info("First add notes in the My Notes section.")
    else:
        if st.button("Generate Quiz"):
            st.session_state.quiz_questions = make_quiz(
                st.session_state.notes_text, 5
            )
            st.session_state.quiz_submitted = False
        questions = st.session_state.quiz_questions
        if questions:
            if len(questions) < 3:
                st.warning("Not enough suitable sentences. Add longer notes with more key terms.")
            answers = []
            for i, item in enumerate(questions):
                st.markdown(f"**Question {i + 1}.** {item['question']}")
                selected = st.radio(
                    "Choose the missing term:",
                    item["options"],
                    key=f"generated_quiz_{i}",
                )
                answers.append(selected)
            if st.button("Check My Answers"):
                score = sum(
                    answers[i].lower() == questions[i]["answer"].lower()
                    for i in range(len(questions))
                )
                st.session_state.quiz_submitted = True
                st.session_state.quiz_score = score
            if st.session_state.quiz_submitted:
                st.success(
                    f"Your score: {st.session_state.quiz_score}/{len(questions)}"
                )
                with st.expander("See correct answers"):
                    for i, item in enumerate(questions):
                        st.write(f"{i + 1}. {item['answer']}")

# -------------------- Flashcards --------------------
elif page == "Flashcards":
    st.title("🗂️ Flashcards")
    st.write("Turn key terms in your notes into quick fill-in-the-blank flashcards.")
    if not st.session_state.notes_text:
        st.info("First add notes in the My Notes section.")
    else:
        if st.button("Create Flashcards"):
            st.session_state.flashcards = make_flashcards(
                st.session_state.notes_text, 10
            )
            st.session_state.card_index = 0
        cards = st.session_state.flashcards
        if cards:
            index = st.session_state.card_index % len(cards)
            st.markdown(f"### Card {index + 1} of {len(cards)}")
            st.info(cards[index]["question"])
            if st.button("Reveal Answer"):
                st.success(f"Answer: {cards[index]['answer']}")
            left, right = st.columns(2)
            if left.button("Previous"):
                st.session_state.card_index = (index - 1) % len(cards)
                st.rerun()
            if right.button("Next"):
                st.session_state.card_index = (index + 1) % len(cards)
                st.rerun()

# -------------------- Study Planner --------------------
elif page == "Study Planner":
    st.title("📅 Study Planner")
    st.write("Add tasks and tick them off as you complete them.")
    with st.form("add_task_form", clear_on_submit=True):
        task = st.text_input("Study task", placeholder="e.g. Revise Python loops")
        subject = st.text_input("Subject", placeholder="e.g. Programming")
        due_date = st.date_input("Target date")
        submitted = st.form_submit_button("Add Task")
    if submitted:
        if task.strip():
            st.session_state.tasks.append({
                "task": task.strip(),
                "subject": subject.strip() or "General",
                "due": str(due_date),
                "done": False,
            })
            st.success("Task added.")
        else:
            st.warning("Please enter a task.")

    if st.session_state.tasks:
        st.markdown("### My tasks")
        for i, item in enumerate(st.session_state.tasks):
            label = f"{item['task']} — {item['subject']} — {item['due']}"
            checked = st.checkbox(
                label,
                value=item["done"],
                key=f"task_check_{i}",
            )
            st.session_state.tasks[i]["done"] = checked
        if st.button("Clear completed tasks"):
            st.session_state.tasks = [
                item for item in st.session_state.tasks if not item["done"]
            ]
            st.rerun()
    else:
        st.info("You have no tasks yet.")

# -------------------- Study Tips --------------------
elif page == "Study Tips":
    st.title("💡 Study Tips")
    st.markdown(
        """
        - **Active recall:** Close your notes and try to explain the topic from memory.
        - **Spaced practice:** Review a topic again after a day, a few days, and a week.
        - **Small goals:** Break a large assignment into short tasks.
        - **Practice questions:** Test what you understand instead of only rereading.
        - **Teach the topic:** Explain it in your own words as if teaching a friend.
        - **Take breaks:** Short breaks can help you stay focused.
        """
    )

# -------------------- About --------------------
elif page == "About":
    st.title("About SmartStudy AI")
    st.write(
        "SmartStudy AI is a free study workspace with notes, extractive summaries, "
        "practice quizzes, flashcards, and a study planner."
    )
    st.warning(
        "This version does not include an AI chatbot. Its study tools work locally "
        "inside the app and do not require an OpenAI API key."
    )
    st.caption(
        "Note: Streamlit session data may reset when the app restarts or the session ends. "
        "Download important summaries if you want to keep them."
    )
