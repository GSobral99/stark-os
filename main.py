import time

import chain
import commands
import ui
from agents import jarvis, edith, ultron, friday
from fury import route_info
from logger import log
from tools import memory

AGENTS = {
    "jarvis": jarvis.run,
    "edith": edith.run,
    "ultron": ultron.run,
    "friday": friday.run,
}
history = []

log.info("=== SESSION START ===")
ui.banner()

while True:
    try:
        request = ui.console.input("[bold cyan]You > [/]")
    except (KeyboardInterrupt, EOFError):
        break
    if not request.strip():
        continue
    if request.strip().lower() in ("exit", "quit", "sair"):
        break

    reply = commands.handle(request)
    if reply is not None:
        log.info(f"COMMAND | {request!r} -> {reply!r}")
        ui.fury_says(reply)
        continue

    facts = memory.facts_block()
    started = time.perf_counter()
    try:
        topic = chain.match(request)
        if topic:
            label = "EDITH + ULTRON"
            ui.route_chain(topic)
            with ui.thinking("edith") as status:
                steps = chain.run(
                    request, topic, progress=lambda a: status.update(ui.working_text(a))
                )
            total = time.perf_counter() - started
            for i, (agent, text) in enumerate(steps):
                ui.agent_panel(agent, text, total if i == len(steps) - 1 else None)
            response = "\n\n".join(f"{a.upper()}: {t}" for a, t in steps)
        else:
            label, how = route_info(request)
            ui.route_line(label, how)
            if label == "edith":
                with ui.answering(label) as show:
                    response = edith.run(request, history, facts=facts, on_text=show)
            else:
                with ui.thinking(label):
                    response = AGENTS[label](request, history, facts=facts)
            ui.agent_panel(label, response, time.perf_counter() - started)
            ui.web_excerpts(edith.take_excerpts())
    except KeyboardInterrupt:
        ui.fury_says("Cancelled.")
        continue
    except Exception as e:
        log.error(f"ERROR | {request!r} | {type(e).__name__}: {e}")
        ui.error(f"{type(e).__name__}: {e}")
        continue

    log.info(f"RESPONSE | {label} | {response[:300]!r}")
    memory.save_message("user", request)
    memory.save_message("assistant", response, label)
    history += [
        {"role": "user", "content": request},
        {"role": "assistant", "content": response},
    ]
    history = history[-8:]

log.info("=== SESSION END ===")
ui.console.print("[dim]Session ended.[/]")