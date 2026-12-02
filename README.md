# 🌾 Yojana Mitra: Government Scheme Finder (Use Case 4)

A website with a **searchable scheme directory** and a **multilingual RAG chatbot**.
A farmer or citizen describes themselves in **English, Hindi, Marathi, Tamil, Telugu, Kannada, Bengali or Gujarati**, and the bot replies with matching schemes, the benefits, the **documents required**, and how to apply.

## Tech stack (all free / open source)
| Layer | Tool |
|---|---|
| Website | Plain HTML / CSS / JS |
| Backend API | FastAPI (Python) – `/api/chat`, `/api/schemes` |
| Knowledge base | `data/schemes.json` (17 central schemes) |
| Embeddings | sentence-transformers `paraphrase-multilingual-MiniLM-L12-v2` (understands Indian languages) |
| Vector DB | ChromaDB |
| LLM | Ollama + `qwen2.5:3b` (free, local) **or** OpenAI `gpt-4o-mini` |
| Packaging | Docker |

## How the RAG works
```
User question (any language) + profile form
        │
        ▼
 1. Embed question with multilingual model
 2. Search ChromaDB → top matching scheme chunks
 3. Eligibility filter (age / gender / rural-urban rules)
        │
        ▼
 4. Send schemes + question to LLM with the instruction "answer ONLY from this context, reply in <language>"
        │
        ▼
 Answer + source links shown in chat widget
```
If the LLM is not running, the bot still answers with a direct list from the database (offline fallback), so a demo never fails.

---

## Setup from scratch (Windows + VS Code)

### 1. Install the prerequisites
- **Python 3.10–3.12**: https://www.python.org/downloads/ (tick *"Add Python to PATH"*)
- **VS Code** + the *Python* extension
- **Ollama** (free LLM): https://ollama.com/download

### 2. Open the project
Unzip the folder → VS Code → *File → Open Folder* → select `gov-scheme-finder`.
Open a terminal: *Terminal → New Terminal*.

### 3. Create a virtual environment and install packages
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Mac / Linux
pip install -r requirements.txt
```
(First install takes a few minutes because it downloads PyTorch.)

### 4. Create your `.env`
```bash
copy .env.example .env          # Windows
# cp .env.example .env          # Mac / Linux
```

### 5. Pull the LLM (once)
In a new terminal:
```bash
ollama pull qwen2.5:3b
```
Ollama runs in the background automatically after install.

**Want to use OpenAI instead?** Edit `.env`:
```
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...your key...
```
(OpenAI gives better Hindi / Tamil / Marathi answers than a 3B local model.)

### 6. Build the vector index (Step 2 of the sheet)
```bash
python -m app.ingest
```
The first run downloads the embedding model (~470 MB). Run this again any time you edit `data/schemes.json`.

### 7. Start the server
```bash
uvicorn app.main:app --reload
```
Open **http://localhost:8000** → click 💬 → pick a language → chat.

API docs (to show your reviewer): **http://localhost:8000/docs**

---

## Demo script (for your submission)
1. Show the **directory**: search "pension", filter by *Farmers*.
2. Open chat, fill profile: Age 35, Farmer, Rural. Ask *"I have 1 acre land, what can I get?"*
3. Switch language to **हिंदी** → *"मैं 30 साल की महिला हूँ, गाँव में रहती हूँ, गैस कनेक्शन नहीं है"* → bot suggests Ujjwala and lists documents.
4. Tamil: *"நான் தெருவோர வியாபாரி, கடன் வேண்டும்"* → PM SVANidhi / Mudra.
5. Click **Ask bot** on any directory card.
6. Show `/docs` and explain the RAG flow diagram above.

## Project structure
```
gov-scheme-finder/
├── app/
│   ├── config.py     settings from .env
│   ├── ingest.py     chunk + embed + store in ChromaDB
│   ├── rag.py        retrieval + eligibility filter
│   ├── llm.py        prompt + Ollama / OpenAI call + fallback
│   └── main.py       FastAPI app (/api/chat, /api/schemes, website)
├── data/schemes.json knowledge base
├── web/              index.html, style.css, app.js (directory + chat widget)
├── requirements.txt
├── .env.example
└── Dockerfile
```

## Add more schemes
Add an object to `data/schemes.json` (same fields), then run `python -m app.ingest` again. You can add state schemes too (for example, Maharashtra's or Tamil Nadu's farmer schemes).

## Docker (optional, Step 6)
```bash
docker build -t yojana-mitra .
docker run -p 8000:8000 -e OLLAMA_URL=http://host.docker.internal:11434 yojana-mitra
```

## Troubleshooting
| Problem | Fix |
|---|---|
| Reply says "AI model is offline" | Ollama isn't running or the model isn't pulled → `ollama pull qwen2.5:3b`; or set OpenAI in `.env` |
| `Collection schemes does not exist` | Run `python -m app.ingest` first |
| Very slow replies | A 3B model on CPU takes 10–40 seconds per reply; try `qwen2.5:1.5b` or use OpenAI |
| `uvicorn` not found | Activate the venv: `.venv\Scripts\activate` |

> Scheme details are for guidance only. Always verify on the official site or https://www.myscheme.gov.in
