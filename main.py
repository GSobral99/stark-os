import ollama
from rich.console import Console

console = Console()
MODEL = "llama3.2:3b"

AGENTES = {
    "jarvis": "Automação, ficheiros, tarefas, sistema operativo.",
    "edith": "Pesquisa, documentos, explicar conhecimento.",
}


def fury_route(pedido: str) -> str:
    lista = "\n".join(f"- {k}: {v}" for k, v in AGENTES.items())
    prompt = (
        "És o Nick Fury, um router. Escolhe o agente certo:\n"
        f"{lista}\n\n"
        f"Pedido: {pedido}\n"
        "Responde APENAS com o nome do agente."
    )
    r = ollama.chat(model=MODEL, messages=[{"role": "user", "content": prompt}])
    nome = r["message"]["content"].strip().lower()
    return nome if nome in AGENTES else "edith"


def run_agent(nome: str, pedido: str) -> str:
    system = f"És o {nome.upper()}. Área: {AGENTES[nome]} Responde em português de Portugal."
    r = ollama.chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": pedido},
        ],
    )
    return r["message"]["content"]


while True:
    pedido = console.input("[bold cyan]Tu > [/]")
    if pedido in ("sair", "exit"):
        break
    agente = fury_route(pedido)
    console.print(f"[yellow]Fury → {agente.upper()}[/]")
    console.print(f"[green]{agente.upper()}:[/] {run_agent(nome=agente, pedido=pedido)}")