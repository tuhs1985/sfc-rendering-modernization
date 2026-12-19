"""Fresh Unreal Python commandlet check. Discover the guide without importing it."""
import hashlib
import json
from pathlib import Path

import unreal


def query(operation, **args):
    result = unreal.ToolsetRegistry.execute_tool(
        'ToolsetRegistry.AgentSkillToolset', operation, json.dumps(args))
    # Both registry reads are synchronous in the pinned editor.
    if not result.is_complete or result.error:
        raise RuntimeError(f'{operation} did not succeed: {result.error}')
    return json.loads(result.value)['returnValue']


def check():
    root = Path(__file__).resolve().parents[2]
    project = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.get_project_file_path()))
    if project.resolve() != root / 'src/ue_wrapper/SFCUEWrapper.uproject':
        raise RuntimeError('Expected the SFC project from the same checkout as this check')

    summaries = query('ListSkills')
    unreal.log(f'SFC registry entries: {len(summaries)}')
    matches = [key for key, description in summaries.items()
               if 'SFC' in description and 'ship' in description.lower()]
    if len(matches) != 1:
        raise RuntimeError(f'Expected one SFC ship guide, found {matches}')
    body = query('GetSkills', skillPaths=matches)[matches[0]]['instructions']
    for owner in ('docs/contracts/UE_SOURCE.md', 'docs/UE_APPEARANCE.md', 'docs/DAMAGE_ATLAS.md',
                  'docs/UE_MCP.md', 'docs/contracts/UE_OUTPUT.md', 'docs/D3D9_INTERFACE_CONTROL.md',
                  'tools/model_inspector/README.md'):
        if owner not in body or not (root / owner).is_file():
            raise RuntimeError(f'Missing SFC guidance or reference for {owner}')
    digest = hashlib.sha256(body.encode('utf-8')).hexdigest()
    unreal.log(f'SFC guide retrieved: {matches[0]} SHA256={digest}')


if __name__ == '__main__':
    check()
