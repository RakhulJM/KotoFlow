import io
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st
from PIL import Image

from kotoflow.database import (
    init_db, list_projects, create_project, get_project, add_line,
    list_lines, update_line, add_glossary, list_glossary, add_character,
    list_characters, run_quality_checks, export_project_csv,
)
from kotoflow.ocr import extract_japanese

st.set_page_config(page_title="KotoFlow", page_icon="こと", layout="wide")
init_db()

st.markdown("""
<style>
.block-container {max-width: 1180px; padding-top: 2rem;}
[data-testid="stAppViewContainer"] {background: #10131a;}
[data-testid="stSidebar"] {background: #171c26;}
.koto-sub {color:#9ca8bd; letter-spacing:.08em; text-transform:uppercase; font-size:.75rem;}
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## こと KotoFlow")
    st.caption("Local-first localization workspace")
    projects = list_projects()
    names = {f"{p['name']}  ·  #{p['id']}": p["id"] for p in projects}
    selected_label = st.selectbox("Project", ["＋ Create a project"] + list(names))
    if selected_label == "＋ Create a project":
        with st.form("new_project"):
            pname = st.text_input("Project name", placeholder="Episode / chapter name")
            pnotes = st.text_area("Notes", placeholder="Rights, context, goals…")
            submitted = st.form_submit_button("Create project", use_container_width=True)
        if submitted and pname.strip():
            create_project(pname.strip(), pnotes.strip())
            st.rerun()
        st.stop()
    project_id = names[selected_label]
    project = get_project(project_id)
    page = st.radio(
        "Workspace",
        ["Overview", "Import & OCR", "Dialogue review", "Glossary & voices", "Quality & export"],
    )

st.title("KotoFlow")
st.caption(f"{project['name']}  ·  Japanese → English")
st.divider()

if page == "Overview":
    lines = list_lines(project_id)
    total = len(lines)
    approved = sum(x["status"] == "approved" for x in lines)
    reviewed = sum(x["status"] in ("reviewed", "approved") for x in lines)
    a, b, c = st.columns(3)
    a.metric("Dialogue units", total)
    b.metric("Reviewed", reviewed)
    c.metric("Approved", approved)
    st.subheader("Project notes")
    st.write(project["notes"] or "No notes yet.")
    st.info(
        "Import permitted source text or extract text from an image you are authorised "
        "to process. Every translation remains a draft until you review it."
    )

elif page == "Import & OCR":
    st.subheader("Add Japanese dialogue")
    tab1, tab2 = st.tabs(["Paste text", "Image OCR (optional)"])
    with tab1:
        raw = st.text_area(
            "Japanese text — one dialogue unit per line",
            height=220,
            placeholder="こんにちは。\n元気ですか？",
        )
        if st.button("Add dialogue lines", type="primary"):
            count = 0
            for line in raw.splitlines():
                if line.strip():
                    add_line(project_id, line.strip())
                    count += 1
            st.success(f"Added {count} dialogue units.")

    with tab2:
        st.caption(
            "Use only images you own or are authorised to process. OCR output is a "
            "draft and must be checked against the source."
        )
        upload = st.file_uploader(
            "Choose a page image", type=["png", "jpg", "jpeg", "webp"]
        )
        if upload and st.button("Extract Japanese text", type="primary"):
            tmp_path = None
            try:
                image = Image.open(io.BytesIO(upload.getvalue())).convert("RGB")
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                    image.save(tmp.name)
                    tmp_path = tmp.name
                with st.spinner(
                    "Loading OCR model and reading image… the first run may take a while"
                ):
                    st.session_state.ocr_result = extract_japanese(tmp_path)
                st.success("Text extracted. Review and correct it below before saving.")
            except Exception as exc:
                st.error(f"OCR could not run: {exc}")
                st.caption(
                    "Install the optional OCR dependencies with: "
                    "pip install -r requirements-ocr.txt"
                )
            finally:
                if tmp_path:
                    Path(tmp_path).unlink(missing_ok=True)

        if "ocr_result" in st.session_state:
            corrected = st.text_area(
                "Check and correct OCR output",
                value=st.session_state.ocr_result,
                height=220,
                key="ocr_corrected",
            )
            if st.button("Save OCR text as dialogue"):
                count = 0
                for line in corrected.splitlines():
                    if line.strip():
                        add_line(project_id, line.strip(), source="ocr")
                        count += 1
                del st.session_state["ocr_result"]
                st.success(f"Saved {count} OCR dialogue units.")
                st.rerun()

elif page == "Dialogue review":
    st.subheader("Human translation review")
    st.caption(
        "Edit each English line, then move it through Draft → Reviewed → Approved. "
        "Approval is always a human action."
    )
    lines = list_lines(project_id)
    if not lines:
        st.info("No dialogue yet. Add text in Import & OCR.")
    for item in lines:
        with st.expander(
            f"#{item['id']} · {item['japanese'][:65]} · {item['status'].upper()}",
            expanded=item["status"] == "draft",
        ):
            st.markdown("**Japanese source**")
            st.write(item["japanese"])
            english = st.text_area(
                "English translation",
                value=item["english"] or "",
                key=f"en_{item['id']}",
                height=90,
            )
            note = st.text_input(
                "Reviewer note",
                value=item["review_note"] or "",
                key=f"note_{item['id']}",
            )
            statuses = ["draft", "reviewed", "approved"]
            status = st.selectbox(
                "Status",
                statuses,
                index=statuses.index(item["status"]),
                key=f"status_{item['id']}",
            )
            if st.button("Save line", key=f"save_{item['id']}"):
                update_line(item["id"], english, note, status)
                st.success("Saved.")
                st.rerun()

elif page == "Glossary & voices":
    left, right = st.columns(2)
    with left:
        st.subheader("Glossary")
        with st.form("glossary_form"):
            term = st.text_input("Japanese term")
            preferred = st.text_input("Preferred English")
            context = st.text_input("Context / usage note")
            if (
                st.form_submit_button("Add glossary entry")
                and term.strip()
                and preferred.strip()
            ):
                add_glossary(project_id, term.strip(), preferred.strip(), context.strip())
                st.rerun()
        glossary = list_glossary(project_id)
        if glossary:
            st.dataframe(
                pd.DataFrame(glossary)[["japanese", "english", "notes"]],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.caption("No glossary entries yet.")
    with right:
        st.subheader("Character voice notes")
        with st.form("character_form"):
            character = st.text_input("Character name")
            voice = st.text_area("Voice, personality, speech habits")
            if st.form_submit_button("Save character") and character.strip():
                add_character(project_id, character.strip(), voice.strip())
                st.rerun()
        for ch in list_characters(project_id):
            st.markdown(f"**{ch['name']}**")
            st.write(ch["voice_notes"])

elif page == "Quality & export":
    st.subheader("Quality checks")
    issues = run_quality_checks(project_id)
    if not issues:
        st.success(
            "No basic QA issues found. This is not proof of translation accuracy; "
            "a competent human review is still required."
        )
    else:
        for issue in issues:
            st.warning(issue)
    st.subheader("Export")
    lines = list_lines(project_id)
    if lines:
        csv_bytes = export_project_csv(project_id)
        st.download_button(
            "Download dialogue CSV",
            csv_bytes,
            file_name=f"kotoflow-project-{project_id}.csv",
            mime="text/csv",
        )
    st.caption("Export is a working file, not an automatic publisher submission.")
