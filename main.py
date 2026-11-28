import ollama
from rich.console import Console
from agents import jarvis, edith

console = Console()
MODEL = "llama3.2:3b"

AGENTES = {
    "jarvis": ("Automação, ficheiros, pastas, tarefas, sistema operativo.", jarvis.run),
    "edith": ("Pesquisa, documentos, explicar conhecimento.", edith.run),
}


def fury_route(pedido: str) -> str:
    lista = "\n".join(f"- {k}: {desc}" for k, (desc, _) in AGENTES.items())
    prompt = (
        "És o Nick Fury, um router. Escolhe o agente certo:\n"
        f"{lista}\n\n"
        f"Pedido: {pedido}\n"
        "Responde APENAS com o nome do agente."
    )
    r = ollama.chat(model=MODEL, messages=[{"role": "user", "content": prompt}])
    nome = r.message.content.strip().lower()
    return nome if nome in AGENTES else "edith"


while True:
    pedido = console.input("[bold cyan]Tu > [/]")
    if pedido in ("sair", "exit"):
        break
    agente = fury_route(pedido)
    console.print(f"[yellow]Fury → {agente.upper()}[/]")
    resposta = AGENTES[agente][1](pedido)
    console.print(f"[green]{agente.upper()}:[/] {resposta}")