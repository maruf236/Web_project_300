"""In-app notification centre. Owner: Sarwar (Week 4). Own notifications only."""
from flask import Blueprint, request, jsonify, g
from ..db import tx, fetch_all
from ..errors import HttpError
from ..security import require_auth
from ..services.notifier import title_for

bp = Blueprint("notifications", __name__)

@bp.get("")
@require_auth
def list_mine():
    rows = fetch_all("""SELECT id, event, body, created_at, read_at FROM notifications
                         WHERE user_id=%s AND channel='in_app' ORDER BY id DESC LIMIT 50""", (g.user["id"],))
    items = [{"id": r["id"], "event": r["event"], "title": title_for(r["event"]), "body": r["body"],
              "createdAt": r["created_at"].isoformat(), "read": r["read_at"] is not None} for r in rows]
    return jsonify(unreadCount=sum(1 for i in items if not i["read"]), items=items)

@bp.post("/read")
@require_auth
def mark_read():
    """Body {"ids": [1, 2]} marks those as read; no body or no ids marks all of MY notifications."""
    ids = (request.get_json(silent=True) or {}).get("ids")
    if ids is not None and (not isinstance(ids, list) or len(ids) > 100 or not all(isinstance(i, int) for i in ids)):
        raise HttpError(400, "ids must be a list of up to 100 numbers")
    with tx() as cur:
        if ids:
            cur.execute("""UPDATE notifications SET read_at=now() WHERE user_id=%s AND channel='in_app'
                           AND read_at IS NULL AND id = ANY(%s)""", (str(g.user["id"]), ids))
        else:
            cur.execute("UPDATE notifications SET read_at=now() WHERE user_id=%s AND channel='in_app' AND read_at IS NULL",
                        (str(g.user["id"]),))
        n = cur.rowcount
    return jsonify(updated=n)
