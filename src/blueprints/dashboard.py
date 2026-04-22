from flask import Blueprint, render_template, request, redirect, url_for, session, jsonify
from datetime import datetime
import json
from blueprints.extensions import get_db_path, trends
import sqlite3

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route("/dashboard")
def dashboard():
    if 'username' not in session:
        return redirect(url_for('auth.login'))

    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    try:
        saved_searches = conn.execute(
            """
            SELECT id, name, payload, created_at, updated_at
            FROM saved_searches
            WHERE username = ?
            ORDER BY updated_at DESC
            """,
            (session['username'],)
        ).fetchall()
        pinned_results = conn.execute(
            """
            SELECT id, title, result_html, created_at
            FROM pinned_results
            WHERE username = ?
            ORDER BY created_at DESC
            """,
            (session['username'],)
        ).fetchall()
    finally:
        conn.close()

    top_growing = trends.get_top_growing_data(3)
    top_declining = trends.get_declining_data(3)

    return render_template(
        "dashboard.html",
        username=session['username'],
        saved_searches=[serialize_saved_search(row) for row in saved_searches],
        pinned_results=[dict(row) for row in pinned_results],
        top_growing=top_growing,
        top_declining=top_declining,
        saved_count=len(saved_searches),
        pinned_count=len(pinned_results)
    )


def serialize_saved_search(row):
    payload = json.loads(row["payload"])
    return {
        "id": row["id"],
        "name": row["name"],
        "payload": payload,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


# @dashboard_bp.route("/api/save_commodity_form", methods=["POST"])
# def save_commodity_form():
#     if 'username' not in session:
#         return redirect(url_for('auth.login'))
#     commodity = request.form.get("commodity")
#     conn = sqlite3.connect(get_db_path())
#     try:
#         count = conn.execute(
#             "SELECT COUNT(*) FROM saved_commodities WHERE username = ?",
#             (session['username'],)
#         ).fetchone()[0]
#         if count < 5:
#             conn.execute(
#                 "INSERT OR IGNORE INTO saved_commodities (username, commodity) VALUES (?, ?)",
#                 (session['username'], commodity)
#             )
#             conn.commit()
#     finally:
#         conn.close()
#     return redirect(url_for('search.search'))

# ---------------------------------------------------------------#
@dashboard_bp.route("/api/pin", methods=["POST"])
def pin_result():
    if 'username' not in session:
        return jsonify({"error": "Not logged in"}), 401

    data = request.get_json() or {}
    title = (data.get('title') or '').strip()
    result_html = (data.get('result_html') or '').strip()
    if not title or not result_html:
        return jsonify({"error": "A title and result are required."}), 400

    conn = sqlite3.connect(get_db_path())
    conn.execute("""
        INSERT INTO pinned_results (username, title, result_html, created_at)
        VALUES (?, ?, ?, ?)
    """, (
        session['username'],
        title,
        result_html,
        datetime.now().isoformat()
    ))
    conn.commit()
    conn.close()
    return jsonify({"success": True})


@dashboard_bp.route("/api/pinned")
def get_pinned():
    if 'username' not in session:
        return jsonify([])
    
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT id, title, result_html, created_at FROM pinned_results WHERE username = ? ORDER BY created_at DESC",
        (session['username'],)
    ).fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])


@dashboard_bp.route("/api/pin/<int:pin_id>", methods=["DELETE"])
def delete_pin(pin_id):
    if 'username' not in session:
        return jsonify({"error": "Not logged in"}), 401
    
    conn = sqlite3.connect(get_db_path())
    conn.execute(
        "DELETE FROM pinned_results WHERE id = ? AND username = ?",
        (pin_id, session['username'])
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True})


@dashboard_bp.route("/api/saved-searches", methods=["GET"])
def get_saved_searches():
    if 'username' not in session:
        return jsonify([])

    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT id, name, payload, created_at, updated_at
        FROM saved_searches
        WHERE username = ?
        ORDER BY updated_at DESC
        """,
        (session['username'],)
    ).fetchall()
    conn.close()
    return jsonify([serialize_saved_search(row) for row in rows])


@dashboard_bp.route("/api/saved-searches", methods=["POST"])
def save_search():
    if 'username' not in session:
        return jsonify({"error": "Not logged in"}), 401

    data = request.get_json() or {}
    name = (data.get("name") or "").strip()
    payload = data.get("payload") or {}

    if not name:
        return jsonify({"error": "Please provide a search name."}), 400

    now = datetime.now().isoformat()
    payload_json = json.dumps(payload)

    conn = sqlite3.connect(get_db_path())
    try:
        conn.execute(
            """
            INSERT INTO saved_searches (username, name, payload, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(username, name)
            DO UPDATE SET payload = excluded.payload, updated_at = excluded.updated_at
            """,
            (session['username'], name, payload_json, now, now)
        )
        conn.commit()
    finally:
        conn.close()

    return jsonify({"success": True, "name": name})


@dashboard_bp.route("/api/saved-searches/<int:search_id>", methods=["DELETE"])
def delete_saved_search(search_id):
    if 'username' not in session:
        return jsonify({"error": "Not logged in"}), 401

    conn = sqlite3.connect(get_db_path())
    conn.execute(
        "DELETE FROM saved_searches WHERE id = ? AND username = ?",
        (search_id, session['username'])
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True})
