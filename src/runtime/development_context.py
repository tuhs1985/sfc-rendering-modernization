"""Developer-only locations. Never bundled with either player."""
from pathlib import Path


def local_context(context,code_root):
    root = Path(code_root).resolve()
    return context(
        mode='development', code_root=root, package_root=root,
        game_root=root.parent / 'SFC-Remix-Return-Test',
        accepted_root=Path(r'C:\Games\Taldren Software Inc\Starfleet Command Orion Pirates'),
        data_root=root / 'artifacts', settings_root=root / 'tools/remix_runtime/config',
        python=Path(r'C:\Users\rober\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'))
