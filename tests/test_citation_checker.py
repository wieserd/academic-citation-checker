import os
import sys
import tempfile

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, "src")))

from comparator import compare_sources
from main import format_page_ranges
from pdf_processor import find_citations_in_text
from source_parser import parse_source_list


def test_format_page_ranges():
    assert format_page_ranges([]) == []
    assert format_page_ranges([5]) == ["page 5"]
    assert format_page_ranges([10, 11]) == ["pages 10, 11"]
    assert format_page_ranges([10, 11, 12]) == ["pages 10-12"]
    assert format_page_ranges([1, 2, 3, 5, 7, 8, 10, 11, 12, 13]) == [
        "pages 1-3",
        "page 5",
        "pages 7, 8",
        "pages 10-13",
    ]


def test_find_citations_author_year_and_unicode():
    pages = [
        "According to Müller (2020a) and O'Brien & Smith (2019, p. 12), this works.",
        "See also Chapter 2021 and Copyright 2024 and Smith-Jones et al. (2022).",
        "Line break test: Por-\nter (2001) and IEEE [1], [2, 3], [4]–[6].",
    ]
    author_year, ieee = find_citations_in_text(pages)
    author_year_set = set(author_year)

    assert ("muller_2020a", 1) in author_year_set
    assert ("o'brien_2019", 1) in author_year_set
    assert ("smith-jones_2022", 2) in author_year_set
    assert ("porter_2001", 3) in author_year_set
    assert ("chapter_2021", 2) not in author_year_set
    assert ("copyright_2024", 2) not in author_year_set

    ieee_texts = {item[0] for item in ieee}
    assert "[1]" in ieee_texts
    assert "[2, 3]" in ieee_texts
    assert "[4]–[6]" in ieee_texts


def test_parse_source_list_and_missing_file():
    assert parse_source_list("/nonexistent/path/sources.txt") == []

    with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False) as tmp:
        tmp.write("Müller, A. (2020a). Some title.\n")
        tmp.write("O'Brien, B., & Smith, C. (2019). Another title.\n")
        tmp.write("Smith-Jones, D. et al. (2022). Third title.\n")
        tmp_path = tmp.name

    try:
        parsed = set(parse_source_list(tmp_path))
        assert parsed == {"muller_2020a", "o'brien_2019", "smith-jones_2022"}
    finally:
        os.unlink(tmp_path)


def test_compare_sources():
    pdf_cits = [("muller_2020a", 1), ("muller_2020a", 3), ("doe_2018", 2)]
    user_sources = ["muller_2020a", "porter_2001"]
    found, not_found, pdf_only = compare_sources(pdf_cits, user_sources)

    assert found == [("muller_2020a", [1, 3])]
    assert not_found == ["porter_2001"]
    assert pdf_only == [("doe_2018", [2])]


def test_multi_citation_semicolons():
    pages = ["Prior work (Smith, 2020; Jones, 2021a) supports this."]
    author_year, _ = find_citations_in_text(pages)
    assert ("smith_2020", 1) in set(author_year)
    assert ("jones_2021a", 1) in set(author_year)


def test_parse_bibtex_file():
    bib_content = """
    @article{muller2020,
      author = {M{\\"u}ller, Anna and Doe, John},
      title = {Example},
      year = {2020a}
    }
    @book{porter2001,
      author = "Michael Porter",
      year = "2001"
    }
    """
    with tempfile.NamedTemporaryFile("w", suffix=".bib", encoding="utf-8", delete=False) as tmp:
        tmp.write(bib_content.replace('{\\"u}', 'ü'))
        tmp_path = tmp.name

    try:
        parsed = set(parse_source_list(tmp_path))
        assert parsed == {"muller_2020a", "porter_2001"}
    finally:
        os.unlink(tmp_path)


def test_parse_ris_and_csl_json():
    ris_content = "TY  - JOUR\nAU  - Müller, Anna\nPY  - 2020\nER  -\n"
    with tempfile.NamedTemporaryFile("w", suffix=".ris", encoding="utf-8", delete=False) as tmp:
        tmp.write(ris_content)
        ris_path = tmp.name

    json_content = '[{"author": [{"family": "Porter", "given": "Michael"}], "issued": {"date-parts": [[2001]]}}]'
    with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8", delete=False) as tmp:
        tmp.write(json_content)
        json_path = tmp.name

    try:
        assert set(parse_source_list(ris_path)) == {"muller_2020"}
        assert set(parse_source_list(json_path)) == {"porter_2001"}
    finally:
        os.unlink(ris_path)
        os.unlink(json_path)


def test_exclude_references_section():
    pages = [
        "Body cites Smith (2020).",
        "References\nJones (2019). Some book.",
    ]
    without_refs, _ = find_citations_in_text(pages, exclude_references=True)
    with_refs, _ = find_citations_in_text(pages, exclude_references=False)
    assert ("smith_2020", 1) in set(without_refs)
    assert ("jones_2019", 2) not in set(without_refs)
    assert ("jones_2019", 2) in set(with_refs)
