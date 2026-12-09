import os
import sys
import argparse
import json


def load_records(path):
    if not os.path.exists(path):
        sys.stderr.write(f"Error: File not found: {path}
")
        sys.exit(1)

    records = []
    try:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read().strip()
            if not content:
                return []
            if path.endswith(".jsonl") or ("
" in content and not content.startswith("[")):
                for line_no, line in enumerate(content.splitlines(), start=1):
                    line = line.strip()
                    if line:
                        try:
                            records.append(json.loads(line))
                        except json.JSONDecodeError as err:
                            sys.stderr.write(f"Error: Malformed JSON on line {line_no}: {err}
")
                            sys.exit(1)
            else:
                try:
                    data = json.loads(content)
                    if isinstance(data, list):
                        records = data
                    elif isinstance(data, dict):
                        records = [data]
                    else:
                        sys.stderr.write("Error: Expected JSON object or array of objects.
")
                        sys.exit(1)
                except json.JSONDecodeError as err:
                    sys.stderr.write(f"Error: Malformed JSON: {err}
")
                    sys.exit(1)
    except OSError as err:
        sys.stderr.write(f"Error reading file '{path}': {err}
")
        sys.exit(1)

    return records


def cmd_score(args):
    records = load_records(args.input)
    if not records:
        print("No records found to score.")
        return 0

    scores = []
    for r in records:
        if isinstance(r, dict):
            val = r.get("score")
            if val is None:
                val = r.get("rating")
            if val is not None and isinstance(val, (int, float)):
                scores.append(float(val))

    if scores:
        print(f"Scored {len(scores)} items. Mean score: {sum(scores) / len(scores):.4f}")
    else:
        print(f"Processed {len(records)} records. No numeric score fields found.")
    return 0


def cmd_validate(args):
    records = load_records(args.input)
    if not records:
        print("Validation notice: File contains 0 records.")
        return 0

    invalid = 0
    for idx, r in enumerate(records):
        if not isinstance(r, dict):
            sys.stderr.write(f"Error: Record {idx} is not a valid JSON object.
")
            invalid += 1

    if invalid > 0:
        sys.stderr.write(f"Validation failed: {invalid} invalid record(s) found.
")
        sys.exit(1)

    print(f"Validation successful: {len(records)} valid record(s).")
    return 0


def cmd_summarize(args):
    records = load_records(args.input)
    print(f"Dataset Summary for {args.input}:")
    print(f"  Total records: {len(records)}")
    if records and isinstance(records[0], dict):
        keys = set()
        for r in records:
            if isinstance(r, dict):
                keys.update(r.keys())
        print(f"  Fields: {', '.join(sorted(keys))}")
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        description="Command-line interface for eval-reliability harness."
    )
    subparsers = parser.add_subparsers(dest="subcommand", required=True)

    p_score = subparsers.add_parser("score", help="Score evaluation inputs.")
    p_score.add_argument("input", help="Path to JSON or JSONL file.")
    p_score.set_defaults(func=cmd_score)

    p_validate = subparsers.add_parser("validate", help="Validate evaluation records format.")
    p_validate.add_argument("input", help="Path to JSON or JSONL file.")
    p_validate.set_defaults(func=cmd_validate)

    p_summarize = subparsers.add_parser("summarize", help="Summarize dataset metrics.")
    p_summarize.add_argument("input", help="Path to JSON or JSONL file.")
    p_summarize.set_defaults(func=cmd_summarize)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    main()
