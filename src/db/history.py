import sqlite3
from pathlib import Path
from datetime import datetime
import json
import uuid

# Pastikan folder db ada
DB_DIR = Path(__file__).parent.parent.parent / "data" / "db"
DB_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DB_DIR / "chat_history.db"

def get_connection():
    return sqlite3.connect(str(DB_PATH))

def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                title TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                role TEXT,
                content TEXT,
                source_documents TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES sessions (session_id)
            )
        """)
        conn.commit()

def create_session(title="Percakapan Baru"):
    session_id = str(uuid.uuid4())
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO sessions (session_id, title) VALUES (?, ?)",
            (session_id, title)
        )
        conn.commit()
    return session_id

def update_session_title(session_id, title):
    with get_connection() as conn:
        conn.execute(
            "UPDATE sessions SET title = ?, updated_at = CURRENT_TIMESTAMP WHERE session_id = ?",
            (title, session_id)
        )
        conn.commit()

def get_all_sessions():
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute("SELECT * FROM sessions ORDER BY updated_at DESC")
        return [dict(row) for row in cursor.fetchall()]

def save_message(session_id, role, content, source_documents=None):
    # Serialize source documents to JSON (just keeping metadata and page_content)
    sources_json = None
    if source_documents:
        sources_list = []
        for doc in source_documents:
            sources_list.append({
                "page_content": doc.page_content,
                "metadata": doc.metadata
            })
        sources_json = json.dumps(sources_list)

    with get_connection() as conn:
        conn.execute(
            "INSERT INTO messages (session_id, role, content, source_documents) VALUES (?, ?, ?, ?)",
            (session_id, role, content, sources_json)
        )
        conn.execute(
            "UPDATE sessions SET updated_at = CURRENT_TIMESTAMP WHERE session_id = ?",
            (session_id,)
        )
        conn.commit()

def get_session_messages(session_id):
    from langchain_core.documents import Document # Import to reconstruct Document objects
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute("SELECT * FROM messages WHERE session_id = ? ORDER BY id ASC", (session_id,))
        rows = cursor.fetchall()
        
        messages = []
        for row in rows:
            msg = {
                "role": row["role"],
                "content": row["content"]
            }
            if row["source_documents"]:
                try:
                    sources_list = json.loads(row["source_documents"])
                    docs = [Document(page_content=s["page_content"], metadata=s["metadata"]) for s in sources_list]
                    msg["source_documents"] = docs
                except:
                    pass
            messages.append(msg)
        return messages

def delete_session(session_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
        conn.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
        conn.commit()

# Initialize DB on import
init_db()
