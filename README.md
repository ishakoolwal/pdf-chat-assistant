# 📄 PDF Chat Assistant

Chat with any PDF in plain English. Upload a document, ask questions like *"summarize this"* or *"what does it say about leave policy?"*, and get answers that come **only from your PDF**, with the page number they came from.

Built with Python, Streamlit, pypdf and the Groq API.

![Screenshot of the PDF Chat Assistant](screenshots/app.png)

> *Screenshot: run the app and save a screenshot as `screenshots/app.png`.*

---

## ✨ Features

- **Upload any text-based PDF**: notes, reports, book chapters, handbooks, up to 500 pages
- **Works with long PDFs**: only the pages that match your question are sent to the AI
- **Ask in plain English**: summaries, main points, specific facts, page-by-page questions
- **Answers only from the document**: if the answer isn't in the PDF, it says *"I couldn't find that in the document."*
- **Page references**: answers mention the page they came from, like *(Page 3)*
- **Chat memory**: ask follow-up questions like *"explain that more simply"*
- **Clean, modern web interface**: suggested questions, chat bubbles, file info card, *Clear chat* button
- **Try it instantly**: a built-in sample PDF, one click away
- **Friendly error messages** for missing API key, no PDF, scanned/empty PDFs, and files that are too large

## 🧠 How it works

```
 Your PDF ──► Read text page by page ──► Pick the pages that ──► Send pages + chat + ──► Answer with
              (pypdf)                    match the question      question to the AI      page numbers
```

1. **Read the PDF.** `pypdf` pulls the text out of every page.
2. **Pick the useful pages.** Short PDFs are sent whole. For long PDFs, a simple keyword search finds the pages that match your question. If you name a page ("page 12"), that page is included. If you ask for a summary, pages from across the document are used.
3. **Send it to the AI.** The chosen pages (each marked like `--- Page 3 ---`), the recent chat, and your question go to a large language model through the Groq API. The instructions tell the model to answer *only* from those pages and to mention page numbers.
4. **Show the answer.** The reply appears in the chat with a note showing which pages were searched, and it's saved so your next question can build on it.

## 🛠️ Tech used

| Tool | What it does here |
|---|---|
| [Python 3.10+](https://www.python.org/) | The programming language |
| [Streamlit](https://streamlit.io/) | The web page (upload button, chat box) |
| [pypdf](https://pypdf.readthedocs.io/) | Reads text from PDF files |
| [Groq API](https://console.groq.com/) | Runs the AI model (`openai/gpt-oss-120b`) |
| [python-dotenv](https://pypi.org/project/python-dotenv/) | Loads the API key from a `.env` file |

## 📁 Project structure

```
pdf-chat-assistant/
├── app.py              # Streamlit web page
├── ai_helper.py        # Sends the chosen pages + chat + question to the AI
├── page_finder.py      # Picks which pages are useful for a question
├── pdf_reader.py       # Reads a PDF and returns the text of each page
├── style.css           # Custom styling for the web page
├── .streamlit/
│   └── config.toml     # Theme colors
├── samples/
│   ├── sample.pdf          # 4-page fictional company handbook
│   └── library_report.pdf  # 10-page fictional library annual report
├── screenshots/        # Screenshots for this README
├── requirements.txt    # Python libraries
├── .env.example        # Template for your API key
└── .gitignore          # Keeps .env and venv/ out of Git
```

## 🚀 Setup

**You need:** Python 3.10 or newer, and a free Groq API key from [console.groq.com/keys](https://console.groq.com/keys).

1. **Clone the project**
   ```bash
   git clone https://github.com/ishakoolwal/pdf-chat-assistant.git
   cd pdf-chat-assistant
   ```

2. **Create and turn on a virtual environment**
   ```bash
   python -m venv venv

   # Windows
   venv\Scripts\activate
   # macOS / Linux
   source venv/bin/activate
   ```

3. **Install the libraries**
   ```bash
   pip install -r requirements.txt
   ```

4. **Add your API key.** Copy `.env.example` to a new file named `.env` and put your key in it:
   ```
   GROQ_API_KEY=gsk_your_key_here
   ```
   `.env` is listed in `.gitignore`, so your key is never uploaded.

## ▶️ How to run

```bash
streamlit run app.py
```

Your browser opens at **http://localhost:8501**. Upload a PDF from the sidebar (or click **Try the sample PDF**) and start asking questions.

You can also test each part on its own in the terminal:

```bash
python pdf_reader.py samples/sample.pdf                  # print the text of a PDF, page by page
python page_finder.py samples/sample.pdf "leave policy"  # see which pages get picked
python ai_helper.py                                      # chat with the sample PDF in the terminal
python ai_helper.py path/to/your.pdf                     # ...or with any PDF
```

## ⚠️ Limitations

- **Scanned PDFs** (pictures of pages) have no text to read, so they aren't supported yet.
- **Size limits:** up to 500 pages and 50 MB per PDF (`MAX_PAGES` in `pdf_reader.py`, `MAX_FILE_SIZE_MB` in `app.py`).
- **Long PDFs send only some pages.** Groq's free plan allows about 8,000 tokens per minute, so each question sends at most ~10,000 characters of PDF text (`MAX_DOCUMENT_CHARACTERS` in `page_finder.py`). This works well for specific questions. *"Summarize this"* on a long PDF is based on a sample of pages, not the whole document.
- **Keyword search is simple.** It matches words, not meaning, so a question that uses different words than the PDF (e.g. "vacation" vs. "annual leave") may miss the right page. Rephrasing usually helps.
- **Free plan:** about 100 questions per day. If you ask several questions very quickly, you may need to wait a minute.
- The AI can still make mistakes. Check important answers against the PDF.

## 🔮 Future improvements

- **Smarter search:** replace keyword matching with embeddings, so pages are found by meaning instead of exact words (full RAG)
- **Better summaries of long PDFs:** summarize the document in parts, then combine the part summaries
- **Multiple PDFs:** upload several files and ask questions across all of them
- **Scanned PDFs:** add OCR (text recognition) to read pictures of pages
- **Streaming answers:** show the answer word by word as it's written
- **Clickable sources:** show the exact sentence from the PDF next to each answer
- **Export chat:** download the conversation as a text or PDF file
- **Deploy online:** host it on Streamlit Community Cloud so anyone can try it

## 📝 Note

The sample PDFs describe a **fictional** company and a **fictional** library, and are only for testing.
