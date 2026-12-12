def extract_japanese(image_path: str) -> str:
    """Run optional Manga OCR locally. Model files may download on first use."""
    try:
        from manga_ocr import MangaOcr
    except ImportError as exc:
        raise RuntimeError(
            "Manga OCR is not installed. Run: pip install -r requirements-ocr.txt"
        ) from exc

    ocr = MangaOcr()
    return ocr(image_path)
