import csv
import io
import sqlite3
from pathlib import Path

DB_PATH = Path("kotoflow.db")


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            notes TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS dialogue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL REFERENCES projects(id),
            japanese TEXT NOT NULL,
            english TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'draft',
            source TEXT DEFAULT 'manual',
            review_note TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS glossary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL REFERENCES projects(id),
            japanese TEXT NOT NULL,
            english TEXT NOT NULL,
            notes TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS characters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL REFERENCES projects(id),
            name TEXT NOT NULL,
            voice_notes TEXT DEFAULT ''
        );
        """)


def list_projects():
    with connect() as c:
        return [dict(r) for r in c.execute("SELECT * FROM projects ORDER BY id DESC")]


def create_project(name, notes=""):
    with connect() as c:
        cur = c.execute(
            "INSERT INTO projects(name,notes) VALUES (?,?)", (name, notes)
        )
        return cur.lastrowid


def get_project(project_id):
    with connect() as c:
        row = c.execute(
            "SELECT * FROM projects WHERE id=?", (project_id,)
        ).fetchone()
        return dict(row) if row else None


def add_line(project_id, japanese, source="manual"):
    with connect() as c:
        c.execute(
            "INSERT INTO dialogue(project_id,japanese,source) VALUES (?,?,?)",
            (project_id, japanese, source),
        )


def list_lines(project_id):
    with connect() as c:
        return [
            dict(r)
            for r in c.execute(
                "SELECT * FROM dialogue WHERE project_id=? ORDER BY id",
                (project_id,),
            )
        ]


def update_line(line_id, english, review_note, status):
    if status not in {"draft", "reviewed", "approved"}:
        raise ValueError("Invalid review status")
    with connect() as c:
        c.execute(
            "UPDATE dialogue SET english=?,review_note=?,status=? WHERE id=?",
            (english, review_note, status, line_id),
        )


def add_glossary(project_id, japanese, english, notes=""):
    with connect() as c:
        c.execute(
            "INSERT INTO glossary(project_id,japanese,english,notes) VALUES (?,?,?,?)",
            (project_id, japanese, english, notes),
        )


def list_glossary(project_id):
    with connect() as c:
        return [
            dict(r)
            for r in c.execute(
                "SELECT * FROM glossary WHERE project_id=? ORDER BY japanese",
                (project_id,),
            )
        ]


def add_character(project_id, name, voice_notes):
    with connect() as c:
        c.execute(
            "INSERT INTO characters(project_id,name,voice_notes) VALUES (?,?,?)",
            (project_id, name, voice_notes),
        )


def list_characters(project_id):
    with connect() as c:
        return [
            dict(r)
            for r in c.execute(
                "SELECT * FROM characters WHERE project_id=? ORDER BY name",
                (project_id,),
            )
        ]


def run_quality_checks(project_id):
    lines = list_lines(project_id)
    glossary = list_glossary(project_id)
    issues = []

    for line in lines:
        if not line["english"].strip():
            issues.append(f"Line #{line['id']}: English translation is empty.")

    seen = {}
    for line in lines:
        key = line["japanese"].strip()
        val = line["english"].strip()
        if key and val:
            if key in seen and seen[key] != val:
                issues.append(
                    f"Repeated source text has different translations: {key[:45]}"
                )
            seen[key] = val

    for line in lines:
        for term in glossary:
            if (
                term["japanese"] in line["japanese"]
                and term["english"] not in line["english"]
            ):
                issues.append(
                    f"Line #{line['id']}: glossary term '{term['japanese']}' "
                    f"should be checked for '{term['english']}'."
                )

    if lines and any(x["status"] != "approved" for x in lines):
        issues.append("Some dialogue units have not been human-approved.")

    return list(dict.fromkeys(issues))


def export_project_csv(project_id):
    output = io.StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=["id", "japanese", "english", "status", "source", "review_note"],
    )
    writer.writeheader()
    for line in list_lines(project_id):
        writer.writerow({k: line[k] for k in writer.fieldnames})
    return output.getvalue().encode("utf-8-sig")
