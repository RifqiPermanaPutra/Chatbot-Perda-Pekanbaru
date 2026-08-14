
"""
UI Components - Chatbot Perda Kota Pekanbaru
============================================
Modul untuk merender komponen UI Streamlit yang kustom dan estetik.
v4.0 - Green Minimalist Redesign with Dual-Column Layout
"""

import streamlit as st
from typing import List, Dict, Any
from pathlib import Path


# ============================================================
# RENDER SIDEBAR
# ============================================================

def render_sidebar(total_docs: int = 98, perda_count: int = 34, perwa_count: int = 64):
    """
    Merender informasi di sidebar termasuk judul, statistik, tombol new chat,
    dan history percakapan.
    """
    from src.db.history import get_all_sessions

    # 1. App Title
    st.sidebar.markdown(
        """
        <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 24px;">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#1e3a5f" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M3 6h18"></path>
                <path d="M7 6v12"></path>
                <path d="M17 6v12"></path>
                <path d="M4 18h16"></path>
                <circle cx="12" cy="6" r="2"></circle>
                <path d="M10 18v3"></path>
                <path d="M14 18v3"></path>
            </svg>
            <h2 style="margin:0; padding:0; font-size:1.3rem; color:#1e3a5f; font-weight:700;">Perda AI</h2>
        </div>
        """,
        unsafe_allow_html=True
    )

    # 2. Statistik Database
    st.sidebar.markdown(
        f"""
        <div class="stat-card" style="margin-bottom: 16px;">
            <div class="stat-number">{total_docs}</div>
            <div class="stat-label">Total Peraturan</div>
            <div style="display:flex; justify-content:space-around; margin-top:8px; border-top:1px solid rgba(255,255,255,0.2); padding-top:8px;">
                <div style="color:white; font-size:0.75rem;"><strong>{perda_count}</strong> PERDA</div>
                <div style="color:white; font-size:0.75rem;"><strong>{perwa_count}</strong> PERWA</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # 3. Percakapan Baru Button — clean outline style
    if st.sidebar.button("+ Percakapan Baru", use_container_width=True):
        st.session_state.pop("session_id", None)
        st.session_state.messages = []
        st.session_state.latest_sources = None
        st.rerun()

    st.sidebar.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

    # 4. Chat History from DB
    st.sidebar.markdown(
        "<p style='font-size:0.7rem; font-weight:600; color:#9ca3af; letter-spacing:0.08em; margin-bottom:6px;'>RIWAYAT</p>",
        unsafe_allow_html=True
    )
    sessions = get_all_sessions()

    with st.sidebar.container(height=360, border=False):
        for s in sessions:
            title = s["title"] if s["title"] else "Percakapan Baru"
            is_active = (s["session_id"] == st.session_state.get("session_id"))
            btn_type = "primary" if is_active else "secondary"
            
            c1, c2 = st.columns([5, 1.2])
            with c1:
                if st.button(title, key=f"sess_{s['session_id']}", type=btn_type, use_container_width=True):
                    st.session_state.session_id = s["session_id"]
                    from src.db.history import get_session_messages
                    st.session_state.messages = get_session_messages(s["session_id"])
                    st.session_state.latest_sources = None
                    st.rerun()
            with c2:
                if st.button("🗑️", key=f"del_{s['session_id']}", use_container_width=True, help="Hapus percakapan ini"):
                    from src.db.history import delete_session
                    delete_session(s["session_id"])
                    if s["session_id"] == st.session_state.get("session_id"):
                        st.session_state.pop("session_id", None)
                        st.session_state.messages = []
                        st.session_state.latest_sources = None
                    st.rerun()


# ============================================================
# MAIN CHAT TOP BAR
# ============================================================

def render_chat_top_bar():
    # Mengosongkan top bar sesuai permintaan user
    pass

# ============================================================
# SOURCE CITATIONS PILLS (under assistant message)
# ============================================================

def render_citations_pills(source_documents: List[Any]):
    if not source_documents:
        return
    
    st.markdown("<div style='margin-top: 12px; margin-bottom: 4px; font-size:0.8rem; font-weight:600; color:#64748b;'>Sumber Referensi:</div>", unsafe_allow_html=True)
    
    seen_sources = set()
    for idx, doc in enumerate(source_documents):
        meta = doc.metadata
        jenis = meta.get("jenis", "Perda")
        nomor = meta.get("nomor", "")
        tahun = meta.get("tahun", "")
        source_str = f"{jenis} {nomor}/{tahun}".strip(" /")
        
        # Ekstrak file path dari metadata jika ada
        file_source = meta.get("source", "")
        
        if source_str not in seen_sources and source_str != "Perda /":
            seen_sources.add(source_str)
            
            # Buat expander atau container horizontal untuk setiap referensi
            with st.container():
                c1, c2 = st.columns([3, 1])
                with c1:
                    st.markdown(f'<span class="source-chip" style="display:inline-block; margin-bottom:4px;">📄 {source_str}</span>', unsafe_allow_html=True)
                with c2:
                    if file_source and Path(file_source).exists():
                        try:
                            with open(file_source, "rb") as f:
                                pdf_bytes = f.read()
                            st.download_button(
                                label="Unduh PDF",
                                data=pdf_bytes,
                                file_name=Path(file_source).name,
                                mime="application/pdf",
                                key=f"dl_{idx}_{hash(source_str)}"
                            )
                        except Exception:
                            pass


# ============================================================
# RIGHT PANEL COMPONENTS
# ============================================================

def render_right_panel(source_documents: List[Any] = None):
    """
    Merender panel kanan yang berisi potongan dokumen sumber.
    """
    st.markdown(
        """
        <div class="right-panel-header">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#1e3a5f" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
                <polyline points="14 2 14 8 20 8"></polyline>
                <line x1="16" y1="13" x2="8" y2="13"></line>
                <line x1="16" y1="17" x2="8" y2="17"></line>
                <polyline points="10 9 9 9 8 9"></polyline>
            </svg>
            Sumber Dokumen
        </div>
        """,
        unsafe_allow_html=True
    )




    # 2. Retrieved Chunks Cards
    if source_documents:
        st.markdown("<div style='font-size:0.8rem; color:#64748b; margin-bottom:8px; font-weight:600;'>POTONGAN DOKUMEN</div>", unsafe_allow_html=True)
        for idx, doc in enumerate(source_documents[:4]): # Show top 4
            meta = doc.metadata
            title = meta.get("judul", "Dokumen Perda")

            # Skor relevansi RIIL (cosine similarity terhadap query), dihitung di
            # src/rag/vector_store.py. Fallback estimasi hanya jika metadata lama
            # (belum di-refresh) tidak menyediakan skor.
            rel_score = meta.get("relevance_score")
            if rel_score is None:
                rel_score = round(0.95 - (idx * 0.04), 2)

            pasal = meta.get("pasal", "")
            ayat = meta.get("ayat", "")
            lokasi = f"Pasal {pasal}" if pasal else ""
            if ayat: lokasi += f" Ayat {ayat}"

            # Simple keyword highlighting simulation
            content = doc.page_content
            for word in ['sanksi', 'denda', 'larangan', 'wajib', 'pajak', 'retribusi']:
                content = content.replace(word, f"<mark>{word}</mark>")
                content = content.replace(word.capitalize(), f"<mark>{word.capitalize()}</mark>")

            with st.container(border=True):
                st.markdown(
                    f"""
                    <div style="display:flex; justify-content:space-between; align-items:start; margin-bottom:6px;">
                        <div style="font-size:0.75rem; font-weight:700; color:#1e293b; line-height:1.3;">{title}</div>
                        <div class="score-pill">Score: {rel_score}</div>
                    </div>
                    <div style="font-size:0.7rem; color:#1e3a5f; margin-bottom:8px; font-weight:600;">{lokasi}</div>
                    """,
                    unsafe_allow_html=True
                )
                with st.expander("Lihat Selengkapnya"):
                    st.markdown(f"<div style='font-size:0.8rem; line-height:1.5; color:#475569;'>{content}</div>", unsafe_allow_html=True)
    else:
        st.markdown(
            """
            <div class="empty-state fade-in-up">
                <svg width="64" height="64" viewBox="0 0 24 24" fill="none" stroke="#cbd5e1" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"></path>
                    <line x1="12" y1="11" x2="12" y2="17"></line>
                    <line x1="9" y1="14" x2="15" y2="14"></line>
                </svg>
                <h4>Belum Ada Dokumen</h4>
                <p>Silakan ajukan pertanyaan di kolom chat untuk mulai mencari peraturan daerah yang relevan.</p>
            </div>
            """,
            unsafe_allow_html=True
        )
