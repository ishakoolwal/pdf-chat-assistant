# app.py
# The web page for the PDF Chat Assistant, built with Streamlit.
# Start it with:   streamlit run app.py
#
# How Streamlit works (in short): every time you click or type something,
# Streamlit runs this whole file again from top to bottom.
# Anything we want to keep between runs (like the chat) goes in
# st.session_state, which is like a dictionary that Streamlit remembers.

import html
import os

import streamlit as st

from ai_helper import MODEL, ask_ai, get_client
from pdf_reader import read_pdf

# ---------- Settings ----------
APP_FOLDER = os.path.dirname(os.path.abspath(__file__))
SAMPLE_PDF_PATH = os.path.join(APP_FOLDER, "samples", "sample.pdf")
STYLE_PATH = os.path.join(APP_FOLDER, "style.css")
MAX_FILE_SIZE_MB = 50

# Clickable example questions shown before the first message.
SUGGESTED_QUESTIONS = [
    "Summarize this document",
    "What are the main points of page 1?",
    "List the important numbers and dates",
]

# ---------- Page setup ----------
st.set_page_config(page_title="PDF Chat Assistant", page_icon="📄", layout="centered")

# Load our extra styling from style.css.
with open(STYLE_PATH, encoding="utf-8") as css_file:
    st.markdown("<style>" + css_file.read() + "</style>", unsafe_allow_html=True)

# Values we want to remember between reruns. Set them once, the first time.
if "messages" not in st.session_state:
    st.session_state.messages = []  # the chat: list of {"role", "content"}
if "use_sample" not in st.session_state:
    st.session_state.use_sample = False  # True after "Try the sample PDF"
if "file_id" not in st.session_state:
    st.session_state.file_id = None  # tells us when a different PDF is chosen

# ---------- Sidebar: upload the PDF ----------
with st.sidebar:
    st.markdown('<div class="sidebar-brand">📄 <span>PDF Chat</span></div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sidebar-tagline">Ask questions about any PDF in plain English.</div>',
        unsafe_allow_html=True,
    )

    uploaded_file = st.file_uploader("Upload a PDF", type="pdf")

    # Offer the sample PDF when nothing is uploaded, so anyone can try the app.
    if uploaded_file is None:
        if st.button("✨ Try the sample PDF", width="stretch"):
            st.session_state.use_sample = True

# ---------- Header banner ----------
st.markdown(
    '<div class="hero">'
    '<div class="hero-badge">⚡ Powered by Groq</div>'
    "<h1>Chat with your PDF</h1>"
    "<p>Upload a document and ask anything. Answers come only from your PDF, "
    "with the page they came from.</p>"
    "</div>",
    unsafe_allow_html=True,
)

# ---------- Check the API key before anything else ----------
try:
    get_client()
except ValueError as error:
    st.error("🔑 " + str(error))
    st.stop()  # stop running the rest of the page

# ---------- Decide which PDF to use ----------
if uploaded_file is not None:
    pdf_source = uploaded_file
    file_name = uploaded_file.name
    file_size = uploaded_file.size
elif st.session_state.use_sample:
    pdf_source = SAMPLE_PDF_PATH
    file_name = "sample.pdf"
    file_size = os.path.getsize(SAMPLE_PDF_PATH)
else:
    pdf_source = None

# No PDF yet: show a welcome screen and stop here.
if pdf_source is None:
    st.markdown('<div class="section-title">How it works</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="steps">'
        '<div class="step"><div class="step-icon">📤</div><h4>1. Upload</h4>'
        "<p>Add a PDF from the sidebar: notes, a report, a book chapter.</p></div>"
        '<div class="step"><div class="step-icon">💬</div><h4>2. Ask</h4>'
        "<p>Type a question in normal English, or summarize the whole thing.</p></div>"
        '<div class="step"><div class="step-icon">📌</div><h4>3. Get answers</h4>'
        "<p>Answers come only from your PDF, with page numbers.</p></div>"
        "</div>",
        unsafe_allow_html=True,
    )
    st.info("👈 Upload a PDF in the sidebar to start, or click **Try the sample PDF**.")
    st.stop()

# PDF too big (in megabytes)?
if file_size > MAX_FILE_SIZE_MB * 1024 * 1024:
    st.error(
        "📦 This file is too big. Please upload a PDF smaller than "
        + str(MAX_FILE_SIZE_MB)
        + " MB."
    )
    st.stop()

# ---------- Read the PDF (only when a new file is chosen) ----------
file_id = file_name + "-" + str(file_size)

if st.session_state.file_id != file_id:
    try:
        with st.spinner("Reading your PDF..."):
            pages = read_pdf(pdf_source)
    except ValueError as error:
        st.error("⚠️ " + str(error))
        st.stop()

    # Count all the characters, just to show in the sidebar.
    total_characters = 0
    for page_text in pages:
        total_characters += len(page_text)

    # Save the result and start a fresh chat for the new PDF.
    st.session_state.file_id = file_id
    st.session_state.pages = pages
    st.session_state.total_characters = total_characters
    st.session_state.messages = []

# ---------- Sidebar: file info + Clear chat ----------
with st.sidebar:
    # html.escape makes sure a strange file name can't break our HTML.
    st.markdown(
        '<div class="file-card"><div class="file-icon">📄</div><div>'
        '<div class="file-name">' + html.escape(file_name) + "</div>"
        '<div class="file-meta">'
        + str(len(st.session_state.pages))
        + " pages · "
        + f"{st.session_state.total_characters:,}"
        + " characters</div>"
        "</div></div>",
        unsafe_allow_html=True,
    )

    if st.button("🗑️ Clear chat", width="stretch"):
        st.session_state.messages = []
        st.rerun()  # redraw the page right away

    st.markdown(
        '<div class="sidebar-footer">Model: ' + MODEL + "<br>"
        "Answers use only the text inside your PDF.</div>",
        unsafe_allow_html=True,
    )

# ---------- Suggested questions (only before the first message) ----------
clicked_question = None

if len(st.session_state.messages) == 0:
    st.markdown('<div class="section-title">Try asking</div>', unsafe_allow_html=True)
    columns = st.columns(len(SUGGESTED_QUESTIONS))
    for i in range(len(SUGGESTED_QUESTIONS)):
        if columns[i].button(SUGGESTED_QUESTIONS[i], key="suggestion_" + str(i), width="stretch"):
            clicked_question = SUGGESTED_QUESTIONS[i]

# ---------- Show the chat so far ----------
def pages_caption(page_numbers):
    """Small note under an answer, e.g. "Searched pages 3, 7, 12 of 120"."""
    page_list = ", ".join([str(number) for number in page_numbers])
    return "📑 Searched pages " + page_list + " of " + str(len(st.session_state.pages))


for message in st.session_state.messages:
    if message["role"] == "user":
        avatar = "🧑"
    else:
        avatar = "🤖"
    with st.chat_message(message["role"], avatar=avatar):
        st.markdown(message["content"])
        # For long PDFs, show which pages the answer was based on.
        if "pages" in message and len(message["pages"]) < len(st.session_state.pages):
            st.caption(pages_caption(message["pages"]))

# ---------- Ask a new question ----------
typed_question = st.chat_input("Ask a question about " + file_name + "...")

# The question comes from the chat box or from a suggestion button.
question = typed_question or clicked_question

if question:
    # Show the question right away.
    with st.chat_message("user", avatar="🧑"):
        st.markdown(question)

    # Ask the AI, sending the earlier chat so follow-up questions work.
    with st.chat_message("assistant", avatar="🤖"):
        try:
            with st.spinner("Searching the document..."):
                answer, used_pages = ask_ai(st.session_state.pages, st.session_state.messages, question)
        except ValueError as error:
            st.error("⚠️ " + str(error))
            st.stop()

    # Save both messages, then redraw the page so the chat shows them.
    # We also save which pages were used, to show under the answer.
    st.session_state.messages.append({"role": "user", "content": question})
    st.session_state.messages.append({"role": "assistant", "content": answer, "pages": used_pages})
    st.rerun()
