from rich.console import Console
from agents import jarvis, edith, ultron
import chain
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

    topic = chain.match(request)
    if topic:
        label = "EDITH + ULTRON"
        console.print(f"[yellow]Fury → EDITH → ULTRON (chain: {topic})[/]")
        response = chain.run(request, topic)
    else:
        label = route(request)
        console.print(f"[yellow]Fury → {label.upper()}[/]")
        response = AGENTS[label](request, history)

    log.info(f"RESPONSE | {label} | {response[:300]!r}")
    console.print(f"[green]{label.upper()}:[/] {response}")
    history += [
        {"role": "user", "content": request},
        {"role": "assistant", "content": response},
    ]
    history = history[-8:]