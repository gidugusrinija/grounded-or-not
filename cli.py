import argparse
import json
from pathlib import Path
from checker import check_answer


def main():
    parser = argparse.ArgumentParser(description="Check answer claims against policy text")
    parser.add_argument("--reference", required=True, help="Policy text file")
    parser.add_argument("--answer", required=True, help="AI answer text file")
    args = parser.parse_args()
    results = check_answer(Path(args.reference).read_text(encoding="utf-8"), Path(args.answer).read_text(encoding="utf-8"))
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
