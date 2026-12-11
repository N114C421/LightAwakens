# MCP step (NOT editor Python): run through Unreal MCP ProgrammaticToolset.execute_tool_script.
# Retargets Blueprint pin literals (e.g. SetSprite/SetFlipbook nodes whose asset is typed into the pin) from placeholder
# to HD assets. Paste the items of FinalArt/_Reports/pin_retarget_plan.json into PLAN and set COMMIT.
# DRY RUN (COMMIT=False) only lists matching pins. COMMIT=True sets the pins, compiles each touched Blueprint and saves.
import json
BT = 'editor_toolset.toolsets.blueprint.BlueprintTools.'
BPDIR = '/Game/LightAwakens/Blueprints/'
COMMIT = False
PLAN = []   # e.g. [{"bp": "BP_LA_Lantern", "old": "/Game/.../S_LA_Lantern_On.S_LA_Lantern_On", "new": "/Game/LightAwakens/HD/Sprites/S_LA_HD_Lantern_On.S_LA_HD_Lantern_On"}]

def run():
    out = {'commit': COMMIT, 'matches': [], 'compiled': {}}
    bps = sorted(set(p['bp'] for p in PLAN))
    for bp in bps:
        ref = {'refPath': BPDIR + bp + '.' + bp}
        for g in execute_tool(BT + 'list_graphs', json.dumps({'blueprint': ref}))['returnValue']:
            nodes = execute_tool(BT + 'find_nodes', json.dumps({'graph': g, 'title': ''}))['returnValue']
            if not nodes:
                continue
            for info in execute_tool(BT + 'get_node_infos', json.dumps({'nodes': nodes}))['returnValue']:
                for pin in (info['input_pins'] if 'input_pins' in info else []):
                    for p in PLAN:
                        if p['bp'] == bp and 'value' in pin and pin['value'] == p['old']:
                            m = {'bp': bp, 'graph': g['refPath'].split(':')[-1], 'node': info['node']['refPath'].split('.')[-1],
                                 'pin': pin['name'], 'old': p['old'], 'new': p['new']}
                            if COMMIT:
                                execute_tool(BT + 'set_pin_value', json.dumps({'pin': pin['pin_id'], 'value': p['new']}))
                                m['now'] = execute_tool(BT + 'get_pin_value', json.dumps({'pin': pin['pin_id']}))['returnValue']
                            out['matches'].append(m)
        if COMMIT:
            out['compiled'][bp] = execute_tool(BT + 'compile_blueprint', json.dumps({'blueprint': ref}))['returnValue']
    if COMMIT:
        execute_tool('editor_toolset.toolsets.asset.AssetTools.save_assets', json.dumps({'asset_paths': []}))
    return out
