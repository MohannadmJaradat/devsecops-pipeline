import os
import sqlite3

from flask import Flask, g, jsonify, request


def create_app(db_path=None):
    app = Flask(__name__)
    app.config["DB_PATH"] = db_path or os.environ.get("DB_PATH", "notes.db")

    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DB_PATH"])
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def close_db(exc):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    with app.app_context():
        get_db().execute(
            "CREATE TABLE IF NOT EXISTS notes "
            "(id INTEGER PRIMARY KEY AUTOINCREMENT, text TEXT NOT NULL)"
        )
        get_db().commit()

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.get("/notes")
    def list_notes():
        q = request.args.get("q")
        if q:
            # Parameterized query (?): the safe way. We'll break this on purpose later.
            rows = get_db().execute(
                "SELECT id, text FROM notes WHERE text LIKE ?", (f"%{q}%",)
            ).fetchall()
        else:
            rows = get_db().execute("SELECT id, text FROM notes").fetchall()
        return jsonify([dict(r) for r in rows])

    @app.post("/notes")
    def add_note():
        data = request.get_json(silent=True) or {}
        text = str(data.get("text", "")).strip()
        if not text:
            return jsonify(error="text is required"), 400
        db = get_db()
        cur = db.execute("INSERT INTO notes (text) VALUES (?)", (text,))
        db.commit()
        return jsonify(id=cur.lastrowid, text=text), 201

    @app.get("/notes/<int:note_id>")
    def get_note(note_id):
        row = get_db().execute(
            "SELECT id, text FROM notes WHERE id = ?", (note_id,)
        ).fetchone()
        if row is None:
            return jsonify(error="not found"), 404
        return jsonify(dict(row))

    return app
