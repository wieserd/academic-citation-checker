import argparse
import csv
import json
import os
from pdf_processor import extract_text_from_pdf, find_citations_in_text
from source_parser import parse_source_list
from comparator import compare_sources

def format_page_ranges(pages):
    """Group consecutive page numbers into human-readable ranges."""
    if not pages:
        return []
    sorted_pages = sorted(set(pages))
    groups = []
    start = sorted_pages[0]
    end = sorted_pages[0]

    def _flush(s, e):
        if e - s >= 2:
            groups.append(f"pages {s}-{e}")
        elif s == e:
            groups.append(f"page {s}")
        else:
            groups.append(f"pages {s}, {e}")

    for page in sorted_pages[1:]:
        if page == end + 1:
            end = page
        else:
            _flush(start, end)
            start = page
            end = page
    _flush(start, end)
    return groups


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Compare citations in a PDF against a bibliography file.")
    parser.add_argument("--pdf", help="Path to the PDF file.")
    parser.add_argument("--sources", help="Path to the source list file (.txt, .bib, .ris, or .json).")
    parser.add_argument("--output", help="Path to the output report file.")
    parser.add_argument("--format", choices=["txt", "json", "csv"], default="txt", help="Output format (default: txt).")
    parser.add_argument("--exclude-references", action="store_true", help="Stop scanning once a References/Bibliography page heading is reached.")
    parser.add_argument("--non-interactive", action="store_true", help="Fail instead of prompting for missing paths.")
    return parser.parse_args(argv)


def main(argv=None):
    """Main function to run the application."""
    args = parse_args(argv)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.abspath(os.path.join(script_dir, os.pardir))
    paths_file = os.path.join(project_root, "data", "paths.txt")

    # Ensure the data directory exists
    data_dir = os.path.dirname(paths_file)
    os.makedirs(data_dir, exist_ok=True)
    pdf_path = args.pdf
    source_file_path = args.sources

    # Try to read paths from file if not passed via CLI
    if pdf_path is None or source_file_path is None:
        try:
            with open(paths_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                if len(lines) >= 2:
                    pdf_path = pdf_path or lines[0].strip()
                    source_file_path = source_file_path or lines[1].strip()
                    print(f"Using paths from {paths_file}:")
                    print(f"  PDF Path: {pdf_path}")
                    print(f"  Source List Path: {source_file_path}")
                else:
                    print(f"{paths_file} found but does not contain both paths.")
        except FileNotFoundError:
            if not args.non_interactive:
                print(f"{paths_file} not found. Prompting user for paths.")
        except Exception as e:
            print(f"An error occurred while reading {paths_file}: {e}.")

    # If paths still missing, prompt user or exit in non-interactive mode
    if pdf_path is None or source_file_path is None:
        if args.non_interactive:
            print("Error: --pdf and --sources are required in --non-interactive mode.")
            return
        pdf_path = pdf_path or input("Enter the absolute path to your PDF file: ")
        source_file_path = source_file_path or input("Enter the absolute path to your source list file: ")

        # Save paths to file for future use
        try:
            with open(paths_file, 'w', encoding='utf-8') as f:
                f.write(f"{pdf_path}\n")
                f.write(f"{source_file_path}\n")
            print(f"Paths saved to {paths_file} for future use.")
        except Exception as e:
            print(f"Error saving paths to {paths_file}: {e}")

    pdf_text_pages = extract_text_from_pdf(pdf_path)
    if pdf_text_pages is None:
        return # Exit if PDF text extraction failed

    pdf_citations, ieee_citations = find_citations_in_text(
        pdf_text_pages,
        exclude_references=args.exclude_references,
    )
    user_sources = parse_source_list(source_file_path)
    found_sources, not_found_sources, pdf_only_citations = compare_sources(pdf_citations, user_sources)

    # Get all page numbers from the PDF
    all_pages = set(range(1, len(pdf_text_pages) + 1))

    # Get all pages where citations were found (from both author-year and IEEE)
    cited_pages = set()
    for _, page_num in pdf_citations:
        cited_pages.add(page_num)
    for _, page_num in ieee_citations:
        cited_pages.add(page_num)

    # Determine pages without citations and group consecutive pages
    uncited_pages = sorted(list(all_pages - cited_pages))
    grouped_uncited_pages = format_page_ranges(uncited_pages)

    # Sort the lists for consistent output
    found_sources.sort(key=lambda x: x[1][0] if x[1] else float('inf')) # Sort by first page number
    not_found_sources.sort() # Sort by citation string
    pdf_only_citations.sort(key=lambda x: x[1][0] if x[1] else float('inf')) # Sort by first page number

    # Sort IEEE citations by page number
    ieee_citations.sort(key=lambda x: x[1])

    output_content = []

    output_content.append("\n--- Results ---")

    output_content.append(f"\n--- Citations exist in both ({len(found_sources)} found) ---")
    output_content.append("These are the entries from your provided source list for which a corresponding citation (based on author's last name and year) was found within the PDF document.")
    if found_sources:
        for source, pages in found_sources:
            output_content.append(f"- [pages {', '.join(map(str, pages))}] {source}")
    else:
        output_content.append("No entry")

    output_content.append(f"\n--- List only ({len(not_found_sources)} found) ---")
    output_content.append("These are the entries from your provided source list for which no corresponding citation (based on author's last name and year) was found within the PDF document.")
    if not_found_sources:
        for source in not_found_sources:
            output_content.append(f"- {source}")
    else:
        output_content.append("No entry")

    output_content.append("\n")
    output_content.append(f"--- PDF only ({len(pdf_only_citations)} found) ---")
    output_content.append("These are citations found in the PDF document that do not have a corresponding entry in your provided source list.")
    if pdf_only_citations:
        for citation, pages in pdf_only_citations:
            output_content.append(f"- [pages {', '.join(map(str, pages))}] {citation}")
    else:
        output_content.append("No entry")

    output_content.append(f"\n--- Citation-Free Pages ({len(grouped_uncited_pages)} groups) ---")
    output_content.append("These are pages in the PDF where no citations were found.")
    if grouped_uncited_pages:
        for page_group in grouped_uncited_pages:
            output_content.append(f"- {page_group}")
    else:
        output_content.append("No entry")

    output_content.append(f"\n--- IEEE-style Citations Found ({len(ieee_citations)} found) ---")
    output_content.append("These are numerical citations found in the PDF, typically used in IEEE style.")
    if ieee_citations:
        # Group IEEE citations by page for cleaner output
        ieee_citations_by_page = {}
        for citation_text, page_num in ieee_citations:
            if page_num not in ieee_citations_by_page:
                ieee_citations_by_page[page_num] = []
            ieee_citations_by_page[page_num].append(citation_text)

        for page_num in sorted(ieee_citations_by_page.keys()):
            citations_on_page = ', '.join(sorted(list(set(ieee_citations_by_page[page_num]))))
            output_content.append(f"- [page {page_num}] {citations_on_page}")
    else:
        output_content.append("No entry")

    # Write output to file
    default_ext = args.format
    result_file_path = args.output or os.path.join(project_root, "data", f"result.{default_ext}")
    try:
        os.makedirs(os.path.dirname(os.path.abspath(result_file_path)), exist_ok=True)
        if args.format == "json":
            payload = {
                "both": [{"citation": s, "pages": p} for s, p in found_sources],
                "list_only": not_found_sources,
                "pdf_only": [{"citation": c, "pages": p} for c, p in pdf_only_citations],
                "citation_free_pages": grouped_uncited_pages,
                "ieee_citations": [{"citation": c, "page": p} for c, p in ieee_citations],
            }
            with open(result_file_path, 'w', encoding='utf-8') as f:
                json.dump(payload, f, indent=2, ensure_ascii=False)
        elif args.format == "csv":
            with open(result_file_path, 'w', encoding='utf-8', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(["category", "citation", "pages"])
                for s, p in found_sources:
                    writer.writerow(["both", s, ",".join(map(str, p))])
                for s in not_found_sources:
                    writer.writerow(["list_only", s, ""])
                for c, p in pdf_only_citations:
                    writer.writerow(["pdf_only", c, ",".join(map(str, p))])
        else:
            with open(result_file_path, 'w', encoding='utf-8') as f:
                f.write("\n".join(output_content))
        print(f"\nResults saved to {result_file_path}")
    except Exception as e:
        print(f"Error saving results to {result_file_path}: {e}")

    # Also print to console for immediate feedback
    print("\n".join(output_content))

if __name__ == "__main__":
    main()