"""
pdf_splitter.py
───────────────
A command-line tool for splitting a large PDF textbook into
named fragments based on user-specified page ranges.

Usage:
    python pdf_splitter.py

Requirements:
    pip install pypdf
"""

import os
import sys

try:
    from pypdf import PdfReader, PdfWriter
except ImportError:
    print("pypdf is not installed.")
    print("    Run:  pip install pypdf")
    sys.exit(1)


# ──────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────

def banner():
    print("\n" + "═" * 55)
    print("PDF Textbook Splitter")
    print("═" * 55 + "\n")


def get_pdf_path() -> str:
    """Ask the user for a valid PDF file path."""
    while True:
        path = input("Enter path to the PDF file: ").strip().strip('"').strip("'")
        if not path:
            print("Please enter a file path.\n")
            continue
        if not os.path.isfile(path):
            print(f"File not found: {path}\n")
            continue
        if not path.lower().endswith(".pdf"):
            print("File does not appear to be a PDF.\n")
            continue
        return path


def get_output_folder() -> str:
    """Ask the user for an output folder name and create it."""
    while True:
        folder = input("Enter output folder name: ").strip()
        if not folder:
            print("Folder name cannot be empty.\n")
            continue
        # Sanitize: replace spaces with underscores, strip bad chars
        folder = folder.replace(" ", "_")
        folder = "".join(c for c in folder if c.isalnum() or c in ("_", "-", "."))
        if not folder:
            print("Folder name contains only invalid characters.\n")
            continue
        os.makedirs(folder, exist_ok=True)
        print(f"Output folder: '{folder}'\n")
        return folder


def parse_page_input(raw: str, total_pages: int) -> list[int] | None:
    """
    Parse a page-range string like '1-10, 20, 35-50' into a sorted
    list of 1-based page numbers. Returns None on parse error.
    """
    pages = set()
    parts = raw.replace(";", ",").split(",")
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            bounds = part.split("-")
            if len(bounds) != 2:
                print(f"Bad range: '{part}'")
                return None
            try:
                start, end = int(bounds[0].strip()), int(bounds[1].strip())
            except ValueError:
                print(f"Non-numeric range: '{part}'")
                return None
            if start < 1 or end > total_pages or start > end:
                print(f"Range {start}-{end} is out of bounds "
                      f"(PDF has {total_pages} pages).")
                return None
            pages.update(range(start, end + 1))
        else:
            try:
                p = int(part)
            except ValueError:
                print(f"Invalid page number: '{part}'")
                return None
            if p < 1 or p > total_pages:
                print(f"Page {p} is out of bounds "
                      f"(PDF has {total_pages} pages).")
                return None
            pages.add(p)
    if not pages:
        print(" No pages parsed.")
        return None
    return sorted(pages)


def get_fragment_name(index: int, existing: set) -> str:
    """Ask the user for a unique name for a fragment."""
    while True:
        name = input(f"  Name for fragment {index}: ").strip()
        if not name:
            print("Name cannot be empty.")
            continue
        # Make filename-safe
        safe = name.replace(" ", "_")
        safe = "".join(c for c in safe if c.isalnum() or c in ("_", "-", "."))
        if not safe:
            print("Name contains only invalid characters.")
            continue
        if safe in existing:
            print(f"'{safe}' already used. Choose another name.")
            continue
        existing.add(safe)
        return safe


def extract_fragment(
    reader: PdfReader,
    pages: list[int],
    output_path: str,
) -> None:
    """Write selected pages (1-based) from reader to output_path."""
    writer = PdfWriter()
    for p in pages:
        writer.add_page(reader.pages[p - 1])   # pypdf uses 0-based index
    with open(output_path, "wb") as f:
        writer.write(f)


# ──────────────────────────────────────────────
# Main flow
# ──────────────────────────────────────────────

def main():
    banner()

    # 1. Load the PDF
    pdf_path = get_pdf_path()
    reader = PdfReader(pdf_path)
    total = len(reader.pages)
    print(f"\nLoaded '{os.path.basename(pdf_path)}' — {total} pages total.\n")

    # 2. Choose output folder
    output_folder = get_output_folder()

    # 3. Collect fragments
    fragments: list[tuple[str, list[int]]] = []   # (name, [page numbers])
    used_names: set[str] = set()

    print("─" * 55)
    print("  Define page fragments to extract.")
    print("  Page format examples:  5-20  |  1,3,7  |  10-15,20,22-25")
    print("  Type 'done' when finished adding fragments.")
    print("─" * 55 + "\n")

    fragment_index = 1
    while True:
        raw = input(f"Fragment {fragment_index} — pages (or 'done'): ").strip()
        if raw.lower() in ("done", "d", "exit", "quit", ""):
            if not fragments:
                print("No fragments defined yet. Add at least one.\n")
                continue
            break

        pages = parse_page_input(raw, total)
        if pages is None:
            print()
            continue

        name = get_fragment_name(fragment_index, used_names)
        fragments.append((name, pages))
        print(f"Fragment '{name}': {len(pages)} page(s) queued.\n")
        fragment_index += 1

    # 4. Extract all fragments
    print("\n" + "─" * 55)
    print(f" Extracting {len(fragments)} fragment(s) …\n")

    for name, pages in fragments:
        filename = f"{name}.pdf"
        out_path = os.path.join(output_folder, filename)
        extract_fragment(reader, pages, out_path)
        print(f"'{filename}'  ({len(pages)} page(s))  →  {out_path}")

    # 5. Summary
    print("\n" + "═" * 55)
    print(f"Done!  {len(fragments)} fragment(s) saved to '{output_folder}/'")
    print("═" * 55 + "\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n  Interrupted by user. Goodbye!\n")
        sys.exit(0)