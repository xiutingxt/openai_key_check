import pandas as pd
from datasets import load_dataset, get_dataset_config_names


def download_mmlu(split="test", output_path="mmlu_test.jsonl"):
    ds = load_dataset("cais/mmlu", 'all', split=split)
    ds.to_pandas().to_json(output_path, orient="records", lines=True)


def download_ceval(
    split="test",
    output_path="ceval_test.jsonl",
):
    print("Fetching CEval subject list ...")

    subjects = get_dataset_config_names("ceval/ceval-exam")
    print(f"Found {len(subjects)} subjects")

    rows = []

    for subject in subjects:
        print(f"Loading subject: {subject}")
        ds = load_dataset(
            "ceval/ceval-exam",
            subject,
            split=split
        )

        for ex in ds:
            rows.append({
                "question": ex["question"],
                "choices": [
                    ex["A"],
                    ex["B"],
                    ex["C"],
                    ex["D"],
                ],
                "answer": ex["answer"],  # already A/B/C/D
                "subject": subject,
            })

    df = pd.DataFrame(rows)
    df.to_json(
        output_path,
        orient="records",
        lines=True,
        force_ascii=False
    )

    print(f"\nSaved CEval {split}: {len(df)} samples")
    print(f"Output file: {output_path}")


download_ceval()