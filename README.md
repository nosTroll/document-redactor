# 🔒 Document Redactor

A free web app that lets you upload a PDF, redact names/words, preview the result, and download the cleaned file.

Works with both normal text PDFs and scanned documents (OCR).

## Live Demo
(After you deploy it, put your Streamlit Cloud link here)

## Features
- Upload any PDF
- Enter words/names to redact
- Preview redacted pages
- Approve before downloading
- Text search (fast) + OCR mode for scans
- Custom redaction color

---

## Deploy for free on Streamlit Community Cloud

### Step-by-step:

1. **Create a GitHub account** (if you don’t have one) → https://github.com

2. **Create a new repository**
   - Click “New repository”
   - Name it something like `document-redactor`
   - Make it **Public**
   - Click Create repository

3. **Upload the files**
   - In your new repo, click “Add file” → “Upload files”
   - Upload these 4 files:
     - `app.py`
     - `requirements.txt`
     - `packages.txt`
     - `README.md`
   - Click “Commit changes”

4. **Deploy on Streamlit Cloud**
   - Go to https://share.streamlit.io
   - Sign in with your GitHub account
   - Click “New app”
   - Select your repository (`document-redactor`)
   - Main file path: `app.py`
   - Click “Deploy”

5. Wait 1–2 minutes. Streamlit will give you a public link like:
   `https://yourname-document-redactor.streamlit.app`

That’s it! Share the link with anyone.

---

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Notes
- OCR (scanned documents) requires the system packages in `packages.txt`. Streamlit Cloud usually installs them.
- Always review the preview before downloading sensitive documents.
