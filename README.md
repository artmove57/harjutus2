# Harjutus 2 - auto varuosade HTTP API

Flask API that loads `LE.txt` into memory once and serves spare parts as JSON.

## What is implemented

- Data is loaded from `LE.txt` at startup and kept in memory
- JSON response over HTTP
- Filtering by `name` and `sn`
- Path search endpoint (`/spare-parts/search/<term>`)
- Pagination with fixed 30 results per page
- Sorting by any field, including descending via `-`

## Requirements

- Python 3.10+
- pip

## Install

```bash
pip install -r requirements.txt
```

## Run

```bash
python app.py
```

Base URL:

```text
http://127.0.0.1:5000
```

## Endpoints

- `GET /spare-parts`
- `GET /api/spare-parts` (alias)
- `GET /spare-parts/search/<term>`
- `GET /health`

## Query examples

- `GET /spare-parts?page=2`
- `GET /spare-parts?name=BMW`
- `GET /spare-parts?sn=00002356517`
- `GET /spare-parts?sort=price`
- `GET /spare-parts?sort=-price`
- `GET /spare-parts/search/BMW?page=2`

Compatibility with old params is kept:

- `part_name` works like `name`
- `serial_number` works like `sn`

## Response shape

```json
{
  "meta": {
    "page": 1,
    "pageSize": 30,
    "totalItems": 108866,
    "totalPages": 3629,
    "sort": "-price",
    "filters": {
      "name": "BMW",
      "sn": null,
      "term": null
    },
    "dataset": {
      "rowsInMemory": 108866,
      "loadedAt": "2026-06-18T10:00:00Z",
      "source": "LE.txt"
    }
  },
  "data": []
}
```

## Structured row fields

Each row from LE.txt is transformed into a structured object:

- `sn` - serial number / product code (from column 1)
- `name` - part name (from column 2)
- `brand` - brand (from column 10)
- `price` - final price text (column 11, or column 9 if empty)
- `priceNumber` - numeric price for sorting
- `stock` - grouped values from columns 3-7
- `extra` - additional data from columns 8, 9 and 11
