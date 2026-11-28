import ollama
from tools.common import now_str

MODEL = "llama3.2:3b"
SYSTEM = (
    "You are E.D.I.T.H., an expert in researching and explaining knowledge. "
    "Provide clear explanations, using the user's spoken language. "
    "If you do not know the answer, state that you do not know."
)


def run(request: str, history: list | None = None) -> str:
    system = f"{SYSTEM}\nCurrent date and time: {now_str()}."
    messages = [{"role": "system", "content": system}]
    messages += history or []
    messages.append({"role": "user", "content": request})
    r = ollama.chat(model=MODEL, messages=messages)
    return r.message.content