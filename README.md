# Patent-Info-Scripts

A collection of Python command-line tools for extracting patent and inventor information from the USPTO Open Data Portal (ODP) API.

---

## Features
- Query inventor information for one or more US patents by patent number
- Input patent numbers via command line or from a text file
- Output inventor data in three formats:
  - `table`: Rich-formatted table (default)
  - `json`: JSON mapping patent numbers to inventor lists
  - `list`: Flat, deduplicated inventor list (not linked to patents)
- Handles USPTO ODP API authentication, batching, and rate limits
- Fully open source, no external dependencies beyond standard Python packages and a few well-known libraries

---

## Quick Start

### 1. Clone and set up
```sh
git clone <your-repo-url>
cd Patent-Info-Scripts
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

### 2. Get your USPTO ODP API key
- Register at https://data.uspto.gov/myodp (requires USPTO.gov account and ID.me verification)
- Copy your API key into a `.env` file in the project root:
  ```
  USPTO_API_KEY=your_api_key_here
  ```

### 3. Run the script

#### Command-line arguments
- Directly:
  ```sh
  python get_inventors.py 12000000 11466319
  ```
- From a file:
  ```sh
  python get_inventors.py --file patents.txt
  ```
- Both:
  ```sh
  python get_inventors.py 12000000 --file more.txt
  ```

#### Output formats
- Table (default):
  ```sh
  python get_inventors.py 12000000 --format table
  ```
- JSON:
  ```sh
  python get_inventors.py 12000000 --format json
  ```
- List:
  ```sh
  python get_inventors.py 12000000 --format list
  ```

---

## How it works

- Uses the USPTO ODP API endpoint: `POST https://api.uspto.gov/api/v1/patent/applications/search`
- Batches patent numbers for efficient querying
- Extracts inventor data from the `applicationMetaData.inventorBag` field
- Handles rate limits and retries automatically
- Outputs to terminal in your chosen format

---

## File structure

```
Patent-Info-Scripts/
├── .env.example         # Template for your API key
├── .env                 # Your actual API key (not committed)
├── requirements.txt     # Python dependencies
├── get_inventors.py     # Main CLI script
└── utils/
    ├── __init__.py
    ├── api_client.py    # Handles ODP API requests
    ├── config.py        # Loads .env
    └── output.py        # Output formatting (table, json, list)
```

---

## API details
- **Endpoint:** `POST https://api.uspto.gov/api/v1/patent/applications/search`
- **Auth:** `X-API-KEY` header (see `.env`)
- **Inventor fields:** Extracted from `applicationMetaData.inventorBag` (see [ODP schema](https://data.uspto.gov/documents/documents/patent-data-schema.json))
- **Rate limits:** 4–15 requests/sec, 1 concurrent request per key

---

## Example output

### Table
```
python get_inventors.py 12000000 --format table

┏━━━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━┓
┃ Patent # ┃ Title       ┃ Inventor    ┃ City        ┃ State      ┃ Country    ┃
┡━━━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━┩
│ 12000000 │ LABELED     │ Lubomir     │ Redwood     │ CALIFORNIA │ UNITED     │
│          │ NUCLEOTIDE  │ SEBO        │ City        │            │ STATES     │
│ ...      │ ...         │ ...         │ ...         │ ...        │ ...        │
└──────────┴─────────────┴─────────────┴─────────────┴────────────┴────────────┘
```

### JSON
```
python get_inventors.py 12000000 --format json

{
  "12000000": {
    "title": "LABELED NUCLEOTIDE ANALOGS, ...",
    "inventors": [
      { "first_name": "Lubomir", "last_name": "SEBO", ... },
      ...
    ]
  }
}
```

### List
```
python get_inventors.py 12000000 --format list

Inventors (7 unique):
  1. Louis BROGLEY
     Santa Cruz, CALIFORNIA, UNITED STATES
  2. Andrei FEDOROV
     San Bruno, CALIFORNIA, UNITED STATES
  ...
```

---

## Troubleshooting
- If you see `Error: USPTO_API_KEY is not set`, copy `.env.example` to `.env` and paste your key.
- If you get rate-limited, the script will retry automatically (with exponential backoff).
- If a patent number returns no data, check that it is a valid, granted US patent.

---

## License
MIT

---

## Credits
- Built with [requests](https://docs.python-requests.org/), [click](https://click.palletsprojects.com/), [rich](https://rich.readthedocs.io/), [tenacity](https://tenacity.readthedocs.io/), and [python-dotenv](https://saurabh-kumar.com/python-dotenv/)
- Patent data from the [USPTO Open Data Portal](https://data.uspto.gov/)
