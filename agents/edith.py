import ollama
from logger import log
from tools.common import now_str
from tools.rag import search

MODEL = "llama3.2:3b"
MAX_BEST = 0.51
SYSTEM = (
    "You are E.D.I.T.H., an expert in researching and explaining knowledge. "
    "Provide clear explanations, using the user's language. "
    "If you do not know the answer, state that you do not know."
    "Facts about the user listed in this prompt count as things you know."
)

def explain(topic: str, request: str) -> str:
    system = (
        "You help a code reviewer. In at most 4 short lines, say what to look for in "
        "SOURCE CODE to detect the given vulnerability. Mention concrete code patterns "
        "(functions, string operations). Never say you don't know. "
        "Reply in the same language as the user's request."
    )
    r = ollama.chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": f"Request: {request}\nVulnerability: {topic}"},
        ],
        options={"temperature": 0, "num_predict": 150},
    )
    return r.message.content

def run(request: str, history: list | None = None, use_docs: bool = True, facts: str = "") -> str:
    hits = search(request)
    for h in hits:
        log.info(f"RAG | {h['source']} p{h['page']} | distance={h['distance']:.3f}")

    if hits and hits[0]["distance"] <= MAX_BEST:
        hits = [h for h in hits if h["distance"] <= hits[0]["distance"] + 0.1]
    else:
        hits = []  # nada relevante: responde sem documentos

    system = f"{SYSTEM}\nCurrent date and time: {now_str()}.{facts}"
    if hits:
        context = "\n\n".join(
            f"[{h['source']}, p.{h['page']}]\n{h['text']}" for h in hits
        )
        system += (
                "\n\nBelow are excerpts from the user's documents. "
                "If they help answer the question, use them and cite as [file, p.N]. "
                "If they are not relevant, ignore them completely and answer from your "
                "own knowledge, without mentioning the documents.\n\n" + context
        )

    messages = [{"role": "system", "content": system}]
    messages += history or []
    messages.append({"role": "user", "content": request})
    r = ollama.chat(model=MODEL, messages=messages, options={"temperature": 0})
    answer = r.message.content
    if hits:
        sources = sorted({f"{h['source']} p.{h['page']}" for h in hits})
        answer += "\n\nSources: " + ", ".join(sources)
    return answer