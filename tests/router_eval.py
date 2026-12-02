from rich.console import Console
from rich.table import Table
from fury import route
import os
os.environ["STARK_NO_LOG"] = "1"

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
    ("Review the code in vulnerable.py", "ultron"),
    ("Find security problems in app.py", "ultron"),
    ("Is login.py safe?", "ultron"),
    ("Revê o ficheiro main.py", "ultron"),
    ("Audit utils.py for vulnerabilities", "ultron"),
    ("Can you optimize sort.py?", "ultron"),
    ("What is SQL injection?", "edith"),
    ("Explain what a buffer overflow is", "edith"),
    ("Read the file todo.txt", "jarvis"),
    ("Show me the content of notes.txt", "jarvis"),
    ("Is there SQL injection in app.py?", "ultron"),
    ("Does login.py have any security holes?", "ultron"),
    ("Cria um ficheiro chamado review.py", "jarvis"),
    ("Read app.py", "jarvis"),
    ("How do I prevent command injection?", "edith"),
    ("Tell me what is inside vulnerable.py", "jarvis"),
    ("Há vulnerabilidades no utils.py?", "ultron"),
    ("What does my document say about SPF?", "edith"),
    ("List the python files I have", "jarvis"),
    ("Why is eval dangerous?", "edith"),
    ("How much memory is my computer using?", "friday"),
    ("Is my CPU busy right now?", "friday"),
    ("Analyze the log", "friday"),
    ("Quantas vezes usei o ULTRON?", "friday"),
    ("Summarize data.csv", "friday"),
    ("Resume o ficheiro vendas.json", "friday"),
    ("What processes use the most RAM?", "friday"),
    ("What is a CPU?", "edith"),
    ("Explain what a log file is", "edith"),
    ("Read the file todo.txt", "jarvis"),
    ("Search the web for the latest Python version", "edith"),
    ("Pesquisa na web sobre o LangGraph", "edith"),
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