### DocWise (FlashMind) - AI-Powered Study Material Generator

DocWise is a Django web app that turns your documents (PDF, DOCX, TXT) into high‑quality study materials using OpenAI. Upload a file and get:

- Summary (overview, key points, key terms)
- Flashcards (question, answer, category, difficulty)
- Practice questions (MCQ, short answer, true/false with explanations)
- Research enhancements (for research papers)
- Downloadable Word document with the generated content

### Requirements

- Python 3.10+
- OpenAI API key

### Quickstart

1) Clone and install dependencies

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2) Configure environment

Set your OpenAI API key. You can either export it in your shell or place it in Django settings. The app reads the key from `flashmind/settings.py` via `settings.OPENAI_API_KEY`.

- Option A (recommended): use environment variable
```bash
export OPENAI_API_KEY="sk-..."
```
Then update `flashmind/settings.py` to read from the environment:
```python
import os
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
```

- Option B (current default): set the key directly in `flashmind/settings.py`
```python
OPENAI_API_KEY = "your_api_key_here"
```

3) Run database migrations and start the server

```bash
python manage.py migrate
python manage.py runserver
```

Visit `http://127.0.0.1:8000/`.

### Usage

- Home → Upload → Processing → Results
- Upload supported: PDF, DOC, DOCX, TXT (max 20MB)
- Choose a material type: General, Lecture, Textbook, Research, Other
- After processing, view the generated content and download a Word document

### Project Structure

- `core/views.py`: Upload, processing, generation, results, and download endpoints
- `core/openai_utils.py`: OpenAI client and generation logic (summary, flashcards, questions, study guide, research enhancements)
- `core/utils.py`: File validation and text extraction (pdfplumber, python-docx, python-magic)
- `core/models.py`: Models for `Document`, `GeneratedContent`, `DownloadableContent`
- `flashmind/settings.py`: Django settings; includes `OPENAI_API_KEY`
- `templates/`: UI templates (Bootstrap 5)

### Environment & API Key

- You must provide a valid OpenAI API key for generation to work.
- The OpenAI client is initialized in `core/openai_utils.py`:
  ```python
  from openai import OpenAI
  client = OpenAI(api_key=settings.OPENAI_API_KEY)
  ```
- If the key is missing or invalid, generation will fail.

### Dependencies (from `requirements.txt`)

```text
Django==5.2.5
openai>=1.30.0
tenacity>=8.0.0
pdfplumber==0.10.3
python-docx==0.8.11
python-magic==0.4.27
```

### Notes

- For production, set `DEBUG=False`, configure `ALLOWED_HOSTS`, static files, and secure secrets.
- The app uses retry/backoff via `tenacity` when calling OpenAI.
- Large documents are truncated to the first ~15,000 characters before sending to OpenAI.