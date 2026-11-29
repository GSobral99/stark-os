from rich.console import Console
from agents import jarvis, edith, ultron
from fury import route
from logger import log

console = Console()

AGENTS = {"jarvis": jarvis.run, "edith": edith.run, "ultron": ultron.run}
history = []

log.info("=== SESSION START ===")

while True:
    request = console.input("[bold cyan]You > [/]")
    if request.strip().lower() in ("exit", "quit", "sair"):
        log.info("=== SESSION END ===")
        break
    agent = route(request)
    console.print(f"[yellow]Fury → {agent.upper()}[/]")
    response = AGENTS[agent](request, history)
    log.info(f"RESPONSE | {agent} | {response[:300]!r}")
    console.print(f"[green]{agent.upper()}:[/] {response}")
    history += [
        {"role": "user", "content": request},
        {"role": "assistant", "content": response},
    ]
    history = history[-8:]