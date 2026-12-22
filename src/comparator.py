from collections import defaultdict


def compare_sources(pdf_citations_with_pages, user_sources):
    """Compares the found citations with the user's source list, including page numbers."""
    pdf_pages_map = defaultdict(set)
    for citation, page in pdf_citations_with_pages:
        pdf_pages_map[citation].add(page)

    user_sources_set = set(user_sources)

    found_sources = []
    not_found_sources = []
    for user_source in user_sources_set:
        if user_source in pdf_pages_map:
            found_sources.append((user_source, sorted(pdf_pages_map[user_source])))
        else:
            not_found_sources.append(user_source)

    pdf_only_citations = [
        (citation, sorted(pages))
        for citation, pages in pdf_pages_map.items()
        if citation not in user_sources_set
    ]

    return found_sources, not_found_sources, pdf_only_citations
