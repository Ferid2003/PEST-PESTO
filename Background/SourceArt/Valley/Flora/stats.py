from pathlib import Path
from pxr import Usd,UsdGeom
import collections,numpy as np
folder=Path(__file__).resolve().parents[1]/'Fab/tree_aleppo_pine_01_usd'
for c in 'ABCD':
    stage=Usd.Stage.Open(str(folder/('Tree_Aleppo_Pine_01_'+c+'.usd')))
    for p in stage.Traverse():
        if p.GetTypeName()=='PointInstancer':
            pi=UsdGeom.PointInstancer(p)
            print(c,p.GetName(),collections.Counter(pi.GetProtoIndicesAttr().Get()),[x.name for x in pi.GetPrototypesRel().GetTargets()],pi.GetExtentAttr().Get())
        if c=='C' and p.GetTypeName()=='Mesh':
            print(p.GetName(),len(p.GetAttribute('points').Get()),collections.Counter(p.GetAttribute('faceVertexCounts').Get()),[(a.GetName(),len(a.GetAttribute('indices').Get())) for a in p.GetChildren()],np.min(p.GetAttribute('points').Get(),0),np.max(p.GetAttribute('points').Get(),0))
