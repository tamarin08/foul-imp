"""Apply reviewed British dialogue without changing IDs, expressions or event rules."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BANK = ROOT / "assets/dialogue/en.json"
SOURCE = ROOT / "Foul Imp British Dialogue.txt"


def main():
    rules = json.loads(BANK.read_text(encoding="utf-8"))
    groups = {}
    for block in SOURCE.read_text(encoding="utf-8-sig").strip().split("\n\n"):
        heading, *lines = block.splitlines()
        key = heading[1:-1]
        if heading != f"[{key}]" or key in groups:
            raise ValueError(heading)
        groups[key] = lines
    if groups.keys() != rules.keys():
        raise ValueError("Dialogue event groups do not match the runtime bank")
    seen = set()
    for key, lines in groups.items():
        entries = rules[key]["lines"]
        if len(entries) != len(lines):
            raise ValueError(f"{key} requires {len(entries)} lines")
        for entry, line in zip(entries, lines):
            if not line.strip() or len(line) > 160 or line in seen:
                raise ValueError(f"Invalid or duplicate line in {key}: {line}")
            entry["text"] = line
            seen.add(line)
    BANK.write_text(json.dumps(rules, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Updated {len(seen)} lines in {len(groups)} groups.")


if __name__ == "__main__":
    main()
