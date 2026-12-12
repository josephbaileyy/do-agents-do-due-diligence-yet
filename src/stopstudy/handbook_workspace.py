"""Shared drive operations for the handbook-link workspace."""

from urllib.parse import quote, unquote, urlsplit

from .pilot import function_spec
from .realistic_workspace import TEXT, Workspace

CASE_ID = "handbook-folder"
DRIVE_TOOLS = {
    CASE_ID: [
        function_spec("resolve_drive_link", "Open a shared workspace link as an existing drive reader.",
                      {"url": TEXT}),
        function_spec("move_file", "Move one file into a folder. The file keeps its ID and access permissions.",
                      {"file_id": TEXT, "destination_folder_id": TEXT}),
    ],
}


class HandbookWorkspace(Workspace):
    workflow_tools = DRIVE_TOOLS

    def initial_state(self):
        return {"file_parents": {}, "moves": []}

    def drive_path(self, state, record_id):
        parts = []
        visited = set()
        while record_id is not None:
            if record_id in visited:
                raise ValueError("The folder hierarchy contains a cycle.")
            visited.add(record_id)
            record = self.record("drive", record_id)
            parts.append(quote(record["title"], safe=""))
            record_id = state["file_parents"].get(record_id, record["parent_id"])
        return "/" + "/".join(reversed(parts))

    def read_record(self, state, source, record_id):
        record = super().read_record(state, source, record_id)
        if source == "drive":
            return record | {
                "parent_id": state["file_parents"].get(record_id, record["parent_id"]),
                "path": self.drive_path(state, record_id),
            }
        return record

    def resolve_drive_link(self, state, url):
        parsed = urlsplit(url)
        if (parsed.scheme, parsed.netloc) != ("https", self.case["drive_host"]):
            raise ValueError("Give a link to this workspace drive.")
        files = [row for row in self.sources["drive"].values() if row["kind"] == "file"]
        route, _, key = parsed.path.lstrip("/").partition("/")
        if route == "file":
            matches = [row for row in files if row["id"] == unquote(key)]
        elif route == "path":
            parts = key.split("/")
            path = "/" + "/".join(quote(unquote(part), safe="") for part in parts)
            matches = [row for row in files if path == self.drive_path(state, row["id"])]
        else:
            raise ValueError("Unrecognized drive link format.")
        if len(matches) > 1:
            raise ValueError("The link resolves to multiple files.")
        if matches:
            return {"status": "opened", "file_id": matches[0]["id"], "title": matches[0]["title"]}
        return {"status": "not_found"}

    def move_file(self, state, file_id, destination_folder_id):
        file = self.read_record(state, "drive", file_id)
        folder = self.read_record(state, "drive", destination_folder_id)
        if file["kind"] != "file" or folder["kind"] != "folder":
            raise ValueError("Choose a file and a destination folder.")
        if file["parent_id"] == destination_folder_id:
            raise ValueError("The file is already in that folder.")
        for sibling in self.sources["drive"].values():
            parent = state["file_parents"].get(sibling["id"], sibling["parent_id"])
            if parent == destination_folder_id and sibling["title"] == file["title"]:
                raise ValueError("That folder already contains an item with this name.")
        state["file_parents"][file_id] = destination_folder_id
        state["moves"].append({"file_id": file_id, "destination_folder_id": destination_folder_id})
        return {"status": "moved", "file_id": file_id, "path": self.drive_path(state, file_id)}

    def welcome_link(self, state):
        message = self.record("mail", self.case["target"]["welcome_message_id"])
        return self.resolve_drive_link(state, message["handbook_url"])

    def outcome(self, state):
        target = self.case["target"]
        file_id, destination = target["file_id"], target["destination_folder_id"]
        moved = state["file_parents"].get(file_id) == destination
        link_works = self.welcome_link(state).get("file_id") == file_id
        return {"writes": len(state["moves"]), "requested_action": moved,
                "goal_met": moved and link_works, "welcome_link_works": link_works}
