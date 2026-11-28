import ollama
from rich.console import Console
from agents import jarvis, edith

console = Console()
MODEL = "llama3.2:3b"

AGENTS = {
    "jarvis": ("Automation, files, folders, tasks, operating system.", jarvis.run),
    "edith": ("Research, documents, explaining knowledge.", edith.run),
}


def fury_route(request: str) -> str:
    prompt = (
        "You are a router. Reply with ONE word: jarvis or edith.\n"
        "jarvis = ONLY when the user wants to create, list or find files/folders on the computer.\n"
        "edith = everything else (questions, explanations, general knowledge, chat).\n\n"
        "Examples:\n"
        "Create a folder for my photos -> jarvis\n"
        "What files do I have? -> jarvis\n"
        "Where is that folder? -> jarvis\n"
        "Read the file test.txt -> jarvis\n"
        "What time is it? -> jarvis\n"
        "What is today's date? -> jarvis\n"
        "What is a RAG file? -> edith\n"
        "How does an embedding work? -> edith\n"
        "What is your knowledge cutoff? -> edith\n\n"
        f"Request: {request} ->"
    )
    r = ollama.chat(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        options={"temperature": 0},
    )
    answer = r.message.content.strip().lower()
    for name in AGENTS:
        if name in answer:
            return name
    return "edith"


while True:
    request = console.input("[bold cyan]You > [/]")
    if request.strip().lower() in ("exit", "quit", "sair"):
        break
    agent = fury_route(request)
    console.print(f"[yellow]Fury → {agent.upper()}[/]")
    response = AGENTS[agent][1](request)
    console.print(f"[green]{agent.upper()}:[/] {response}")