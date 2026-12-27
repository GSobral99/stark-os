from contextlib import contextmanager
from urllib.parse import urlsplit

from rich.console import Console, Group
from rich.live import Live
from rich.markdown import Markdown
from rich.panel import Panel
from rich.segment import Segment, Segments
from rich.spinner import Spinner
from rich.text import Text

console = Console()

STYLES = {
    "fury": "yellow",
    "jarvis": "cyan",
    "edith": "magenta",
    "ultron": "red",
    "friday": "green",
}


def style_of(agent: str) -> str:
    return STYLES.get(agent.lower(), "white")


def banner() -> None:
    names = Text(justify="center")
    for i, (name, color) in enumerate(list(STYLES.items())[1:]):
        if i:
            names.append("  ·  ", style="dim")
        names.append(name.upper(), style=f"bold {color}")
    body = Group(
        Text("S.T.A.R.K.", style="bold yellow", justify="center"),
        Text("Local multi-agent system", style="dim", justify="center"),
        Text(""),
        names,
        Text(""),
        Text(
            "for your PDFs, say so: \"in my documents, ...\"",
            style="dim",
            justify="center",
        ),
        Text(
            "remember that <fact>  ·  /facts  ·  /forget <id>  ·  exit",
            style="dim",
            justify="center",
        ),
    )
    console.print(Panel(body, border_style="yellow", padding=(1, 2)))


def fury_says(text: str) -> None:
    console.print(Text.assemble(("Fury: ", "bold yellow"), text))


def route_line(agent: str, how: str) -> None:
    console.print(
        Text.assemble(
            ("Fury", "bold yellow"),
            " → ",
            (agent.upper(), f"bold {style_of(agent)}"),
            (f"  ({how})", "dim"),
        )
    )


def route_chain(topic: str) -> None:
    console.print(
        Text.assemble(
            ("Fury", "bold yellow"),
            " → ",
            ("EDITH", "bold magenta"),
            " → ",
            ("ULTRON", "bold red"),
            (f"  (chain: {topic})", "dim"),
        )
    )


def working_text(agent: str) -> str:
    return f"[{style_of(agent)}]{agent.upper()} is working...[/]"


@contextmanager
def thinking(agent: str):
    with console.status(working_text(agent), spinner="dots") as status:
        yield status


def _tail(text: str) -> Segments:
    """The last lines of the answer that fit in the terminal (a taller live panel breaks)."""
    options = console.options.update(width=max(console.width - 4, 1))
    lines = console.render_lines(Markdown(text), options)[-max(console.height - 4, 1):]
    return Segments([s for line in lines for s in (*line, Segment.line())])


@contextmanager
def answering(agent: str):
    """Spinner until the first text, then a panel that grows. Yields the function that
    receives the text so far. It disappears at the end: agent_panel prints the final answer."""
    spinner = Spinner("dots", working_text(agent))
    color = style_of(agent)
    text = ""

    def show(so_far: str) -> None:
        nonlocal text
        text = so_far

    def render():
        if not text.strip():
            return spinner
        return Panel(
            _tail(text),
            title=Text(agent.upper(), style=f"bold {color}"),
            title_align="left",
            border_style=color,
        )

    with Live(console=console, get_renderable=render, refresh_per_second=8, transient=True):
        yield show


def agent_panel(agent: str, text: str, elapsed: float | None = None) -> None:
    color = style_of(agent)
    # só a EDITH usa Markdown; nos outros o texto tem de aparecer tal como está
    body = Markdown(text) if agent.lower() == "edith" else Text(text)
    console.print(
        Panel(
            body,
            title=Text(agent.upper(), style=f"bold {color}"),
            title_align="left",
            subtitle=f"{elapsed:.1f}s" if elapsed is not None else None,
            subtitle_align="right",
            border_style=color,
        )
    )


def tool_call(name: str, args: dict, result) -> None:
    shown = ", ".join(f"{k}={repr(v)[:40]}" for k, v in args.items())
    outcome = str(result)[:120].replace("\n", " | ")
    console.print(
        Panel(
            Group(
                Text.assemble((name, "bold"), f"({shown})"),
                Text(f"→ {outcome}", style="dim"),
            ),
            title=Text("tool", style="dim"),
            title_align="left",
            border_style="dim",
            padding=(0, 1),
        )
    )

def web_notice(query: str) -> None:
    console.print(Text(f"Sending to Tavily (external service): {query}", style="dim"))


def web_excerpts(excerpts: list[tuple[str, str]]) -> None:
    """Plain text on purpose: this is untrusted content copied from web pages."""
    if not excerpts:
        return
    body = Text()
    for i, (url, text) in enumerate(excerpts, 1):
        if i > 1:
            body.append("\n")
        body.append(f"[{i}] {urlsplit(url).netloc or url}\n", style="bold")
        body.append(f"    {text or '(no text)'}", style="dim")
    console.print(
        Panel(
            body,
            title=Text("what the sources say", style="dim"),
            title_align="left",
            border_style="dim",
        )
    )


def error(message: str) -> None:
    console.print(
        Panel(
            Text(message),
            title=Text("error", style="bold"),
            title_align="left",
            border_style="orange3",
        )
    )