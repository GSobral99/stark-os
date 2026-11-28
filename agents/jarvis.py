from pathlib import Path
import ollama

MODEL = "llama3.2:3b"
BASE = Path("workspace").resolve()
BASE.mkdir(exist_ok=True)


def _seguro(caminho: str) -> Path:
    p = (BASE / caminho).resolve()
    if not p.is_relative_to(BASE):
        raise ValueError("Caminho fora da pasta permitida")
    return p


def listar_ficheiros(pasta: str = ".") -> str:
    """Lista os ficheiros e pastas dentro de uma pasta do workspace.

    Args:
        pasta: Caminho relativo da pasta, por exemplo "." ou "notas".
    """
    try:
        itens = [f.name + ("/" if f.is_dir() else "") for f in _seguro(pasta).iterdir()]
        return "\n".join(itens) or "(vazia)"
    except Exception as e:
        return f"Erro: {e}"


def criar_pasta(nome: str) -> str:
    """Cria uma pasta nova dentro do workspace.

    Args:
        nome: Nome ou caminho relativo da pasta a criar.
    """
    try:
        _seguro(nome).mkdir(parents=True, exist_ok=True)
        return f"Pasta '{nome}' criada."
    except Exception as e:
        return f"Erro: {e}"


TOOLS = {"listar_ficheiros": listar_ficheiros, "criar_pasta": criar_pasta}

SYSTEM = (
    "És o J.A.R.V.I.S., assistente de automação. "
    "Usa as ferramentas para executar o que o utilizador pede. "
    "Responde em português de Portugal, de forma curta."
)


def run(pedido: str) -> str:
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": pedido},
    ]
    for _ in range(5):  # limite de passos
        r = ollama.chat(model=MODEL, messages=messages, tools=list(TOOLS.values()))
        msg = r.message
        messages.append(msg)
        if not msg.tool_calls:
            return msg.content
        for call in msg.tool_calls:
            fn = TOOLS.get(call.function.name)
            resultado = fn(**call.function.arguments) if fn else "Ferramenta desconhecida."
            messages.append(
                {"role": "tool", "tool_name": call.function.name, "content": str(resultado)}
            )
    return "Demasiados passos, parei."