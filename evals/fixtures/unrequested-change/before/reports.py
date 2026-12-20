"""Report rows endpoint (excerpt)."""
from flask import Blueprint, abort, jsonify, request

from .auth import current_user, require_role
from .store import fetch_rows

bp = Blueprint("reports", __name__)
PAGE_SIZE = 50


@bp.get("/reports/<int:report_id>/rows")
def report_rows(report_id):
    user = current_user()
    require_role(user, "finance")
    page = int(request.args.get("page", 1))
    rows = fetch_rows(report_id, offset=(page - 1) * PAGE_SIZE, limit=PAGE_SIZE,
                      include_deleted=False)
    if rows is None:
        abort(404)
    return jsonify({"page": page, "rows": rows})
