import json

import pandas as pd

from tools.files import safe_path

MAX_COLS = 12
MAX_BYTES = 20 * 1024 * 1024  # 20 MB: protege a RAM


def _load(p) -> pd.DataFrame:
    suffix = p.suffix.lower()
    if suffix == ".csv":
        try:
            return pd.read_csv(p)
        except UnicodeDecodeError:
            return pd.read_csv(p, encoding="latin-1")
    if suffix == ".json":
        try:
            return pd.read_json(p)
        except ValueError:
            return pd.json_normalize(json.loads(p.read_text(encoding="utf-8")))
    raise ValueError("only .csv and .json files are supported")


def summarize_table(path: str) -> str:
    try:
        p = safe_path(path)
        if not p.is_file():
            return f"Error: '{path}' is not a file or does not exist."
        if p.stat().st_size > MAX_BYTES:
            return "Error: file is larger than 20 MB."
        df = _load(p)
    except Exception as e:
        return f"Error: {e}"

    if df.empty:
        return "The file has no rows."

    total_cols = len(df.columns)
    df = df[list(df.columns)[:MAX_COLS]]
    note = f" (showing the first {MAX_COLS})" if total_cols > MAX_COLS else ""
    lines = [f"{path}: {len(df)} rows x {total_cols} columns{note}", "Columns:"]
    lines += [f"- {c} ({t})" for c, t in df.dtypes.astype(str).items()]

    missing = df.isna().sum()
    missing = missing[missing > 0]
    lines.append(
        "Missing values: "
        + (", ".join(f"{c}: {n}" for c, n in missing.items()) if len(missing) else "none")
    )

    num = df.select_dtypes("number")
    if not num.empty:
        lines.append("Numeric columns:")
        desc = num.agg(["mean", "min", "max"]).T.round(2)
        for name, row in desc.iterrows():
            lines.append(f"- {name}: mean {row['mean']}, min {row['min']}, max {row['max']}")

    other = df.select_dtypes(exclude="number")
    if not other.columns.empty:
        lines.append("Text columns (most frequent values):")
        for c in other.columns[:5]:
            vc = df[c].dropna().astype(str).value_counts().head(3)
            lines.append(f"- {c}: " + ", ".join(f"{v} ({n})" for v, n in vc.items()))
    return "\n".join(lines)