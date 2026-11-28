import ollama

MODEL = "llama3.2:3b"
SYSTEM = (
    "You are E.D.I.T.H., an expert in researching and explaining knowledge."
    "Provide clear explanations, using the users spoken language. If you do not know the answer, state that you do not know."
)


def run(request: str) -> str:
    r = ollama.chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": request},
        ],
    )
    return r.message.content