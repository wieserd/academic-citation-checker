import json
import re
import unicodedata


def normalize_author(name):
    """Normalize an author last name for consistent comparison."""
    cleaned = name.strip().lower()
    cleaned = unicodedata.normalize('NFKD', cleaned)
    cleaned = ''.join(ch for ch in cleaned if not unicodedata.combining(ch))
    return cleaned


def parse_bibtex_content(content):
    """Parse author_year keys from BibTeX (.bib) text."""
    sources = set()
    entries = re.split(r'(?=@\w+\s*\{)', content)
    author_re = re.compile(r'author\s*=\s*[{"]([^}"]+)[}"]', re.IGNORECASE | re.DOTALL)
    year_re = re.compile(r'year\s*=\s*[{"]?\s*((?:19|20)\d{2}[a-z]?)\s*[}"]?', re.IGNORECASE)

    for entry in entries:
        author_match = author_re.search(entry)
        year_match = year_re.search(entry)
        if not (author_match and year_match):
            continue
        first_author_raw = author_match.group(1).split(' and ')[0].strip()
        if ',' in first_author_raw:
            last_name = first_author_raw.split(',')[0].strip()
        else:
            last_name = first_author_raw.split()[-1].strip()
        year = year_match.group(1).lower()
        sources.add(f"{normalize_author(last_name)}_{year}")
    return list(sources)


def parse_ris_content(content):
    """Parse author_year keys from RIS (.ris) text."""
    sources = set()
    entries = re.split(r'(?m)^ER\s*-\s*$', content)
    author_re = re.compile(r'(?m)^(?:AU|A1)\s*-\s*(.+)$')
    year_re = re.compile(r'(?m)^(?:PY|Y1)\s*-\s*((?:19|20)\d{2}[a-z]?)')

    for entry in entries:
        author_match = author_re.search(entry)
        year_match = year_re.search(entry)
        if not (author_match and year_match):
            continue
        first_author = author_match.group(1).strip()
        last_name = first_author.split(',')[0].strip() if ',' in first_author else first_author.split()[-1].strip()
        sources.add(f"{normalize_author(last_name)}_{year_match.group(1).lower()}")
    return list(sources)


def parse_csl_json_content(content):
    """Parse author_year keys from CSL-JSON (.json) text."""
    sources = set()
    data = json.loads(content)
    items = data if isinstance(data, list) else [data]
    for item in items:
        if not isinstance(item, dict):
            continue
        authors = item.get('author') or []
        if not authors or not isinstance(authors, list):
            continue
        first = authors[0]
        family = first.get('family') if isinstance(first, dict) else None
        if not family:
            continue
        issued = item.get('issued') or {}
        date_parts = issued.get('date-parts') if isinstance(issued, dict) else None
        if not date_parts or not date_parts[0]:
            continue
        year = str(date_parts[0][0]).lower()
        if re.match(r'^(?:19|20)\d{2}[a-z]?$', year):
            sources.add(f"{normalize_author(family)}_{year}")
    return list(sources)


def parse_source_list(source_file_path):
    """Parses the user-provided list of sources (.txt, .bib, .ris, or CSL .json)."""
    user_sources = set()
    # Supports Unicode letters, hyphens, apostrophes, and optional year suffixes (e.g. 2020a)
    pattern = re.compile(
        r"^\s*([A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ'\-]*(?:\s+[A-Za-zÀ-ÖØ-öø-ÿ]\.?)*)"
        r"(?:\s+et\s+al\.?)?[^\d]*((?:19|20)\d{2}[a-z]?)"
    )
    try:
        with open(source_file_path, 'r', encoding='utf-8') as f:
            lower_path = source_file_path.lower()
            if lower_path.endswith('.bib'):
                return parse_bibtex_content(f.read())
            if lower_path.endswith('.ris'):
                return parse_ris_content(f.read())
            if lower_path.endswith('.json'):
                return parse_csl_json_content(f.read())
            for line in f:
                match = pattern.search(line)
                if match:
                    author_part = match.group(1).split(',')[0].strip()
                    last_name = author_part.split()[0]
                    year = match.group(2).lower()
                    standardized_source = f"{normalize_author(last_name)}_{year}"
                    user_sources.add(standardized_source)

    except FileNotFoundError:
        print(f"Error: The source list file at {source_file_path} was not found.")
        return []
    except Exception as e:
        print(f"An error occurred while reading the source list: {e}")
        return []

    return list(user_sources)
