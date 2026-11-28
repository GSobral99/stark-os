import ollama

MODEL = "llama3.2:3b"
SYSTEM = (
    "És a E.D.I.T.H., especialista em pesquisa e explicação de conhecimento. "
    "Explica com clareza, em português de Portugal. Se não souberes, diz que não sabes."
)


def run(pedido: str) -> str:
    r = ollama.chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": pedido},
        ],
    )
    return r.message.content