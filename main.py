from rich.console import Console

import chain
import commands
from agents import jarvis, edith, ultron, friday
from fury import route
from logger import log
from tools import memory

console = Console()

AGENTS = {"jarvis": jarvis.run, "edith": edith.run, "ultron": ultron.run, "friday": friday.run}
PRELOAD = 0  # mensagens da sessão anterior a carregar (0 = começar limpo)
history = memory.recent_messages(PRELOAD)

log.info("=== SESSION START ===")

while True:
    request = console.input("[bold cyan]You > [/]")
    if request.strip().lower() in ("exit", "quit", "sair"):
        log.info("=== SESSION END ===")
        break

    reply = commands.handle(request)
    if reply is not None:
        log.info(f"COMMAND | {request!r} -> {reply!r}")
        console.print(f"[magenta]Fury:[/] {reply}")
        continue

    facts = memory.facts_block()

    topic = chain.match(request)
    if topic:
        label = "EDITH + ULTRON"
        console.print(f"[yellow]Fury → EDITH → ULTRON (chain: {topic})[/]")
        response = chain.run(request, topic)
    else:
        label = route(request)
        console.print(f"[yellow]Fury → {label.upper()}[/]")
        response = AGENTS[label](request, history, facts=facts)

    log.info(f"RESPONSE | {label} | {response[:300]!r}")
    console.print(f"[green]{label.upper()}:[/] {response}")

    memory.save_message("user", request)
    memory.save_message("assistant", response, label)
    history += [
        {"role": "user", "content": request},
        {"role": "assistant", "content": response},
    ]
    history = history[-8:]