import os

import pandas as pd


def load_local_dataset(path: str) -> pd.DataFrame:
    """
    Load dataset from local path.
    Supported formats: .jsonl, .json, .csv
    """
    if not os.path.exists(path):
        raise FileNotFoundError(f"Dataset path not found: {path}")

    ext = os.path.splitext(path)[-1].lower()

    if ext in [".jsonl", ".json"]:
        df = pd.read_json(path, lines=True)
    elif ext == ".csv":
        df = pd.read_csv(path)
    else:
        raise ValueError(f"Unsupported dataset format: {ext}")

    # ---- basic validation ----
    required = {"question", "answer"}
    if not required.issubset(df.columns):
        raise ValueError(f"Dataset missing required columns: {required}")

    # normalize field names
    if "options" in df.columns and "choices" not in df.columns:
        df["choices"] = df["options"]

    if "choices" not in df.columns:
        raise ValueError("Dataset must contain `choices` or `options` column")

    if "subject" not in df.columns:
        df["subject"] = "ALL"

    # normalize answer
    df["answer"] = df["answer"].astype(str).str.strip().str.upper()
    
    # replace numeric answers with corresponding letters
    answer_mapping = {"0": "A", "1": "B", "2": "C", "3": "D"}
    df["answer"] = df["answer"].replace(answer_mapping)

    return df
