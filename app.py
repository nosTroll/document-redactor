import streamlit as st
import fitz  # PyMuPDF
from PIL import Image, ImageDraw
import io
import os
import re
from pdf2image import convert_from_bytes
import pytesseract
from pytesseract import Output

st.set_page_config(
    page_title="Document Redactor",
    page_icon="🔒",
    layout="wide"
)

st.title("🔒 Document Redactor")
st.markdown(
    "Upload a PDF (text-searchable or scanned), specify words/names to redact, "
    "preview the changes, and download the redacted file once you approve it."
)

# Sidebar
with st.sidebar:
    st.header("Redaction Settings")
    words_input = st.text_area(
        "Words / names to redact (one per line or comma-separated)",
        height=150,
        placeholder="John Doe\nJane Smith\nSSN\n123-45-6789"
    )
    case_sensitive = st.checkbox("Case sensitive", value=False)
    whole_words = st.checkbox("Match whole words only", value=True)
    use_ocr = st.checkbox(
        "Force OCR mode (recommended for scanned / image PDFs)",
        value=False,
        help="Enable if the PDF has little selectable text. Slower but works on pure scans."
    )
    redaction_color = st.color_picker("Redaction box color", "#000000")
    st.markdown("---")
    st.caption("Always review the preview carefully before downloading.")

def parse_words(text: str) -> list[str]:
    if not text or not text.strip():
        return []
    parts = re.split(r'[\n,]+', text)
    return [p.strip() for p in parts if p.strip()]

def is_text_pdf(doc: fitz.Document) -> bool:
    total_chars = 0
    for page in doc:
        total_chars += len(page.get_text().strip())
        if total_chars > 80:
            return True
    return total_chars > 20

def redact_text_pdf(doc: fitz.Document, words: list[str], case_sensitive: bool, color: tuple) -> None:
    flags = 0 if case_sensitive else fitz.TEXT_IGNORECASE
    for page in doc:
        for word in words:
            areas = page.search_for(word, flags=flags)
            for area in areas:
                page.add_redact_annot(area, fill=color)
        page.apply_redactions()

def redact_with_ocr(pdf_bytes: bytes, words: list[str], case_sensitive: bool, whole_words: bool, color_rgb: tuple) -> bytes:
    images = convert_from_bytes(pdf_bytes, dpi=200)
    output_pdf = fitz.open()

    for img in images:
        ocr_data = pytesseract.image_to_data(img, output_type=Output.DICT)
        img_rgba = img.convert("RGBA")
        draw = ImageDraw.Draw(img_rgba)

        n_boxes = len(ocr_data["text"])
        for i in range(n_boxes):
            text = ocr_data["text"][i].strip()
            if not text:
                continue
            try:
                conf = int(ocr_data["conf"][i])
            except Exception:
                conf = 0
            if conf < 35:
                continue

            matched = False
            for word in words:
                if case_sensitive:
                    if whole_words:
                        matched = (text == word)
                    else:
                        matched = (word in text)
                else:
                    if whole_words:
                        matched = (text.lower() == word.lower())
                    else:
                        matched = (word.lower() in text.lower())
                if matched:
                    break

            if matched:
                x = ocr_data["left"][i]
                y = ocr_data["top"][i]
                w = ocr_data["width"][i]
                h = ocr_data["height"][i]
                pad = 3
                draw.rectangle(
                    [x - pad, y - pad, x + w + pad, y + h + pad],
                    fill=(*color_rgb, 255)
                )

        img_rgb = img_rgba.convert("RGB")
        img_buf = io.BytesIO()
        img_rgb.save(img_buf, format="PDF", resolution=200.0)
        img_buf.seek(0)
        page_pdf = fitz.open(stream=img_buf.read(), filetype="pdf")
        output_pdf.insert_pdf(page_pdf)
        page_pdf.close()

    result = output_pdf.tobytes()
    output_pdf.close()
    return result

# Main area
uploaded_file = st.file_uploader("Upload a PDF document", type=["pdf"])

if uploaded_file is not None:
    words = parse_words(words_input)
    if not words:
        st.warning("Enter at least one word or name to redact in the sidebar.")
    else:
        pdf_bytes = uploaded_file.getvalue()
        st.success(f"Loaded **{uploaded_file.name}** ({len(pdf_bytes)/1024:.1f} KB)")

        if st.button("🔍 Process & Preview Redactions", type="primary", use_container_width=True):
            with st.spinner("Working... OCR on multi-page scans can take 30–90 seconds."):
                try:
                    hex_color = redaction_color.lstrip("#")
                    color_rgb = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
                    color_fitz = (color_rgb[0]/255, color_rgb[1]/255, color_rgb[2]/255)

                    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
                    needs_ocr = use_ocr or (not is_text_pdf(doc))

                    if needs_ocr:
                        st.info("Running in OCR / image mode.")
                        redacted_bytes = redact_with_ocr(
                            pdf_bytes, words, case_sensitive, whole_words, color_rgb
                        )
                    else:
                        st.info("Running fast text-search redaction.")
                        redact_text_pdf(doc, words, case_sensitive, color_fitz)
                        redacted_bytes = doc.tobytes()
                    doc.close()

                    st.session_state["redacted_bytes"] = redacted_bytes
                    st.session_state["original_name"] = uploaded_file.name
                    st.session_state["words_used"] = words
                    st.rerun()
                except Exception as e:
                    st.error(f"Processing failed: {e}")
                    st.exception(e)

        if "redacted_bytes" in st.session_state:
            st.subheader("Preview")
            st.caption("Black (or your chosen color) boxes show redacted regions. Scroll through pages.")

            try:
                preview_imgs = convert_from_bytes(
                    st.session_state["redacted_bytes"],
                    dpi=110,
                    first_page=1,
                    last_page=8
                )
                for idx, img in enumerate(preview_imgs):
                    st.image(img, caption=f"Page {idx + 1}", use_container_width=True)
                if len(preview_imgs) >= 8:
                    st.info("Preview limited to first 8 pages.")
            except Exception as e:
                st.warning(f"Could not generate image preview: {e}")

            st.markdown("---")
            st.subheader("Approve & Download")
            approved = st.checkbox(
                "I have reviewed the redactions and approve this file for download.",
                key="approve"
            )

            if approved:
                orig = st.session_state.get("original_name", "document.pdf")
                base = os.path.splitext(orig)[0]
                out_name = f"{base}_REDACTED.pdf"
                st.download_button(
                    label="⬇️ Download Redacted PDF",
                    data=st.session_state["redacted_bytes"],
                    file_name=out_name,
                    mime="application/pdf",
                    type="primary",
                    use_container_width=True
                )
            else:
                st.info("Check the box above to enable the download button.")
else:
    st.info("Upload a PDF to begin.")

st.markdown("---")
st.caption(
    "Powered by Streamlit • PyMuPDF • Tesseract OCR. "
    "For pure scanned documents, enable **Force OCR mode**. "
    "Always verify redactions before sharing sensitive files."
)
