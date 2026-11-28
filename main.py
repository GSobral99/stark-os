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
    agent_list = "\n".join(f"- {k}: {desc}" for k, (desc, _) in AGENTS.items())
    prompt = (
        "You are Nick Fury, a router. Pick the right agent for the request:\n"
        f"{agent_list}\n\n"
        f"Request: {request}\n"
        "Reply ONLY with the agent name."
    )
    r = ollama.chat(model=MODEL, messages=[{"role": "user", "content": prompt}])
    answer = r.message.content.strip().lower()
    for name in AGENTS:  # tolerates answers like "jarvis." or "Agent: jarvis"
        if name in answer:
            return name
    return "edith"  # default


while True:
    request = console.input("[bold cyan]You > [/]")
    if request.strip().lower() in ("exit", "quit", "sair"):
        break
    agent = fury_route(request)
    console.print(f"[yellow]Fury → {agent.upper()}[/]")
    response = AGENTS[agent][1](request)
    console.print(f"[green]{agent.upper()}:[/] {response}")