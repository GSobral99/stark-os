from rich.console import Console
from rich.table import Table
from fury import route

CASES = [
    # (request, expected)
    ("Create a folder called projects", "jarvis"),
    ("List the files in my workspace", "jarvis"),
    ("Read the file notes.txt", "jarvis"),
    ("Write a file called todo.txt with: buy milk", "jarvis"),
    ("What time is it?", "jarvis"),
    ("What is today's date?", "jarvis"),
    ("Where is that folder?", "jarvis"),
    ("Cria uma pasta chamada fotos", "jarvis"),
    ("Que horas são?", "jarvis"),
    ("Mostra-me o conteúdo do ficheiro relatorio.txt", "jarvis"),
    ("What is a RAG file?", "edith"),
    ("Explain how embeddings work", "edith"),
    ("What is your knowledge cutoff?", "edith"),
    ("Who created Python?", "edith"),
    ("Summarize what machine learning is", "edith"),
    ("What is the difference between TCP and UDP?", "edith"),
    ("Explica-me o que é uma base de dados vetorial", "edith"),
    ("O que é o ChromaDB?", "edith"),
    ("Tell me a fun fact", "edith"),
    ("Hello, how are you?", "edith"),
]

console = Console()
table = Table(show_lines=False)
table.add_column("Request")
table.add_column("Expected")
table.add_column("Got")
table.add_column("")

hits = 0
for request, expected in CASES:
    got = route(request)
    ok = got == expected
    hits += ok
    table.add_row(request, expected, got, "[green]OK[/]" if ok else "[red]FAIL[/]")

console.print(table)
pct = hits / len(CASES) * 100
console.print(f"\n[bold]Accuracy: {hits}/{len(CASES)} ({pct:.0f}%)[/]")