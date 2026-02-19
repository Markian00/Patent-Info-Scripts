#!/usr/bin/env python3
"""
get_inventors.py
~~~~~~~~~~~~~~~~
Retrieve inventor information for one or more US patents.

Patent numbers can be supplied directly on the command line or read from a
text file (one number per line).

Usage examples
--------------
  python get_inventors.py 11123456 10987654 --format json
  python get_inventors.py --file patents.txt --format list
  python get_inventors.py 7654321 --format table
"""

import re
import sys

import click

from utils.config import get_api_key
from utils.api_client import USPTOClient
from utils.output import print_json_output, print_list_output, print_table_output


# ── patent-number normalisation ─────────────────

_KIND_CODE_RE = re.compile(r"[-\s]?[A-Z]\d?$")


def normalize_patent_number(raw: str) -> str:
    """
    Strip common prefixes, kind-code suffixes, commas, and dashes so the
    user can paste numbers in any format:
      US11,123,456 B2  →  11123456
      US-7654321-B1    →  7654321
      10987654         →  10987654
    """
    s = raw.strip().upper()

    # Drop "US" country prefix
    if s.startswith("US"):
        s = s[2:]
    s = s.lstrip("- ")

    # Drop kind code (e.g. B2, A1)
    s = _KIND_CODE_RE.sub("", s)

    # Remove commas, spaces, hyphens
    s = s.replace(",", "").replace(" ", "").replace("-", "")

    return s


# ── CLI entry point ─────────────────────────────

@click.command(
    help="Fetch inventor information for US patents from the USPTO Open Data Portal."
)
@click.argument("patents", nargs=-1)
@click.option(
    "--file",
    "-f",
    "patent_file",
    type=click.Path(exists=True),
    help="Text file with patent numbers (one per line).",
)
@click.option(
    "--format",
    "-o",
    "output_format",
    type=click.Choice(["json", "list", "table"], case_sensitive=False),
    default="table",
    show_default=True,
    help=(
        "Output mode. "
        "'json' = patent→inventors mapping as JSON.  "
        "'list' = flat deduplicated inventor list (not linked to patents).  "
        "'table' = formatted table."
    ),
)
def main(patents, patent_file, output_format):
    """Look up inventor info for a list of US patents."""

    # 1. Collect patent numbers from both sources
    patent_numbers: list[str] = []

    for p in patents:
        patent_numbers.append(normalize_patent_number(p))

    if patent_file:
        with open(patent_file, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line and not line.startswith("#"):
                    patent_numbers.append(normalize_patent_number(line))

    if not patent_numbers:
        click.echo(
            "Error: supply patent numbers as arguments and/or via --file.",
            err=True,
        )
        sys.exit(1)

    # Deduplicate while preserving order
    seen: set[str] = set()
    unique: list[str] = []
    for n in patent_numbers:
        if n not in seen:
            seen.add(n)
            unique.append(n)
    patent_numbers = unique

    click.echo(
        f"Looking up {len(patent_numbers)} patent(s) …\n", err=True
    )

    # 2. Validate API key
    api_key = get_api_key("USPTO_API_KEY")
    if not api_key:
        click.echo(
            "Error: USPTO_API_KEY is not set.\n"
            "Copy .env.example → .env and paste your key.\n"
            "Request one at: https://data.uspto.gov/myodp",
            err=True,
        )
        sys.exit(1)

    # 3. Query the USPTO ODP API
    client = USPTOClient(api_key)
    results = client.get_inventors_for_patents(patent_numbers)

    if not results:
        click.echo("No patent data returned.", err=True)
        sys.exit(1)

    # 4. Print in the requested format
    if output_format == "json":
        print_json_output(results)
    elif output_format == "list":
        print_list_output(results)
    else:
        print_table_output(results)


if __name__ == "__main__":
    main()
