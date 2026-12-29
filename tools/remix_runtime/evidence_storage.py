"""Existing disk inventory without importing an offline replay/renderer tool."""
from pathlib import Path
from runtime_context import CONTEXT
ROOT=CONTEXT.code_root

def storage():
    total=0
    if CONTEXT.release:
        for p in CONTEXT.data_root.rglob('*'):
            try:
                if p.is_file():total+=p.stat().st_size
            except FileNotFoundError:pass
        return total
    return development_storage(CONTEXT.artifact_root)


def development_storage(artifacts):
    total=0
    for sub in ('remix-runtime/runs','remix-runtime/archives','d3d9-proof','d3d9-intercept/runs','d3d9-intercept/reference','d3d9-intercept/capabilities','d3d9-intercept/direct64-runs','player-replacement'):
        for p in (artifacts/sub).rglob('*'):
            try:
                if p.is_file():total+=p.stat().st_size
            except FileNotFoundError:pass # Native latest-light packets are atomically renamed.
    return total


def require_ue_space(artifacts, reserve=544*1024**2):
    """Development checks always count the host tree, even under staged Python."""
    from evidence_budget import AGGREGATE_BYTES
    used=development_storage(artifacts)
    for folder in (artifacts/'ue-foundation').iterdir():
        if not folder.is_dir() or folder.name in ('Development','Shipping'):
            continue
        for path in folder.rglob('*'):
            try:
                if path.is_file():
                    used+=path.stat().st_size
            except FileNotFoundError:
                pass  # Another session may atomically replace a temporary file.
    if used+reserve>AGGREGATE_BYTES:
        raise ValueError(f'UE evidence allowance exceeded. Used {used:,} bytes, '
                         f'need {reserve:,} bytes, limit {AGGREGATE_BYTES:,} bytes.')
    return used
