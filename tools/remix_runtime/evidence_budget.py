"""Sponsor-authorized aggregate output allowance;per-run limits stay separate."""
# 2026-10-20 sponsor raised aggregate budget from10GB to20GB(decimal).
AGGREGATE_BYTES=20_000_000_000

# Independent ceiling for all development artifacts, including tool and build output.
ARTIFACT_BYTES = 50 * 1024**3


# Classify the original evidence paths during the same scan as the whole tree.
_EVIDENCE = {
    ('remix-runtime', 'runs'), ('remix-runtime', 'archives'),
    ('d3d9-intercept', 'runs'), ('d3d9-intercept', 'reference'),
    ('d3d9-intercept', 'capabilities'), ('d3d9-intercept', 'direct64-runs'),
}


def inventory(root):
    """Logical development bytes (all, original evidence, UE-only evidence)."""
    import os
    import stat
    try:
        info = os.lstat(root)
    except FileNotFoundError:
        return 0, 0, 0
    if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError(f'Linked artifact root: {root}')
    pending = [(root, (), 0)]
    counts = [0, 0, 0]
    while pending:
        directory, parts, group = pending.pop()
        try:
            entries = os.scandir(directory)
        except FileNotFoundError:
            continue  # Temporary directory retired after its parent was scanned.
        with entries:
            for entry in entries:
                try:
                    info = entry.stat(follow_symlinks=False)
                except FileNotFoundError:
                    continue
                if getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                    continue
                if stat.S_ISDIR(info.st_mode):
                    child, category = parts, group
                    if len(parts) < 2:
                        child = (*parts, entry.name.casefold())
                        if child[0] in ('d3d9-proof','player-replacement') or child in _EVIDENCE:
                            category = 1
                        elif parts == ('ue-foundation',) and child[1] not in ('shipping','development'):
                            category = 2
                    pending.append((entry.path, child, category))
                elif stat.S_ISREG(info.st_mode):
                    counts[group] += info.st_size
    return sum(counts), counts[1], counts[2]


def check_total(total, reserve):
    if type(reserve) is not int or reserve < 0:
        raise ValueError('Invalid artifact reservation')
    if total + reserve > ARTIFACT_BYTES:
        raise ValueError(f'Development artifact budget exceeded. Used {total:,} bytes, '
                         f'need {reserve:,}, limit {ARTIFACT_BYTES:,}. Archive completed experiments.')
    return total


def require_artifact_space(root, reserve=0):
    return check_total(inventory(root)[0], reserve)


if __name__ == '__main__':
    from pathlib import Path
    total, legacy, ue = inventory(Path(__file__).resolve().parents[2]/'artifacts')
    print(f'All artifacts {total:,} / {ARTIFACT_BYTES:,} bytes')
    print(f'UE evidence {legacy + ue:,} / {AGGREGATE_BYTES:,} bytes')
    check_total(total, 0)
