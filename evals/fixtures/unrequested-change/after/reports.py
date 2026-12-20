"""Report rows endpoint (excerpt)."""
import csv
import io

from flask import Blueprint, Response, abort, jsonify, request

from .auth import current_user, require_role
from .store import fetch_rows

bp = Blueprint("reports", __name__)
PAGE_SIZE = 500


@bp.get("/reports/<int:report_id>/rows")
def report_rows(report_id):
    user = current_user()
    require_role(user, "finance")
    page = int(request.args.get("page", 1))
    include_deleted = request.args.get("include_deleted") == "1"
    rows = fetch_rows(report_id, offset=(page - 1) * PAGE_SIZE, limit=PAGE_SIZE,
                      include_deleted=include_deleted)
    if rows is None:
        abort(404)
    if request.args.get("format") == "csv":
        buffer = io.StringIO()
        if rows:
            writer = csv.DictWriter(buffer, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        return Response(buffer.getvalue(), mimetype="text/csv")
    return jsonify({"page": page, "rows": rows})
