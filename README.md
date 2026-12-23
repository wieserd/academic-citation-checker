![PDF Citation Checker](assets/terminal-header.png)

# PDF Citation Checker

A command-line application designed to help academic researchers and writers compare citations found within a PDF document against a personal list of sources.

## Features

* **Flexible In-Text Citation Extraction:** Scans PDFs for author-year citations (including Unicode/accented names, hyphens, apostrophes, `et al.`, year suffixes like `2020a`, `Author & Coauthor`, page numbers, semicolon-separated multi-citations, and hyphenated line breaks) as well as IEEE-style numerical citations (`[1]`, `[2, 3]`, `[4]–[6]`).
* **Multiple Bibliography Formats:** Supports `.txt`, `.bib` (BibTeX), `.ris` (RIS), and `.json` (CSL-JSON) source lists.
* **Noise Reduction:** Filters common capitalized non-author words (`Chapter`, `Copyright`, `Figure`, month names, etc.) and optionally excludes References/Bibliography sections (`--exclude-references`).
* **Multiple Output Formats:** Exports categorized results as `txt` (default), `json`, or `csv`.
* **Categorized Output:** Reports:
  * Citations found in both the PDF and your source list.
  * Sources from your list that are *not* found in the PDF.
  * Citations found in the PDF that are *not* in your source list.
  * Citation-free pages (grouped into consecutive ranges, e.g., `pages 10-12`).
  * IEEE-style numerical citations grouped by page number.

## How It Works

The application extracts text from the PDF (via `pypdf`, falling back to `PyPDF2` if needed) and parses your bibliography file, normalizing citations to an ASCII `lastname_year` format (e.g., `muller_2020a`, `porter_2001`) for fast, consistent comparison.

## Project Structure

```
academic-citation-checker/
├── assets/
│   └── header.jpg
├── src/
│   ├── main.py
│   ├── pdf_processor.py
│   ├── source_parser.py
│   ├── comparator.py
│   └── requirements.txt
├── tests/
│   └── test_citation_checker.py
├── data/
│   ├── paths.txt
│   └── result.txt
├── pyproject.toml
├── LICENSE
└── README.md
```

## Installation

1. **Install dependencies from the project root:**
   ```bash
   pip install -r src/requirements.txt
   ```
   Or install with dev/test dependencies:
   ```bash
   pip install -e ".[dev]"
   ```

## Usage

1. **Run interactively:**
   ```bash
   python src/main.py
   ```
2. **Run with CLI flags:**
   ```bash
   python src/main.py \
     --pdf path/to/paper.pdf \
     --sources path/to/refs.bib \
     --format json \
     --output data/result.json \
     --exclude-references \
     --non-interactive
   ```

### CLI Options

| Flag | Description |
| :--- | :--- |
| `--pdf` | Path to the PDF file. |
| `--sources` | Path to the source list file (`.txt`, `.bib`, `.ris`, or `.json`). |
| `--output` | Path to the output report file (defaults to `data/result.<format>`). |
| `--format` | Output format: `txt` (default), `json`, or `csv`. |
| `--exclude-references` | Stop scanning once a `References` / `Bibliography` heading is reached. |
| `--non-interactive` | Exit with an error instead of prompting for missing paths. |

## Output Explanation

The application prints a summary to the console and saves the report to `data/result.<format>` (or `--output`):

* **--- Citations exist in both (X found) ---** — Sources present in both your bibliography and the PDF, sorted by first page number.
* **--- List only (Y found) ---** — Sources in your bibliography not found in the PDF, sorted alphabetically.
* **--- PDF only (Z found) ---** — Citations found in the PDF with no matching entry in your bibliography, sorted by first page number.
* **--- Citation-Free Pages (A groups) ---** — Pages where no author-year or IEEE-style citations were found (3+ consecutive pages are grouped as ranges, e.g., `pages 10-12`).
* **--- IEEE-style Citations Found (B found) ---** — Numerical citations grouped by page number.

## Testing

```bash
pytest
```
