"""
Generation part of RAG: send the retrieved schemes + question to an LLM.
Supports Ollama (free, local) and OpenAI / any OpenAI-compatible API (Gemini, Groq).
If no LLM is reachable, returns None and the API falls back to a plain listing.
"""
import requests

from app.config import (LLM_PROVIDER, OLLAMA_MODEL, OLLAMA_URL,
                        OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL)

LANGUAGES = {
    "en": "English", "hi": "Hindi", "mr": "Marathi", "ta": "Tamil",
    "te": "Telugu", "kn": "Kannada", "bn": "Bengali", "gu": "Gujarati",
}

SYSTEM_PROMPT = """You are "Yojana Mitra", a friendly assistant that helps Indian citizens and farmers find government schemes.

RULES:
- Answer ONLY using the schemes given in CONTEXT. Never invent schemes, amounts or rules.
- If the user hasn't told you enough to judge eligibility (e.g. age, occupation, rural/urban, land, income, gender), ask 1-2 short follow-up questions first, then suggest likely schemes.
- For each matching scheme give: name, why it fits the user, main benefit, documents required, and how to apply.
- If nothing in CONTEXT fits, say so honestly and suggest checking https://www.myscheme.gov.in
- Keep it simple, short and use bullet points. Users may have low literacy.
- ALWAYS reply in {language}. Keep scheme names in English in brackets so they can be searched.
- End with: "Please confirm details on the official website before applying."
"""


def build_context(schemes: list[dict]) -> str:
    blocks = []
    for s in schemes:
        blocks.append(
            f"### {s['name']}\n"
            f"For: {s['for_whom']}\n"
            f"Benefits: {s['benefits']}\n"
            f"Eligibility: {s['eligibility']}\n"
            f"Documents: {', '.join(s['documents'])}\n"
            f"How to apply: {s['how_to_apply']}\n"
            f"Official link: {s['link']}"
        )
    return "\n\n".join(blocks)


def generate(question: str, schemes: list[dict], history: list[dict],
             profile_text: str, lang: str = "en") -> str | None:
    language = LANGUAGES.get(lang, "English")
    messages = [{"role": "system", "content": SYSTEM_PROMPT.format(language=language)}]
    messages += history[-6:]  # last few turns so the bot remembers follow-up answers
    messages.append({
        "role": "user",
        "content": f"CONTEXT:\n{build_context(schemes)}\n\n{profile_text}\n\nQUESTION: {question}",
    })

    try:
        if LLM_PROVIDER == "openai" and OPENAI_API_KEY:
            from openai import OpenAI
            client = OpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_BASE_URL)
            r = client.chat.completions.create(model=OPENAI_MODEL, messages=messages, temperature=0.2)
            return r.choices[0].message.content

        if LLM_PROVIDER == "ollama":
            r = requests.post(f"{OLLAMA_URL}/api/chat", timeout=180, json={
                "model": OLLAMA_MODEL, "messages": messages, "stream": False,
                "options": {"temperature": 0.2},
            })
            r.raise_for_status()
            return r.json()["message"]["content"]
    except Exception as e:  # LLM down / no key / model not pulled
        print(f"[llm] {LLM_PROVIDER} failed: {e}")
    return None


def fallback_answer(schemes: list[dict]) -> str:
    """Used when no LLM is available - still a useful answer straight from the data."""
    if not schemes:
        return "Sorry, I couldn't find a matching scheme. Please check https://www.myscheme.gov.in"
    lines = ["Here are schemes that may match you:\n"]
    for s in schemes:
        lines.append(f"**{s['name']}**\n- Benefit: {s['benefits']}\n"
                     f"- Documents: {', '.join(s['documents'])}\n- Apply: {s['how_to_apply']}\n")
    lines.append("_(AI model is offline, so this is a direct list from the scheme database.)_")
    return "\n".join(lines)