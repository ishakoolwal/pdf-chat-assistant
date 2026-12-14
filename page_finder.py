# page_finder.py
# Picks which pages of the PDF to send to the AI for a question.
#
# Why? Groq's free plan only lets us send about 8,000 tokens per minute
# (that's the PDF text + the chat + the answer together). A long PDF is
# much bigger than that, so we send only the pages that matter.
#
# How? A simple keyword search:
#   - If the question names a page ("page 3"), we take that page.
#   - We score every page by how often the question's words appear in it,
#     and take the best pages until we reach our size limit.
#   - If no words match (e.g. "summarize this"), we take pages spread
#     evenly across the document.

import re  # "regular expressions": a built-in tool for finding patterns in text

# The most PDF text (in characters) we send with one question.
# About 10,000 characters = about 2,500 tokens, which leaves room for
# the chat history and the answer within Groq's free limit.
MAX_DOCUMENT_CHARACTERS = 10000

# Very common words that don't help us find the right page.
COMMON_WORDS = {
    "the", "and", "for", "are", "was", "were", "what", "which", "who", "whom",
    "this", "that", "these", "those", "with", "from", "about", "into", "does",
    "did", "have", "has", "had", "how", "why", "when", "where", "can", "could",
    "would", "should", "will", "you", "your", "they", "them", "their", "there",
    "its", "our", "say", "says", "said", "tell", "more", "please", "give",
    "explain", "list", "show", "document", "pdf", "page", "pages", "main",
    "point", "points", "summarize", "summary", "all", "any", "some", "also",
    "than", "then", "just", "like", "not", "but", "out", "get", "much", "many",
}


def get_keywords(text):
    """Return the useful words in a piece of text, in lowercase, without repeats."""
    words = re.findall(r"[a-z0-9]+", text.lower())  # split into words
    keywords = []
    for word in words:
        if len(word) >= 3 and word not in COMMON_WORDS and word not in keywords:
            keywords.append(word)
    return keywords


def find_page_numbers(text):
    """Find page numbers mentioned like "page 3" or "Page 12". Returns a list of ints."""
    numbers = re.findall(r"page\s*(\d+)", text.lower())
    result = []
    for number in numbers:
        result.append(int(number))
    return result


def pick_pages(pages, question, chat_history):
    """
    Choose which pages to send for this question.
    pages is a list of page texts (pages[0] is page 1).
    Returns a sorted list of page numbers, like [2, 5, 9].
    """
    total_pages = len(pages)

    # 1. Small PDF? Then just send every page.
    total_characters = 0
    for page_text in pages:
        total_characters += len(page_text)
    if total_characters <= MAX_DOCUMENT_CHARACTERS:
        return list(range(1, total_pages + 1))

    # For follow-up questions like "tell me more", also use the previous
    # question to find the right pages.
    search_text = question
    for message in chat_history[-2:]:
        if message["role"] == "user":
            search_text += " " + message["content"]

    # 2. Pages the question names directly come first.
    chosen = []
    for number in find_page_numbers(question):
        if 1 <= number <= total_pages and number not in chosen:
            chosen.append(number)

    # 3. Score each page: how many times do the keywords appear in it?
    keywords = get_keywords(search_text)
    scored_pages = []  # list of (score, page_number)
    for index in range(total_pages):
        page_text = pages[index].lower()
        score = 0
        for keyword in keywords:
            score += page_text.count(keyword)
        if score > 0:
            scored_pages.append((score, index + 1))

    # Highest score first. (item[0] is the score.)
    scored_pages.sort(key=lambda item: item[0], reverse=True)

    ranked = []
    for score, page_number in scored_pages:
        ranked.append(page_number)

    # 4. Nothing matched (like "summarize this")? Spread pages across the PDF.
    if len(ranked) == 0:
        average_page_length = max(1, total_characters // total_pages)
        pages_that_fit = max(1, MAX_DOCUMENT_CHARACTERS // average_page_length)
        step = max(1, total_pages // pages_that_fit)
        ranked = list(range(1, total_pages + 1, step))

    # 5. Add ranked pages until we reach the size limit.
    used_characters = 0
    for number in chosen:
        used_characters += len(pages[number - 1])

    for number in ranked:
        if number in chosen:
            continue
        page_length = len(pages[number - 1])
        if used_characters + page_length <= MAX_DOCUMENT_CHARACTERS:
            chosen.append(number)
            used_characters += page_length

    # Always send at least one page (even if it's very long; it gets cut below).
    if len(chosen) == 0:
        chosen.append(ranked[0])

    chosen.sort()  # page order reads more naturally
    return chosen


def build_document(pages, page_numbers):
    """Join the chosen pages into one text, with a "--- Page N ---" marker before each."""
    text = ""
    for number in page_numbers:
        text += "--- Page " + str(number) + " ---\n"
        text += pages[number - 1] + "\n\n"

    # Safety net: if one page is huge, cut the text to our limit.
    if len(text) > MAX_DOCUMENT_CHARACTERS:
        text = text[:MAX_DOCUMENT_CHARACTERS] + "\n[Text cut here because it was too long]"

    return text


# Test alone:  python page_finder.py "path/to/file.pdf" "your question"
if __name__ == "__main__":
    import sys

    from pdf_reader import read_pdf

    path = sys.argv[1] if len(sys.argv) > 1 else "samples/sample.pdf"
    question = sys.argv[2] if len(sys.argv) > 2 else "leave policy"

    pages = read_pdf(path)
    print("PDF has", len(pages), "pages.")
    print("Keywords:", get_keywords(question))
    print("Pages picked for", repr(question), "->", pick_pages(pages, question, []))
