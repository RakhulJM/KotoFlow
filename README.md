# KotoFlow

A local-first Japanese-to-English localization workspace. KotoFlow organises authorised source material, extracts Japanese text with optional Manga OCR, keeps project glossaries and character notes, and provides a human-review workflow with basic quality checks.

> **Responsible-use boundary:** Only import material you own or are authorised to process. KotoFlow does not fetch, scrape, or publish copyrighted works. Before using any AI-assisted work for a platform submission, check that platform's current rules. This starter intentionally does not automate submissions or machine-translation approval.

## Quick start

Requires Python 3.10 or newer.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Open the local URL shown by Streamlit (normally http://localhost:8501).

## Optional Japanese OCR

```bash
pip install -r requirements-ocr.txt
```

The first OCR run downloads model files and may take time. OCR runs locally; check and correct every extracted line against your source.

## Current features

- Create and reopen projects stored in a local SQLite database.
- Add Japanese dialogue manually or extract it from an authorised image using optional Manga OCR.
- Correct OCR output before saving it.
- Edit English lines and move them through Draft → Reviewed → Approved.
- Maintain a project glossary and character voice notes.
- Check for empty translations, inconsistent repeated translations, and glossary terms needing attention.
- Export dialogue as CSV.

## Privacy and storage

Project data is stored in `kotoflow.db` on the machine running the app. Source images are processed temporarily and are not uploaded by this application. Do not commit the database, source pages, private work, exports, or credentials.

## Automation

GitHub Actions runs the lightweight unit tests on pushes and pull requests to `main`. It does not process private source material. GitHub Actions is CI, not a permanently running application host; the Streamlit workspace is intended to run locally.

## Architecture

- **Streamlit:** local review interface.
- **SQLite:** local project, dialogue, glossary, and character storage.
- **Manga OCR (optional):** local Japanese text extraction.
- **GitHub Actions:** automated quality checks for code changes.

## Deliberately out of scope

- Scraping or downloading third-party copyrighted content.
- Automatic platform submission or publishing.
- Automatic approval of translations.
- A promise that AI-assisted translations are accepted by any platform.

## Open-source components

- [Streamlit](https://github.com/streamlit/streamlit) — Apache-2.0.
- [Manga OCR](https://github.com/kha-white/manga-ocr) — optional OCR component; review upstream code, model, and dependency terms before redistribution or commercial use.

Check upstream licenses and model-weight terms before redistribution or commercial use.
