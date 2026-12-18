"""A Qwen4-35B-A3B GGUF of the person's own: a fine-tune, a merge or another maker's quantization, with file names of its maker.

The model may hold the per-layer embeddings (PLE) table itself, or the table may be a separate file beside it. The files are told apart by
their headers, never by their names alone. Nothing is written."""

from __future__ import annotations

from pathlib import Path

from quasar_control import drafter_source, model_scan, qwen4_family

BLOCKS = (40, 41)          # the trunk, without or with the draft layer
EXPERTS = 256
SMALL_HEADER = 24          # magic, version, tensor count, key count


def _tensor_count(path: Path) -> int | None:
    try:
        with open(path, "rb") as stream:
            head = stream.read(SMALL_HEADER)
    except OSError:
        return None
    return int.from_bytes(head[8:16], "little") if head[:4] == b"GGUF" and len(head) == SMALL_HEADER else None


def is_ple_table(path: Path) -> bool:
    """A file that holds the PLE table and no model. Only the first bytes of a file with more tensors are read."""
    count = _tensor_count(path)
    return count is not None and 1 <= count <= 3 and model_scan.role_from_content(model_scan.identity(path), "") == "ple"


def is_model(ident: dict) -> bool:
    return ident.get("arch") == "qwen4exp" and ident.get("blocks") in BLOCKS and ident.get("experts") == EXPERTS


def tables_beside(model: Path) -> list[Path]:
    """The separate PLE tables in the model's folder, the most precise (largest) first."""
    try:
        found = [p for p in model.parent.iterdir() if p != model and p.suffix.lower() == ".gguf" and p.is_file() and is_ple_table(p)]
        return sorted(found, key=lambda p: (-p.stat().st_size, p.name))
    except OSError:
        return []


def roles(model: Path) -> dict[str, Path]:
    """role -> file for setup: the model (shard1), its PLE table (shard2: the model itself when it holds the table) and the picture reader.
    A role with no file here is left out; {} when `model` is not a Qwen4-35B-A3B GGUF."""
    ident = model_scan.identity(model)
    if not is_model(ident):
        return {}
    out = {"shard1": model}
    if ident.get("ple_bytes"):
        out["shard2"] = model
    elif tables := tables_beside(model):
        out["shard2"] = tables[0]
    readers = sorted(model.parent.glob("mmproj*.gguf"))
    if readers:
        out["mmproj"] = readers[0]
    return out


def base_build(model: Path, ident: dict) -> str:
    """The published build whose settings fit the file: the smallest one that is at least as large, so that its memory needs are not
    underestimated. The GSQ-RCO builds are left out, because their draft layer is expected inside the model file."""
    size = model.stat().st_size - int(ident.get("ple_bytes") or 0)
    sizes = {b: qwen4_family.gguf_files(b)["shard1"][1] for b in qwen4_family.GGUF_BUILDS if b not in qwen4_family.GSQ_BUILDS}
    fitting = [b for b in sizes if sizes[b] >= size]
    return min(fitting, key=sizes.get) if fitting else max(sizes, key=sizes.get)


def draft_layer(data: Path, build: str) -> Path | None:
    """The prepared folder in a data folder that already holds the current draft layer for `build`, whichever model it was prepared for:
    the published draft layer is the same for every build that does not carry its own."""
    name = qwen4_family.gguf_mtp_rt_name(build)
    homes = sorted((Path(data) / "models" / qwen4_family.FAMILY / "prepared").glob("*"))
    return next((home for home in homes if drafter_source.state(home / name, build) == "current"), None)
