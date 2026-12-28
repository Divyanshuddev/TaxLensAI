import hashlib
import io
import shutil
from dataclasses import dataclass, field
from typing import Any

import pymupdf as fitz
from PIL import Image, ImageEnhance, ImageOps

from app.core.config import settings

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/heic",
    "image/heif",
}

ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}


@dataclass
class TextBlock:
    text: str
    page_number: int
    bbox: dict[str, float]  # normalized {x, y, w, h} in [0, 1]


@dataclass
class ExtractionResult:
    full_text: str
    blocks: list[TextBlock] = field(default_factory=list)
    page_count: int = 1
    ocr_engine_used: str = "none"
    blur_score: float | None = None
    is_blurry: bool = False
    warnings: list[str] = field(default_factory=list)
    preprocessing_metadata: dict[str, Any] = field(default_factory=dict)


def detect_magic_mime(data: bytes, filename: str) -> str | None:
    """Strict file signature validation (never trust client Content-Type alone)."""
    if len(data) < 12:
        return None
    if data[:5] == b"%PDF-":
        return "application/pdf"
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data[4:8] == b"ftyp" and data[8:12] in {b"heic", b"heix", b"hevc", b"mif1", b"msf1"}:
        return "image/heic"
    return None


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def check_malicious_payload(data: bytes, content_type: str) -> str | None:
    """Lightweight heuristic scan for dangerous embedded scripts/executables."""
    if data[:2] == b"MZ" or data[:4] == b"\x7fELF":
        return "Executable file signature rejected."
    if content_type == "application/pdf":
        head = data[:50000].lower()
        if b"/javascript" in head or b"/js " in head or b"/launch" in head:
            return "PDF contains potentially unsafe JavaScript or Launch actions."
    return None


def compute_blur_score(image: Image.Image) -> float:
    """Variance of Laplacian via OpenCV if installed, otherwise edge-gradient variance via Pillow."""
    try:
        import cv2
        import numpy as np

        arr = np.array(image.convert("L"))
        return float(round(cv2.Laplacian(arr, cv2.CV_64F).var(), 2))
    except Exception:
        gray = image.convert("L")
        gray.thumbnail((640, 640))
        pixels = list(gray.getdata())
        w, h = gray.size
        if w < 3 or h < 3:
            return 0.0
        diffs = []
        for y in range(1, h - 1, 2):
            row = y * w
            for x in range(1, w - 1, 2):
                lap = (
                    pixels[row + x - 1]
                    + pixels[row + x + 1]
                    + pixels[row - w + x]
                    + pixels[row + w + x]
                    - 4 * pixels[row + x]
                )
                diffs.append(lap)
        mean = sum(diffs) / len(diffs)
        var = sum((d - mean) ** 2 for d in diffs) / len(diffs)
        return float(round(var, 2))


def enhance_image(
    data: bytes,
    rotation: int = 0,
    crop_box: tuple[float, float, float, float] | None = None,
) -> tuple[bytes, dict[str, Any]]:
    """Apply EXIF auto-orient, optional rotation/crop, contrast/sharpness enhancement, and blur check."""
    img = Image.open(io.BytesIO(data))
    img = ImageOps.exif_transpose(img)
    orig_size = img.size

    if crop_box and len(crop_box) == 4:
        x0, y0, x1, y1 = crop_box
        w, h = img.size
        box = (
            max(0, int(x0 * w)),
            max(0, int(y0 * h)),
            min(w, int(x1 * w)),
            min(h, int(y1 * h)),
        )
        if box[2] > box[0] + 10 and box[3] > box[1] + 10:
            img = img.crop(box)

    if rotation % 360 != 0:
        img = img.rotate(-rotation, expand=True)

    blur_score = compute_blur_score(img)
    is_blurry = blur_score < 60.0

    # Gentle enhancement suitable for OCR without destroying text
    enhanced = ImageEnhance.Contrast(img.convert("RGB")).enhance(1.18)
    enhanced = ImageEnhance.Sharpness(enhanced).enhance(1.15)
    out = io.BytesIO()
    enhanced.save(out, format="PNG")
    meta = {
        "original_size": list(orig_size),
        "processed_size": list(enhanced.size),
        "rotation_applied": rotation,
        "blur_score": blur_score,
        "is_blurry": is_blurry,
    }
    return out.getvalue(), meta


def get_available_ocr_engines() -> list[str]:
    engines = ["pymupdf"]
    if shutil.which("tesseract"):
        try:
            import pytesseract  # noqa: F401

            engines.append("tesseract")
        except ImportError:
            pass
    try:
        import paddleocr  # noqa: F401

        engines.append("paddleocr")
    except ImportError:
        pass
    return engines


def _ocr_image_bytes(image_bytes: bytes, page_number: int) -> tuple[str, list[TextBlock], str, list[str]]:
    warnings: list[str] = []
    pref = settings.ocr_engine_preference

    # PaddleOCR when installed & preferred/auto
    if pref in {"auto", "paddleocr"}:
        try:
            from paddleocr import PaddleOCR  # type: ignore

            ocr = PaddleOCR(use_angle_cls=True, lang="en", show_log=False)
            result = ocr.ocr(image_bytes, cls=True)
            lines: list[str] = []
            blocks: list[TextBlock] = []
            img = Image.open(io.BytesIO(image_bytes))
            iw, ih = max(1, img.width), max(1, img.height)
            for page_res in result or []:
                for item in page_res or []:
                    pts, (txt, _conf) = item
                    lines.append(txt)
                    xs = [p[0] for p in pts]
                    ys = [p[1] for p in pts]
                    blocks.append(
                        TextBlock(
                            text=txt,
                            page_number=page_number,
                            bbox={
                                "x": round(min(xs) / iw, 4),
                                "y": round(min(ys) / ih, 4),
                                "w": round((max(xs) - min(xs)) / iw, 4),
                                "h": round((max(ys) - min(ys)) / ih, 4),
                            },
                        )
                    )
            return "\n".join(lines), blocks, "paddleocr", warnings
        except ImportError:
            if pref == "paddleocr":
                warnings.append("PaddleOCR is not installed on this server.")
        except Exception as exc:
            warnings.append(f"PaddleOCR failed: {type(exc).__name__}")

    # Tesseract fallback when binary & library available
    if pref in {"auto", "tesseract"} and shutil.which("tesseract"):
        try:
            import pytesseract

            img = Image.open(io.BytesIO(image_bytes))
            iw, ih = max(1, img.width), max(1, img.height)
            data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
            line_map: dict[tuple[int, int, int], list[tuple[str, int, int, int, int]]] = {}
            for i, txt in enumerate(data["text"]):
                cleaned = (txt or "").strip()
                if not cleaned:
                    continue
                key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
                line_map.setdefault(key, []).append(
                    (cleaned, data["left"][i], data["top"][i], data["width"][i], data["height"][i])
                )
            lines = []
            blocks = []
            for words in line_map.values():
                line_txt = " ".join(w[0] for w in words)
                x0 = min(w[1] for w in words)
                y0 = min(w[2] for w in words)
                x1 = max(w[1] + w[3] for w in words)
                y1 = max(w[2] + w[4] for w in words)
                lines.append(line_txt)
                blocks.append(
                    TextBlock(
                        text=line_txt,
                        page_number=page_number,
                        bbox={
                            "x": round(x0 / iw, 4),
                            "y": round(y0 / ih, 4),
                            "w": round((x1 - x0) / iw, 4),
                            "h": round((y1 - y0) / ih, 4),
                        },
                    )
                )
            return "\n".join(lines), blocks, "tesseract", warnings
        except Exception as exc:
            warnings.append(f"Tesseract OCR failed: {type(exc).__name__}")
    elif pref in {"auto", "tesseract"}:
        warnings.append(
            "Local OCR binary (tesseract-ocr / PaddleOCR) is not installed. "
            "Digital PDFs extract cleanly via PyMuPDF; scanned images require installing tesseract-ocr or configuring Gemini Vision."
        )

    return "", [], "unavailable", warnings


def extract_document(data: bytes, content_type: str) -> ExtractionResult:
    """Extract text + normalized bounding boxes from PDF or image documents."""
    if content_type == "application/pdf":
        doc = fitz.open(stream=data, filetype="pdf")
        all_lines: list[str] = []
        blocks: list[TextBlock] = []
        warnings: list[str] = []
        engine_used = "pymupdf"

        for page_idx in range(len(doc)):
            page = doc[page_idx]
            pw = max(1.0, float(page.rect.width))
            ph = max(1.0, float(page.rect.height))
            page_dict = page.get_text("dict")
            page_text_parts: list[str] = []
            for blk in page_dict.get("blocks", []):
                if blk.get("type") != 0:
                    continue
                for line in blk.get("lines", []):
                    spans = line.get("spans", [])
                    line_text = "".join(s.get("text", "") for s in spans).strip()
                    if not line_text:
                        continue
                    bbox_raw = line.get("bbox", [0, 0, 0, 0])
                    page_text_parts.append(line_text)
                    blocks.append(
                        TextBlock(
                            text=line_text,
                            page_number=page_idx + 1,
                            bbox={
                                "x": round(max(0.0, bbox_raw[0] / pw), 4),
                                "y": round(max(0.0, bbox_raw[1] / ph), 4),
                                "w": round(max(0.0, (bbox_raw[2] - bbox_raw[0]) / pw), 4),
                                "h": round(max(0.0, (bbox_raw[3] - bbox_raw[1]) / ph), 4),
                            },
                        )
                    )
            if page_text_parts:
                all_lines.extend(page_text_parts)
            else:
                # Scanned PDF page — render and attempt OCR fallback
                pix = page.get_pixmap(dpi=200)
                png_bytes = pix.tobytes("png")
                ocr_txt, ocr_blocks, eng, ocr_warns = _ocr_image_bytes(png_bytes, page_idx + 1)
                warnings.extend(ocr_warns)
                if ocr_txt:
                    engine_used = eng
                    all_lines.append(ocr_txt)
                    blocks.extend(ocr_blocks)

        page_count = len(doc)
        doc.close()
        return ExtractionResult(
            full_text="\n".join(all_lines),
            blocks=blocks,
            page_count=page_count,
            ocr_engine_used=engine_used if all_lines else "pymupdf_no_text",
            warnings=list(dict.fromkeys(warnings)),
            preprocessing_metadata={"pdf_pages": page_count},
        )

    # Image document
    enhanced_bytes, meta = enhance_image(data)
    ocr_txt, ocr_blocks, eng, warnings = _ocr_image_bytes(enhanced_bytes, 1)
    return ExtractionResult(
        full_text=ocr_txt,
        blocks=ocr_blocks,
        page_count=1,
        ocr_engine_used=eng,
        blur_score=meta["blur_score"],
        is_blurry=meta["is_blurry"],
        warnings=warnings,
        preprocessing_metadata=meta,
    )
