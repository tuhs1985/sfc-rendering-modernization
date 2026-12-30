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
    from evidence_budget import inventory, check_total
    total, legacy, _ = inventory(artifacts)
    check_total(total, 544*1024**2)
    return legacy


def require_ue_space(artifacts, reserve=544*1024**2):
    """Development checks always count the host tree, even under staged Python."""
    from evidence_budget import AGGREGATE_BYTES, inventory, check_total
    total, legacy, ue = inventory(artifacts)
    check_total(total, reserve)
    used = legacy + ue
    if used+reserve>AGGREGATE_BYTES:
        raise ValueError(f'UE evidence allowance exceeded. Used {used:,} bytes, '
                         f'need {reserve:,} bytes, limit {AGGREGATE_BYTES:,} bytes.')
    return used
