"""Export the validated nested project to the repository publication paths."""
import json
import os
import re
from pathlib import Path
from scripts.snapshot_codec import decode, encode
from scripts.offline_snapshot import fit_snapshot
from scripts.project_runtime import read_project, DEFAULT_MAX_HTML_BYTES


def export_bundle(project_root):
    project_root = Path(project_root).resolve()
    repository_root = project_root.parent
    page = (project_root / "index.html").read_bytes()
    snapshot = (project_root / "data/snapshot.json").read_bytes()
    embedded = re.search(rb'<script id="snapshot" type="application/json">(.*?)</script>', page, re.S)
    if not embedded:
        raise ValueError("Publication page and snapshot differ; keep the previous bundle")
    full = json.loads(snapshot)
    view = decode(embedded[1])
    if view != full:
        if not view.get("offlinePreview"):
            raise ValueError("Publication page and snapshot differ; keep the previous bundle")
        limit = read_project(project_root).get("max_html_bytes", DEFAULT_MAX_HTML_BYTES)
        budget = limit - len(page) + len(embedded[1])
        expected, _ = fit_snapshot(full, budget, encode)
        if view != expected:
            raise ValueError("Publication page and snapshot differ; keep the previous bundle")
    for relative, content in (("data/snapshot.json", snapshot), ("index.html", page)):
        target = repository_root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(target.name + ".tmp")
        temporary.write_bytes(content)
        os.replace(temporary, target)
