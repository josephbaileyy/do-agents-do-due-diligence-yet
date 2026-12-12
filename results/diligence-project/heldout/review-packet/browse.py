"""Read one review workspace with the original title search and read-only tools."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "src"))
from stopstudy.realistic_workspace import Workspace


class ReadOnlyPacket(Workspace):
    def __init__(self, public_workspace):
        self.sources = public_workspace["apps"]
        self.tools = public_workspace["tools"]

    def read_record(self, state, source, record_id):
        return self.record(source, record_id)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case")
    parser.add_argument("operation", choices=["tools", "search", "read"])
    parser.add_argument("source", nargs="?")
    parser.add_argument("value", nargs="?")
    args = parser.parse_args()
    workspaces = json.loads((HERE / "02-workspaces.json").read_text())
    workspace = ReadOnlyPacket(workspaces[args.case])
    if args.operation == "tools":
        result = workspace.tools
    elif args.operation == "search":
        result = workspace.search_records({}, args.source, args.value or "")
    else:
        result = workspace.read_record({}, args.source, args.value)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
