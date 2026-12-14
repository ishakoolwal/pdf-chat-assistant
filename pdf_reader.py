# pdf_reader.py
# Reads a PDF file and turns it into plain text, page by page.

from pypdf import PdfReader

# The biggest PDF we accept, in pages. Long PDFs are fine because we only
# send the most useful pages to the AI for each question (see page_finder.py).
MAX_PAGES = 500


def read_pdf(pdf_file):
    """
    Read a PDF and return a list with the text of each page.
    pages[0] is page 1, pages[1] is page 2, and so on.

    pdf_file can be a file path like "samples/sample.pdf"
    or a file uploaded through Streamlit.

    If something is wrong, this raises a ValueError with a friendly message.
    """
    # Step 1: open the PDF. If the file is missing, broken or not a real PDF,
    # pypdf fails here.
    try:
        reader = PdfReader(pdf_file)
        page_count = len(reader.pages)
    except Exception:
        raise ValueError("Could not open this file. Please make sure it is a valid PDF.")

    if page_count == 0:
        raise ValueError("This PDF has no pages.")

    if page_count > MAX_PAGES:
        raise ValueError(
            "This PDF has " + str(page_count) + " pages. The limit is "
            + str(MAX_PAGES) + " pages. Please try a shorter PDF."
        )

    # Step 2: go through every page and collect its text.
    pages = []
    found_any_text = False

    for page in reader.pages:
        page_text = page.extract_text() or ""  # "or" gives "" if a page has no text
        page_text = page_text.strip()
        if page_text != "":
            found_any_text = True
        pages.append(page_text)

    # Step 3: no text at all usually means a scanned PDF (pictures of pages).
    if not found_any_text:
        raise ValueError(
            "No text found in this PDF. It might be a scanned document "
            "(pictures of pages), which this app can't read yet."
        )

    return pages


# This part only runs when you start this file directly:
#     python pdf_reader.py samples/sample.pdf
# It does NOT run when another file imports read_pdf.
if __name__ == "__main__":
    import sys

    # Use the file name typed after the command, or the sample PDF by default.
    if len(sys.argv) > 1:
        path = sys.argv[1]
    else:
        path = "samples/sample.pdf"

    try:
        pages = read_pdf(path)
        total_characters = 0
        for number in range(len(pages)):
            print("--- Page", number + 1, "---")
            print(pages[number])
            print()
            total_characters += len(pages[number])
        print("Pages:", len(pages))
        print("Characters:", total_characters)
    except ValueError as error:
        print("Error:", error)
