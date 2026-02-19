"""
Output formatters shared across all CLI scripts.

Three modes:
  json  – structured JSON printed to stdout
  list  – human-readable flat list (no patent↔inventor linking)
  table – pretty Rich table in the terminal

All formatters expect the dict returned by USPTOClient.get_inventors_for_patents,
which maps  patent_number → ODP record  (each record contains
``applicationMetaData.inventorBag``).
"""

import json

from rich.console import Console
from rich.table import Table

console = Console()


# ── helpers ─────────────────────────────────────

def _extract_inventors(record: dict) -> list[dict]:
    """Pull the inventor list from an ODP patent record."""
    meta = record.get("applicationMetaData", {})
    raw = meta.get("inventorBag", [])
    if not raw:
        return []

    inventors = []
    for inv in raw:
        # Prefer the residence address; fall back to postal
        city = state = country = ""
        for addr in inv.get("correspondenceAddressBag", []):
            cat = addr.get("postalAddressCategory", "").lower()
            city = addr.get("cityName", "")
            state = addr.get("geographicRegionName", "")
            country = addr.get("countryName", "")
            if cat == "residence":
                break  # preferred — stop looking

        inventors.append(
            {
                "first_name": inv.get("firstName", ""),
                "middle_name": inv.get("middleName", ""),
                "last_name": inv.get("lastName", ""),
                "full_name": inv.get("inventorNameText", ""),
                "city": city,
                "state": state,
                "country_code": inv.get("countryCode", ""),
                "country": country,
            }
        )
    return inventors


def _get_title(record: dict) -> str:
    return record.get("applicationMetaData", {}).get("inventionTitle", "")


def _display_name(inv: dict) -> str:
    return inv["full_name"] or f"{inv['first_name']} {inv['last_name']}".strip()


def _location(inv: dict) -> str:
    parts = [inv["city"], inv["state"], inv["country"]]
    return ", ".join(p for p in parts if p)


# ── JSON output ─────────────────────────────────

def print_json_output(results: dict) -> None:
    """
    Print a JSON object mapping each patent number to its title and
    inventor list.
    """
    output = {}
    for patent_num, record in results.items():
        output[patent_num] = {
            "title": _get_title(record),
            "inventors": _extract_inventors(record),
        }
    console.print_json(json.dumps(output, indent=2))


# ── Human-readable list ────────────────────────

def print_list_output(results: dict) -> None:
    """
    Print a flat, deduplicated list of every inventor across all queried
    patents.  Inventor info is NOT linked back to any single patent.
    """
    seen: set[str] = set()
    inventors: list[dict] = []

    for record in results.values():
        for inv in _extract_inventors(record):
            key = _display_name(inv).lower()
            if key not in seen:
                seen.add(key)
                inventors.append(inv)

    inventors.sort(key=lambda x: (x["last_name"].lower(), x["first_name"].lower()))

    if not inventors:
        console.print("[yellow]No inventors found.[/yellow]")
        return

    console.print(f"\n[bold]Inventors ({len(inventors)} unique):[/bold]\n")
    for i, inv in enumerate(inventors, 1):
        console.print(f"  {i}. [bold]{_display_name(inv)}[/bold]")
        loc = _location(inv)
        if loc:
            console.print(f"     {loc}")
    console.print()


# ── Rich table ──────────────────────────────────

def print_table_output(results: dict) -> None:
    """
    Print a Rich table showing patent → inventor relationships.
    """
    table = Table(title="Patent Inventors", show_lines=False, pad_edge=True)
    table.add_column("Patent #", style="cyan", no_wrap=True)
    table.add_column("Title", style="white", max_width=44)
    table.add_column("Inventor", style="green")
    table.add_column("City")
    table.add_column("State")
    table.add_column("Country")

    for patent_num, record in results.items():
        title = _get_title(record)
        inventors = _extract_inventors(record)

        if not inventors:
            table.add_row(patent_num, title, "—", "—", "—", "—")
        else:
            for idx, inv in enumerate(inventors):
                table.add_row(
                    patent_num if idx == 0 else "",
                    title if idx == 0 else "",
                    _display_name(inv),
                    inv["city"],
                    inv["state"],
                    inv["country"],
                )
        table.add_section()

    console.print()
    console.print(table)
    console.print()
