"""Writes ../PP_Backdrop.terrain, a Gaea 3 graph for the valley backdrop.

File(PP_Guide.png) -> Warp -> Stratify -> Erosion2 -> Thermal -> Snow -> Export (PNG16 height)
Masks saved as PNG16: Flow, Wear, Deposits (Erosion2), Scree (Thermal deposits), Snow.
Build output goes to ../Build. Terrain size 8000 m, height range 2000 m (matches guide.py).
"""
import json, pathlib, itertools
HERE = pathlib.Path(__file__).resolve().parent.parent
_id = itertools.count(1)
def nid(): return str(next(_id))

nodes = {}
def node(i, typ, name, x, props=None, ports=(('In', 'PrimaryIn, Required'), ('Out', 'PrimaryOut')), save=None):
    me = nid()
    n = {'$id': me, '$type': f'QuadSpinner.Gaea.Nodes.{typ}, Gaea.Nodes'}
    n.update(props or {})
    n.update({'Id': i, 'Name': name, 'Position': {'$id': nid(), 'X': 26000. + x * 320, 'Y': 26000.}})
    if save:
        n['SaveDefinition'] = {'$id': nid(), 'Node': i, 'Filename': save, 'Format': 'PNG16', 'IsEnabled': True,
                               'DisabledInProfiles': {'$id': nid(), '$values': []}}
    n['Directives'] = []
    n['Ports'] = {'$id': nid(), '$values': [{'$id': nid(), 'Name': p, 'DisplayName': p, 'Type': t, 'Parent': {'$ref': me}} for p, t in ports]}
    n['Modifiers'] = {'$id': nid(), '$values': []}
    nodes[str(i)] = n
    return n

def link(src, sport, dst, dport='In'):
    for p in nodes[str(dst)]['Ports']['$values']:
        if p['Name'] == dport:
            p['Record'] = {'$id': nid(), 'From': src, 'To': dst, 'FromPort': sport, 'ToPort': dport, 'IsValid': True}
            return
    raise KeyError(dport)

root_id = nid(); asset_id = nid(); terr_id = nid(); terrain_guid = 'b7d1c0de-5e57-4a11-9a77-ba5ec0a11e70'
nodes_id = nid()
node(10, 'Import', 'Guide', 0, {'Filename': str(HERE / 'Guide' / 'PP_Guide.png'), 'RelativePath': False, 'IsRGB': False},
     ports=(('In', 'PrimaryIn'), ('Out', 'PrimaryOut')))
node(20, 'Warp', 'Warp', 1, {'Size': .35, 'Roughness': .55, 'Seed': 18444, 'Iterations': 2},
     ports=(('In', 'PrimaryIn, Required'), ('Out', 'PrimaryOut'), ('Modulator', 'In')))
node(30, 'Stratify', 'Limestone strata', 2, {'Seed': 15250, 'Direction': 82, 'Spacing': .3, 'Shape': .4, 'Octaves': 9,
     'TiltAmount': .25, 'Intensity': .45}, ports=(('In', 'PrimaryIn, Required'), ('Out', 'PrimaryOut'), ('Layers', 'Out')))
node(40, 'Erosion2', 'Erosion', 3, {'Seed': 5464, 'Version': 2, 'Downcutting': .28, 'ErosionScale': 5000., 'Duration': 60.,
     'BedLoadDischargeAmount': .7, 'CoarseSedimentsDischargeAmount': .25, 'DepositionBoost': .5, 'Shape': .3,
     'ShapeSharpness': .35, 'ShapeDetailScale': 1.}, ports=(('In', 'PrimaryIn, Required'), ('Out', 'PrimaryOut'),
     ('Precipitation', 'In'), ('Flow', 'Out'), ('Wear', 'Out'), ('Deposits', 'Out')))
node(50, 'Thermal', 'Scree', 4, {'Mode': 'V3Experimental', 'Seed': 48781, 'Angle': 34., 'Strength': .05, 'TalusRunout': 1.,
     'TalusProduction': 8., 'SedimentRemoval': .6, 'FeatureScale': 120., 'Duration': .3, 'Anisotropy': .1},
     ports=(('In', 'PrimaryIn, Required'), ('Out', 'PrimaryOut'), ('LooseIn', 'In'), ('Wear', 'Out'), ('AreaMask', 'In'),
            ('SedimentRemoval', 'In'), ('Deposits', 'Out'), ('DebrisHash', 'Out')))
node(60, 'Snow', 'Snow', 5, {'Duration': .3, 'Intensity': .35, 'SettleThaw': .55, 'MeltType': 'Directional', 'Melt': .45,
     'Direction': 200, 'SnowLine': .62, 'SlipOffAngle': 36., 'Seed': 26721},
     ports=(('In', 'PrimaryIn, Required'), ('Out', 'PrimaryOut'), ('SnowMap', 'In'), ('MeltMap', 'In'), ('Snow', 'Out'),
            ('Hard', 'Out'), ('Depth', 'Out')))
node(70, 'Export', 'Height', 6, {'Format': 'GaeaRaw', 'Location': 'Explicit', 'OutputPath': ''}, save='Height')
nodes['70']['SaveDefinition']['IsExportableNode'] = True
for i, (name, src, port) in enumerate([('Flow', 40, 'Flow'), ('Wear', 40, 'Wear'), ('Deposits', 40, 'Deposits'),
                                       ('ScreeMask', 50, 'Deposits'), ('SnowMask', 60, 'Snow')]):
    nid_ = 80 + i
    node(nid_, 'Adjust', name, 4 + i, {}, save=name)
    link(src, port, nid_)
link(10, 'Out', 20); link(20, 'Out', 30); link(30, 'Out', 40); link(40, 'Out', 50); link(50, 'Out', 60); link(60, 'Out', 70)

bd = {'$id': nid(), 'Mode': {'$id': nid(), 'Type': 'Standard'}, 'Scope': {'$id': nid()},
      'Sizing': {'$id': nid(), 'Resolution': 2048, 'BakeResolution': 2048, 'BucketResolution': 2048, 'EdgeBlending': .25},
      'Tiles': {'$id': nid(), 'Resolution': 1024, 'CountPerAxis': 2, 'Naming': {'$id': nid(), 'ZeroIndex': True, 'Pattern': '_y%Y%_x%X%'}},
      'Output': {'$id': nid(), 'Destination': str(HERE / 'Build'), 'OrganizeFiles': 'NodeSubFolder', 'ColorSpace': 'sRGB'},
      'Runtime': {'$id': nid()}}
doc = {'$id': root_id, 'Assets': {'$id': asset_id, '$values': [{
    '$id': nid(),
    'Terrain': {'$id': terr_id, 'Id': terrain_guid, 'Nodes': {'$id': nodes_id, **nodes},
                'Groups': {'$id': nid()}, 'Notes': {'$id': nid()},
                'GraphTabs': {'$id': nid(), '$values': [{'$id': nid(), 'Name': 'Valley backdrop', 'Color': 'Brass', 'ZoomFactor': .6,
                                                       'ViewportLocation': {'$id': nid(), 'X': 26000., 'Y': 25800.}}]},
                'Width': 8000., 'Height': 2000., 'Ratio': .25, 'Regions': {'$id': nid(), '$values': []}},
    'Automation': {'$id': nid(), 'Bindings': {'$id': nid(), '$values': []}, 'Expressions': {'$id': nid()}, 'Variables': {'$id': nid()}},
    'BuildDefinition': bd,
    'State': {'$id': nid(), 'BakeResolution': 2048, 'PreviewResolution': 1024, 'HDResolution': 2048, 'SelectedNode': 70,
              'NodeBookmarks': {'$id': nid(), '$values': []}},
    'BuildProfiles': {'$id': nid()},
    'Annotations': {'$id': nid(), 'Version': 1, 'Items': {'$id': nid(), '$values': []}}}]},
    'Id': '7a11e700', 'Branch': 1, 'Macros': {'$id': nid(), '$values': []},
    'Metadata': {'$id': nid(), 'Name': 'PP_Backdrop', 'Description': 'Pest & Pesto valley backdrop, 8 x 8 km',
                 'Version': '3.0.0.0', 'Edition': 'Community', 'Owner': '', 'DateCreated': '2026-12-19 00:00:00Z',
                 'DateLastBuilt': '2026-12-19 00:00:00Z', 'DateLastSaved': '2026-12-19 00:00:00Z', 'ModifiedVersion': '3.0.0.0'}}
(HERE / 'PP_Backdrop.terrain').write_text(json.dumps(doc, indent=2), encoding='utf-8')
print('wrote', HERE / 'PP_Backdrop.terrain')
