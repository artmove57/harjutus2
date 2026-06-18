import csv
import math
import os

from flask import Flask, jsonify, request


DATA_FILE = os.environ.get("DATA_FILE", "LE.txt")
PAGE_SIZE = 30
HOST = "127.0.0.1"
PORT = 5000

app = Flask(__name__)


def to_number(value):
    """Convert text like '90,833' into float for numeric sorting."""
    text = str(value or "").strip().replace(" ", "").replace(",", ".")
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def map_row_to_part(row):
    """Transform one LE.txt row into a structured spare-part object."""
    while len(row) < 11:
        row.append("")

    base_price = row[10] if row[10] else row[8]

    return {
        "sn": row[0],
        "name": row[1],
        "brand": row[9],
        "price": base_price,
        "priceNumber": to_number(base_price),
        "stock": {
            "col3": row[2],
            "col4": row[3],
            "col5": row[4],
            "col6": row[5],
            "col7": row[6],
        },
        "extra": {
            "comment": row[7],
            "altPrice": row[8],
            "rawPrice": row[10],
        },
    }


def load_parts(file_path):
    """Load LE.txt once into memory and map fixed columns to friendly keys."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Data file not found: {file_path}")

    parts = []
    with open(file_path, "r", encoding="utf-8", errors="replace", newline="") as file:
        reader = csv.reader(file, delimiter="\t", quotechar='"')

        for row in reader:
            if not row:
                continue

            row = [str(cell).strip() for cell in row]
            if all(cell == "" for cell in row):
                continue

            parts.append(map_row_to_part(row))

    return parts


def apply_filters(parts, name_filter, sn_filter, term_filter):
    """Filter list by name, serial number, or combined search term."""
    name_filter = (name_filter or "").lower()
    sn_filter = (sn_filter or "").lower()
    term_filter = (term_filter or "").lower()

    if not name_filter and not sn_filter and not term_filter:
        return parts

    result = []
    for part in parts:
        name_value = part["name"].lower()
        sn_value = part["sn"].lower()

        if name_filter and name_filter not in name_value:
            continue
        if sn_filter and sn_filter not in sn_value:
            continue
        if term_filter and term_filter not in name_value and term_filter not in sn_value:
            continue

        result.append(part)

    return result


def apply_sort(parts, sort_param):
    """Sort by field, supports descending order with '-field'."""
    if not sort_param or not parts:
        return parts

    descending = sort_param.startswith("-")
    field = sort_param[1:] if descending else sort_param

    if field not in parts[0]:
        return parts

    def key_func(item):
        numeric = to_number(item.get(field, ""))
        if numeric is not None:
            return (0, numeric)
        return (1, str(item.get(field, "")).lower())

    return sorted(parts, key=key_func, reverse=descending)


def apply_pagination(parts, page):
    """Return one page of data with fixed size of 30 rows."""
    total_items = len(parts)
    total_pages = math.ceil(total_items / PAGE_SIZE) if total_items else 0

    if page < 1:
        page = 1
    if total_pages and page > total_pages:
        page = total_pages

    start = (page - 1) * PAGE_SIZE
    end = start + PAGE_SIZE

    return {
        "page": page,
        "total_items": total_items,
        "total_pages": total_pages,
        "data": parts[start:end],
    }


def build_response(term_filter=""):
    """Read query params, apply filter/sort/pagination, build JSON response."""
    name_filter = request.args.get("name", "") or request.args.get("part_name", "")
    sn_filter = request.args.get("sn", "") or request.args.get("serial_number", "")
    sort_param = request.args.get("sort", "")

    try:
        page = int(request.args.get("page", "1"))
    except ValueError:
        page = 1

    filtered = apply_filters(SPARE_PARTS, name_filter, sn_filter, term_filter)
    sorted_parts = apply_sort(filtered, sort_param)
    paged = apply_pagination(sorted_parts, page)

    return jsonify(
        {
            "meta": {
                "page": paged["page"],
                "pageSize": PAGE_SIZE,
                "totalItems": paged["total_items"],
                "totalPages": paged["total_pages"],
                "sort": sort_param or None,
                "filters": {
                    "name": name_filter or None,
                    "sn": sn_filter or None,
                    "term": term_filter or None,
                },
            },
            "data": paged["data"],
        }
    )


@app.route("/spare-parts", methods=["GET"])
@app.route("/api/spare-parts", methods=["GET"])
def spare_parts():
    """Main list endpoint with filters, sorting and pagination."""
    return build_response("")


@app.route("/spare-parts/search/<path:term>", methods=["GET"])
def spare_parts_search(term):
    """Search endpoint where term is passed in URL path."""
    return build_response(term)


@app.route("/health", methods=["GET"])
def health():
    """Simple health endpoint for quick checks."""
    return jsonify({"status": "ok", "rowsInMemory": len(SPARE_PARTS)})


@app.route("/", methods=["GET"])
def index():
    """Root endpoint behaves like /spare-parts for easier testing in browser."""
    return build_response("")


SPARE_PARTS = load_parts(DATA_FILE)
print(f"Loaded {len(SPARE_PARTS)} rows from {os.path.abspath(DATA_FILE)}")


if __name__ == "__main__":
    app.run(host=HOST, port=PORT, debug=False)