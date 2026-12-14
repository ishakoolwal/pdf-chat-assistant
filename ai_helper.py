# ai_helper.py
# Sends the useful PDF pages + the chat + a question to the AI (through Groq)
# and returns the answer.

import os

import groq
from dotenv import load_dotenv

from page_finder import build_document, pick_pages

# The AI model we use on Groq. You can swap this for another model
# from https://console.groq.com/docs/models
MODEL = "openai/gpt-oss-120b"

# How many earlier chat messages we send along with each new question.
# This is the AI's "memory". We keep only the most recent ones, so a long
# chat doesn't go over Groq's free limit (about 8,000 tokens per minute).
MAX_HISTORY_MESSAGES = 6

# The exact sentence the AI must use when the answer is not in the PDF.
NOT_FOUND_MESSAGE = "I couldn't find that in the document."

# Instructions for the AI. The parts in {curly brackets} get filled in below.
SYSTEM_PROMPT = """You are a helpful assistant that answers questions about one document.

The document has {total_pages} pages. To keep things fast, you are shown only the
pages most related to the question: {shown_pages}.

Rules:
1. Answer ONLY using the pages below. Do not use outside knowledge.
2. If the answer is not in these pages, reply with exactly this sentence and nothing else:
   {not_found}
3. When possible, say which page the answer came from, like "(Page 3)".
   Each page starts with a marker like "--- Page 3 ---".
4. Requests like "summarize this" or "what are the main points" are about the
   document, so answer them from the pages you have.
5. Keep answers clear and short. Use bullet points for lists.

<document>
{document}
</document>"""


def get_client():
    """Read the API key from the .env file and create a Groq client."""
    load_dotenv()  # copies the values from .env into the environment
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key or api_key == "your-api-key-here":
        raise ValueError(
            "Groq API key not found. Create a .env file with the line "
            "GROQ_API_KEY=your-key (see .env.example)."
        )

    # max_retries: if Groq says "too many requests", the library waits
    # and tries again a few times before giving up.
    return groq.Groq(api_key=api_key, max_retries=3)


def ask_ai(pages, chat_history, question):
    """
    Ask the AI a question about the PDF.

    pages is the list of page texts from read_pdf().
    chat_history is a list of earlier messages, like:
        [{"role": "user", "content": "How many sick days?"},
         {"role": "assistant", "content": "10 paid days per year (Page 3)."}]
    Sending it is what lets the AI understand follow-up questions
    such as "and what about annual leave?".

    Returns two things: the answer text, and the list of page numbers we sent.
    """
    client = get_client()

    # 1. Pick the pages that matter for this question (see page_finder.py).
    page_numbers = pick_pages(pages, question, chat_history)
    document_text = build_document(pages, page_numbers)

    shown_pages = ", ".join([str(number) for number in page_numbers])

    # 2. The "system" message holds the rules + the chosen pages.
    system_message = SYSTEM_PROMPT.format(
        total_pages=len(pages),
        shown_pages=shown_pages,
        not_found=NOT_FOUND_MESSAGE,
        document=document_text,
    )
    messages = [{"role": "system", "content": system_message}]

    # 3. Then the earlier chat (only the last few messages).
    for message in chat_history[-MAX_HISTORY_MESSAGES:]:
        messages.append({"role": message["role"], "content": message["content"]})

    # 4. Finally, the new question.
    messages.append({"role": "user", "content": question})

    # Send everything to Groq, and turn technical errors into friendly messages.
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            temperature=0.2,  # low = more focused, factual answers
            max_completion_tokens=1500,  # longest answer we allow (includes the model's thinking)
        )
    except groq.AuthenticationError:
        raise ValueError("Your Groq API key was rejected. Please check the key in your .env file.")
    except groq.RateLimitError:
        raise ValueError(
            "Groq's free plan limit was reached (it allows about 8,000 tokens per minute "
            "and 100 questions per day). Please wait a minute and try again."
        )
    except groq.APIConnectionError:
        raise ValueError("Could not connect to Groq. Please check your internet connection.")
    except groq.APIStatusError as error:
        raise ValueError("Groq returned an error: " + str(error.message))

    # The answer text is inside the first "choice".
    answer = response.choices[0].message.content
    return answer, page_numbers


# Test this file alone with a small chat in the terminal:
#     python ai_helper.py                  (uses the sample PDF)
#     python ai_helper.py path/to/file.pdf
# Type "quit" to stop.
if __name__ == "__main__":
    import sys

    from pdf_reader import read_pdf

    path = sys.argv[1] if len(sys.argv) > 1 else "samples/sample.pdf"
    pages = read_pdf(path)
    print("Loaded", path, "with", len(pages), "pages. Ask me anything (type 'quit' to stop).\n")

    chat_history = []  # starts empty and grows as we chat

    while True:
        question = input("You: ").strip()
        if question.lower() in ("quit", "exit"):
            break
        if question == "":
            continue

        try:
            answer, used_pages = ask_ai(pages, chat_history, question)
        except ValueError as error:
            print("Error:", error, "\n")
            continue

        print("AI:", answer)
        print("(Pages sent to the AI:", used_pages, ")\n")

        # Remember both sides of the conversation for the next question.
        chat_history.append({"role": "user", "content": question})
        chat_history.append({"role": "assistant", "content": answer})
