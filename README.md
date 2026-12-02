# 🌾 Yojana Mitra
Multilingual government scheme finder with a RAG chatbot for farmers and citizens.

**Live demo:** https://yojana-mitra-55t9.onrender.com (API docs: https://yojana-mitra-55t9.onrender.com/docs)

## About the project
India has hundreds of government schemes for farmers, women, students, workers and small businesses, but many people don't know which ones they qualify for or what documents to bring. Yojana Mitra lets a user describe themselves in their own language and get back the schemes that match, with the benefits, required documents and how to apply.

This is **Use Case 4: Government scheme finder (farmers / citizens)**. It has two parts:

- **Website:** a searchable scheme directory with category filters.
- **Chatbot:** a multilingual RAG assistant that asks eligibility questions and answers only from the scheme database.

The chatbot supports **English, Hindi, Marathi, Tamil, Telugu, Kannada, Bengali and Gujarati**. A user can also fill an optional quick profile (age, gender, occupation, rural/urban, state, category, income) to get better matches.

## How it works (RAG flow)
1. **Index:** each scheme in `data/schemes.json` is split into three chunks (overview, eligibility, documents and how to apply), turned into embeddings, and stored in ChromaDB.
2. **Retrieve:** the user's question and profile are embedded with the same model, and ChromaDB returns the closest chunks. Because the embedding model is multilingual, a question in Hindi or Tamil still finds the right English scheme text.
3. **Filter:** schemes the user clearly can't qualify for are removed using simple rules (age limits, gender, rural/urban).
4. **Generate:** the top matching schemes and the question go to the LLM, which is told to answer only from that context and to reply in the selected language.
5. **Fallback:** if the LLM is unavailable, the API still returns the matching schemes straight from the database, so the demo never breaks.

## Architecture
| Part | File / folder | What it does |
|---|---|---|
| Knowledge base | `data/schemes.json` | 17 central government schemes with benefits, eligibility, documents, how to apply, official link |
| Indexing | `app/ingest.py` | Chunks schemes, creates embeddings, stores them in ChromaDB |
| Embeddings | `app/embeddings.py` | Local sentence-transformers model, or Gemini embeddings API when deployed |
| Retrieval | `app/rag.py` | Vector search plus eligibility filter |
| Generation | `app/llm.py` | Prompt, LLM call (Ollama / OpenAI / Gemini) and offline fallback |
| Backend | `app/main.py` | FastAPI: `/api/chat`, `/api/schemes`, `/api/health`; also serves the website |
| Frontend | `web/` | HTML/CSS/JS: scheme directory and chat widget |
| Config | `app/config.py`, `.env` | Chooses embedding and LLM providers |
| Deployment | `render.yaml`, `requirements-deploy.txt` | Render free web service |

In the live demo, one Python service on Render runs the backend and also serves the website.

## Tech stack
| Layer | Tool |
|---|---|
| Website | Plain HTML, CSS, JavaScript |
| Backend / API | FastAPI (Python) |
| Vector database | ChromaDB |
| Embeddings (local) | sentence-transformers `paraphrase-multilingual-MiniLM-L12-v2` |
| Embeddings (deployed) | Google Gemini `gemini-embedding-001` |
| LLM (local) | Ollama with `qwen2.5:3b` |
| LLM (deployed) | Google Gemini Flash (OpenAI-compatible API) |
| Hosting | Render (free tier) |
| Packaging | Docker (optional) |

## Schemes covered
| Category | Schemes |
|---|---|
| Farmers | PM-KISAN, PMFBY (crop insurance), Kisan Credit Card, PM Kisan Maan-Dhan, Soil Health Card |
| Housing | PMAY-Gramin |
| Health | Ayushman Bharat PM-JAY |
| Women & Girls | PM Ujjwala Yojana, Sukanya Samriddhi Yojana |
| Insurance & Pension | PMJJBY, PMSBY, Atal Pension Yojana |
| Business & Jobs | PM MUDRA, Stand-Up India, PM SVANidhi, PM Vishwakarma |
| Education | National Scholarship Portal scholarships |

New schemes can be added to `data/schemes.json`; then rerun `python -m app.ingest`.

## Limits
This is a demo and a guidance tool, not an official government service. Scheme details were collected from public sources and can change, so users should always confirm on the official scheme website or https://www.myscheme.gov.in before applying. The eligibility filter only checks simple rules (age, gender, rural/urban); final eligibility is decided by the government department. The prototype has no user accounts and does not store chat history.

## Setup (local)
Requires Python 3.10–3.12.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

**Option A: fully free and open source (Ollama)**
Install Ollama from https://ollama.com, then:
```powershell
ollama pull qwen2.5:3b
```
Keep `EMBED_PROVIDER=local` and `LLM_PROVIDER=ollama` in `.env`.

**Option B: Google Gemini (same as the live demo)**
Get a free key at https://aistudio.google.com/apikey and set these in `.env`:
```
EMBED_PROVIDER=api
EMBED_API_KEY=your-gemini-key
LLM_PROVIDER=openai
OPENAI_API_KEY=your-gemini-key
OPENAI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
OPENAI_MODEL=gemini-flash-latest
```

**Build the index and run:**
```powershell
python -m app.ingest
uvicorn app.main:app --reload
```
Open http://localhost:8000. API docs are at http://localhost:8000/docs.

## Live demo
- Website and chatbot (one link): https://yojana-mitra-55t9.onrender.com
- API docs: https://yojana-mitra-55t9.onrender.com/docs
- Health check: https://yojana-mitra-55t9.onrender.com/api/health

The website and API run together as one Python web service on Render's free plan, deployed from `render.yaml`. Because Render's free plan has only 512 MB RAM, the deployed version uses Gemini for embeddings and answers instead of local models. The vector index is built during each deploy. The first request after the site has been idle can take about a minute while the service wakes up. This is a demo, not a production deployment.

## Try it
- *"I am a small farmer with 1 acre land in Maharashtra"*
- *"मैं 30 साल की महिला हूँ, गाँव में रहती हूँ, गैस कनेक्शन नहीं है"* (Hindi)
- *"நான் தெருவோர வியாபாரி, கடன் வேண்டும்"* (Tamil)
- *"Pension schemes for a 35-year-old daily wage worker"*
- Click **Ask bot** on any scheme card in the directory.

## API
| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/schemes` | All schemes (used by the directory) |
| POST | `/api/chat` | Body: `message`, `language`, optional `profile` and `history`. Returns `answer`, `llm`, `sources` |
| GET | `/api/health` | Service status |