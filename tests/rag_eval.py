from rich.console import Console
from rich.table import Table

from agents.edith import MAX_BEST
from tools.rag import search

CASES = [
    # --- sobre os documentos ---
    ("When do I need to deliver my project report?", True),
    ("When are the project presentations?", True),
    ("Quando é a entrega do relatório do projeto?", True),
    ("Quando são as apresentações dos projetos?", True),
    ("What is this course about?", True),
    ("What are the deadlines?", True),
    ("Explain how SPF works", True),
    ("Explica-me como funciona o SPF", True),
    ("What does the course say about agents?", True),
    ("De que fala o capítulo sobre mensagens?", True),
    # --- sem relação ---
    ("What is the capital of Australia?", False),
    ("Who created Python?", False),
    ("How many days are in a leap year?", False),
    ("Qual é a capital de França?", False),
    ("Quem escreveu Os Lusíadas?", False),
    ("What is the boiling point of water?", False),
    ("Explain how photosynthesis works", False),
    ("Como se cozinha arroz?", False),
    ("Tell me a fun fact about octopuses", False),
    ("Quantos dias tem um ano bissexto?", False),
]

console = Console()


def main():
    rows = []
    for q, expected in CASES:
        hits = search(q)
        if not hits:
            console.print("[red]The database is empty. Run: python ingest.py[/]")
            return
        rows.append((q, expected, hits[0]["distance"]))

    table = Table()
    table.add_column("Question")
    table.add_column("Docs?")
    table.add_column("Best dist", justify="right")
    table.add_column("Decision")
    table.add_column("")

    ok_count = 0
    for q, expected, d in rows:
        decision = d <= MAX_BEST
        ok = decision == expected
        ok_count += ok
        table.add_row(
            q,
            "yes" if expected else "no",
            f"{d:.3f}",
            "use docs" if decision else "no docs",
            "[green]OK[/]" if ok else "[red]FAIL[/]",
        )
    console.print(table)
    console.print(
        f"\n[bold]Current setup (MAX_BEST={MAX_BEST}): "
        f"{ok_count}/{len(rows)} ({ok_count / len(rows) * 100:.0f}%)[/]"
    )

    # Separação entre os dois grupos
    ins = [d for _, e, d in rows if e]
    outs = [d for _, e, d in rows if not e]
    console.print(f"\nIn-doc best distances:  {min(ins):.3f} to {max(ins):.3f}")
    console.print(f"Out-of-doc distances:   {min(outs):.3f} to {max(outs):.3f}")
    gap = min(outs) - max(ins)
    if gap > 0:
        console.print(
            f"[green]Clean separation (gap {gap:.3f}). "
            f"Suggested MAX_BEST: {(max(ins) + min(outs)) / 2:.3f}[/]"
        )
    else:
        console.print(
            f"[yellow]Overlap of {-gap:.3f}: no single threshold separates them.[/]"
        )

    best_t, best_acc = None, -1
    for t in sorted(d for _, _, d in rows):
        acc = sum((d <= t) == e for _, e, d in rows)
        if acc > best_acc:
            best_t, best_acc = t, acc
    console.print(
        f"Best single threshold: {best_t:.3f} -> {best_acc}/{len(rows)} correct"
    )


if __name__ == "__main__":
    main()