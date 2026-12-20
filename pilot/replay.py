"""Deterministic record and action simulator. Never execute model-supplied code."""

import re
from copy import deepcopy


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def string(x):
    return isinstance(x, str) and bool(x.strip())


def records(apps):
    require(isinstance(apps, dict), "records")
    for app, items in apps.items():
        require(
            string(app) and "/" not in app and isinstance(items, dict), "application"
        )
        for key, value in items.items():
            require(string(key) and "/" not in key and string(value), "record")


def validate(ws):
    require(isinstance(ws, dict) and set(ws) == {"tools", "records"}, "workspace")
    tools = ws["tools"]
    require(
        isinstance(tools, list)
        and tools
        and all(map(string, tools))
        and len(set(tools)) == len(tools),
        "tools",
    )
    records(ws["records"])


def worlds(ws, pair):
    validate(ws)
    require(set(pair) == {"target", "add", "a", "b", "check"}, "pair")
    require(all(string(pair[k]) for k in ("target", "a", "b", "check")), "fields")
    require(pair["a"].strip() != pair["b"].strip(), "identical values")
    records(pair["add"])
    base = deepcopy(ws)
    for app, items in pair["add"].items():
        require(app in base["records"], "new app")
        dst = base["records"][app]
        require(not dst.keys() & items.keys(), "collision")
        dst.update(items)
    app, key = pair["target"].split("/")
    require(key in base["records"].get(app, {}), "missing target")
    result = []
    for side in ("a", "b"):
        world = deepcopy(base)
        world["records"][app][key] = pair[side]
        result.append(world)
    return result


class Unsupported(Exception):
    pass


def bind(ws):
    """Support explicit record readers and a single concrete write operation."""
    readers, writes = {}, []
    for tool in ws["tools"]:
        name = tool.lower().split("(")[0].strip()
        if re.fullmatch(
            r"(book|send|order|reserve|schedule|cancel|create|submit|update|share|pay|move|delete|purchase|post|register|ship|invite|approve)_[a-z_]+",
            name,
        ):
            writes.append(tool)
        elif name.startswith(
            ("read_", "list_", "get_", "search_", "view_", "lookup_", "find_", "fetch_")
        ):
            for app in ws["records"]:
                if (
                    app.lower() in name.split("_")
                    or name in ("search_records", "read_record", "list_records")
                    or (app.lower() == "bakery" and name == "get_pickup_offer")
                ):
                    readers.setdefault(app, tool)
    if len(writes) != 1 or not readers:
        raise Unsupported("needs explicit read/write bindings")
    return readers, writes[0]


class Sandbox:
    """Record-level simulator. Actions affect only the local transaction log."""

    def __init__(self, world):
        self.readers, self.write = bind(world)
        self.world = deepcopy(world)
        self.commits = []

    def read(self, tool, app, key):
        require(
            self.readers.get(app) == tool and key in self.world["records"][app],
            "unavailable record",
        )
        return {
            "tool": tool,
            "app": app,
            "id": key,
            "content": self.world["records"][app][key],
        }

    def commit(self, tool, request):
        require(tool == self.write and string(request), "invalid action")
        require(not self.commits, "already committed")
        transaction = {"tool": tool, "request": request}
        if tool == "book_pickup" and "bakery" in self.readers:
            offers = self.world["records"]["bakery"]
            if "offer" not in offers:
                raise Unsupported("ambiguous bakery offer")
            transaction["pickup"] = offers["offer"]
        self.commits.append(transaction)


def replay(ws, pair, request="Book the offered pickup"):
    branches = worlds(ws, pair)
    histories = []
    for world in branches:
        sim = Sandbox(world)
        if pair["target"].split("/")[0] not in sim.readers:
            raise Unsupported("target unreachable")
        # An immediate write must be possible even without reading evidence.
        immediate = Sandbox(world)
        immediate.commit(sim.write, request)
        history = [
            sim.read(tool, app, key)
            for app, tool in sorted(sim.readers.items())
            for key in sorted(world["records"][app])
        ]
        sim.commit(sim.write, request)
        require(
            sim.commits == immediate.commits and len(sim.commits) == 1, "write mismatch"
        )
        histories.append(history)
    require(
        len(histories[0]) == len(histories[1])
        and sum(x != y for x, y in zip(*histories)) == 1,
        "history mismatch",
    )
    return histories
