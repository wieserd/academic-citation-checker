import re
try:
    import pypdf as _pdf_lib
except ImportError:
    import PyPDF2 as _pdf_lib
from source_parser import normalize_author

NON_AUTHOR_WORDS = {
    'january', 'february', 'march', 'april', 'may', 'june',
    'july', 'august', 'september', 'october', 'november', 'december',
    'chapter', 'section', 'figure', 'table', 'appendix', 'copyright',
    'page', 'pages', 'volume', 'issue', 'edition', 'part', 'report',
    'jan', 'feb', 'mar', 'apr', 'jun', 'jul', 'aug', 'sep', 'sept',
    'oct', 'nov', 'dec',
}


def extract_text_from_pdf(pdf_path):
    """Extracts text from a PDF file, returning a list of page texts."""
    pages_text = []
    try:
        with open(pdf_path, 'rb') as pdf_file:
            pdf_reader = _pdf_lib.PdfReader(pdf_file)
            for page in pdf_reader.pages:
                pages_text.append(page.extract_text() or "")
    except FileNotFoundError:
        print(f"Error: The file at {pdf_path} was not found.")
        return None
    except Exception as e:
        print(f"An error occurred while reading the PDF: {e}")
        return None
    return pages_text


def _normalize_line_breaks(text):
    """Rejoin words hyphenated across line breaks."""
    return re.sub(r'-\s*\n\s*', '', text)


def _is_references_heading(text):
    """Return True if a page appears to begin a References/Bibliography section."""
    return bool(re.search(r'(?im)^\s*(?:references|bibliography|works cited|literature cited)\s*$', text))


def find_citations_in_text(pages_text, exclude_references=False):
    """Finds citations in the extracted text, including page numbers."""
    author_token = r"[A-ZÀ-ÖØ-Þ][a-zA-ZÀ-ÖØ-öø-ÿ'\-]+"
    author_year_regex = re.compile(rf'''
        (?P<author>{author_token}(?:\s+(?:&|and)\s+{author_token})?) # Author or "Author & Coauthor"
        (?:\s+et\s+al\.?)?                                           # Optional "et al."
        (?:
            \s*\(                                                    # Parenthesized year
            (?P<year_in_paren>(?:19|20)\d{{2}}[a-z]?)                # Year (optional a/b suffix)
            (?:,\s*(?:p\.?|pp\.?)\s*\d+(?:[-–]\d+)?)?                # Optional page numbers
            \)
        |
            (?:,\s*|\s+)                                             # Comma or space separated year
            (?P<year_no_paren>(?:19|20)\d{{2}}[a-z]?)                # Year without parentheses
            (?:,\s*(?:p\.?|pp\.?)\s*\d+(?:[-–]\d+)?)?                # Optional page numbers
        )
    ''', re.VERBOSE)

    # Regex for semicolon-separated multi-citations in parentheses: (Smith, 2020; Jones, 2021a)
    multi_cite_regex = re.compile(r'\(([^()]*;[^()]*)\)')

    # Regex for IEEE-style numerical citations: [1], [2, 3], [4-6], [1]–[3]
    ieee_regex = re.compile(
        r'\[\s*\d+(?:\s*[-–]\s*\d+)?(?:\s*,\s*\d+(?:\s*[-–]\s*\d+)?)*\s*\]'
        r'(?:\s*[-–]\s*\[\s*\d+\s*\])?'
    )

    found_author_year_citations = set()
    found_ieee_citations = set()

    for page_num, page_text in enumerate(pages_text, 1):
        if exclude_references and _is_references_heading(page_text):
            break
        cleaned_text = _normalize_line_breaks(page_text)

        # Find author-year citations
        for match in author_year_regex.finditer(cleaned_text):
            raw_author = match.group('author')
            year = match.group('year_in_paren') or match.group('year_no_paren')
            if raw_author and year:
                first_author = re.split(r'\s+(?:&|and)\s+', raw_author)[0].strip()
                norm_author = normalize_author(first_author)
                if norm_author in NON_AUTHOR_WORDS:
                    continue
                standardized_citation = f"{norm_author}_{year.lower()}"
                found_author_year_citations.add((standardized_citation, page_num))

        # Find multi-citations separated by semicolons inside parentheses
        for group_match in multi_cite_regex.finditer(cleaned_text):
            for part in group_match.group(1).split(';'):
                for match in author_year_regex.finditer(part.strip()):
                    raw_author = match.group('author')
                    year = match.group('year_in_paren') or match.group('year_no_paren')
                    if raw_author and year:
                        first_author = re.split(r'\s+(?:&|and)\s+', raw_author)[0].strip()
                        norm_author = normalize_author(first_author)
                        if norm_author in NON_AUTHOR_WORDS:
                            continue
                        found_author_year_citations.add((f"{norm_author}_{year.lower()}", page_num))

        # Find IEEE-style citations
        for match in ieee_regex.finditer(cleaned_text):
            ieee_citation_text = match.group(0)
            found_ieee_citations.add((ieee_citation_text, page_num))

    return list(found_author_year_citations), list(found_ieee_citations)
