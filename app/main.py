"""
Main Entry Point - Chatbot Perda Kota Pekanbaru Streamlit Web App
================================================================
Aplikasi utama Streamlit untuk antarmuka chatbot interaktif.
v4.0 - Green Minimalist Dual-Column UI
"""

import streamlit as st
from pathlib import Path
import sys
import json

# Tambahkan path project root ke sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.components import (
    render_sidebar,
    render_chat_top_bar,
    render_citations_pills,
    render_right_panel
)
from src.rag.chain import prepare_rag_input, stream_with_retry
from src.db.history import create_session, get_session_messages, save_message, update_session_title
from config import APP_TITLE, APP_ICON, METADATA_DIR

# Set Page Config
st.set_page_config(
    page_title=APP_TITLE,
    page_icon=APP_ICON,
    layout="wide",
    initial_sidebar_state="expanded"
)

# Load Custom CSS
def local_css(file_name):
    with open(file_name, encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

css_path = Path(__file__).parent / "assets" / "style.css"
if css_path.exists():
    local_css(css_path)

# ============================================
# Inisialisasi Session State & Database
# ============================================
if "session_id" not in st.session_state:
    st.session_state.session_id = create_session()

if "messages" not in st.session_state:
    st.session_state.messages = get_session_messages(st.session_state.session_id)

if "latest_sources" not in st.session_state:
    st.session_state.latest_sources = None

if "use_graph" not in st.session_state:
    st.session_state.use_graph = True  # GraphRAG aktif: Neo4j bila ada, jika tidak pakai Local Graph fallback

# ============================================
# Helper: Get Stats
# ============================================
@st.cache_data
def get_database_stats():
    """
    Hitung statistik dokumen dari ChromaDB (basis data yang benar-benar dicari),
    BUKAN dari perda_metadata.json (taksonomi Stage-1). Keduanya bisa berbeda
    jumlah karena taksonomi bisa memuat entri tanpa dokumen ter-ingest, atau
    sebaliknya ada dokumen ter-ingest yang belum masuk taksonomi — sehingga
    angka di sidebar sebelumnya tidak mencerminkan isi basis pengetahuan aktual.
    """
    import sqlite3
    from config import CHROMA_PERSIST_DIR

    db_path = CHROMA_PERSIST_DIR / "chroma.sqlite3"
    if db_path.exists():
        try:
            conn = sqlite3.connect(str(db_path))
            rows = conn.execute(
                "SELECT DISTINCT string_value FROM embedding_metadata WHERE key='perda_id'"
            ).fetchall()
            conn.close()
            ids = [r[0] for r in rows if r[0]]
            total = len(ids)
            perda = sum(1 for i in ids if i.upper().startswith("PERDA"))
            perwa = sum(1 for i in ids if i.upper().startswith("PERWA"))
            if total > 0:
                return total, perda, perwa
        except Exception:
            pass

    # Fallback ke taksonomi bila ChromaDB belum tersedia
    metadata_path = METADATA_DIR / "perda_metadata.json"
    if not metadata_path.exists():
        return 0, 0, 0
    try:
        with open(metadata_path, 'r', encoding='utf-8') as f:
            metadata_list = json.load(f)
        total = len(metadata_list)
        perda = sum(1 for p in metadata_list if p.get("jenis", "").upper() == "PERDA")
        perwa = sum(1 for p in metadata_list if p.get("jenis", "").upper() == "PERWA")
        return total, perda, perwa
    except Exception:
        return 0, 0, 0

total_docs, total_perda, total_perwa = get_database_stats()

# ============================================
# Render Sidebar
# ============================================
render_sidebar(total_docs, total_perda, total_perwa)

# ============================================
# Main Layout: 3 : 1.5 ratio
# ============================================
col_chat, col_panel = st.columns([3, 1.5], gap="large")

with col_chat:
    render_chat_top_bar()

    # Render Welcome Screen if no messages
    if not st.session_state.messages:
        st.markdown(
            f"""
            <div class="fade-in-up" style="text-align:center; padding: 48px 20px 32px;">
                <h3 style="color:#1e3a5f; font-weight:700; font-size:1.75rem; margin-bottom:10px; letter-spacing:-0.02em;">Halo! Saya Perda AI.</h3>
                <p style="color:#6b7280; font-size:0.95rem; max-width:480px; margin:0 auto; line-height:1.6;">
                    Saya adalah asisten virtual yang siap membantu Anda mencari informasi seputar 
                    <strong style="color:#1e3a5f;">{total_docs} Peraturan Daerah dan Peraturan Walikota</strong> Pekanbaru secara akurat.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

    # Render chat history
    for idx, message in enumerate(st.session_state.messages):
        avatar_icon = "👤" if message["role"] == "user" else "🏛️"
        with st.chat_message(message["role"], avatar=avatar_icon):
            st.markdown(message["content"])
            if message["role"] == "assistant" and "source_documents" in message:
                render_citations_pills(message["source_documents"])
                # Add Feedback Button
                st.feedback("thumbs", key=f"fb_{idx}")

    # Chat Input
    query = st.chat_input("Tanyakan seputar Perda Pekanbaru...")

    # Tampilkan Chips jika belum ada pesan
    if not st.session_state.messages:
        st.markdown("<div style='margin-bottom:12px;'></div>", unsafe_allow_html=True)
        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("Aturan Pembuangan Sampah", use_container_width=True, key="btn1"): query = "Apa aturan pembuangan sampah sembarangan di Pekanbaru?"
        with c2:
            if st.button("Tarif Pajak Reklame", use_container_width=True, key="btn2"): query = "Berapa tarif pajak reklame?"
        with c3:
            if st.button("Kawasan Tanpa Rokok", use_container_width=True, key="btn3"): query = "Sebutkan lokasi kawasan tanpa rokok!"

    if query:
        # Jika pesan pertama, update title sesi
        if len(st.session_state.messages) == 0:
            new_title = query[:30] + "..." if len(query) > 30 else query
            update_session_title(st.session_state.session_id, new_title)

        # 1. Tampilkan pesan user
        with st.chat_message("user", avatar="👤"):
            st.markdown(query)
        st.session_state.messages.append({"role": "user", "content": query})
        save_message(st.session_state.session_id, "user", query)

        # 2. Proses jawaban chatbot
        with st.chat_message("assistant", avatar="🏛️"):
            try:
                # Tahap 1: Retrieval & Persiapan (dengan Custom Typing Indicator)
                placeholder = st.empty()
                placeholder.markdown(
                    "<div class='typing-container'><div class='typing-dot'></div><div class='typing-dot'></div><div class='typing-dot'></div></div>", 
                    unsafe_allow_html=True
                )
                
                rag_input = prepare_rag_input(
                    query=query, 
                    use_graph=st.session_state.use_graph,
                    chat_history=st.session_state.messages[:-1]
                )
                
                # Selesai mencari, bersihkan typing indicator
                placeholder.empty()

                # Tahap 2: Streaming Jawaban ke UI
                token_generator = stream_with_retry(
                    llm=rag_input["llm"],
                    messages=rag_input["messages"]
                )
                answer = st.write_stream(token_generator)

                # Render referensi pill langsung di bawah message
                render_citations_pills(rag_input["source_documents"])
                
                # Feedback untuk pesan terbaru (akan permanen di loop history berikutnya)
                st.feedback("thumbs", key=f"fb_{len(st.session_state.messages)}")

                # Simpan ke chat history & update context untuk right panel
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                    "source_documents": rag_input["source_documents"]
                })
                save_message(st.session_state.session_id, "assistant", answer, rag_input["source_documents"])
                
                st.session_state.latest_sources = rag_input["source_documents"]
                
                # Rerun to update the right panel with new sources
                st.rerun()

            except Exception as e:
                error_msg = f"Terjadi kesalahan saat memproses jawaban: {e}"
                st.error(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})

with col_panel:
    render_right_panel(st.session_state.latest_sources)
