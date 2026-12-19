from pathlib import Path
from pxr import Usd,UsdGeom
import collections
folder=Path(__file__).resolve().parents[1]/'Fab/tree_aleppo_pine_01_usd'
for name in ['Tree_Aleppo_Pine_01_C','AleppoPine_Branches']:
    stage=Usd.Stage.Open(str(folder/(name+'.usd')))
    print(UsdGeom.GetStageMetersPerUnit(stage),UsdGeom.GetStageUpAxis(stage))
    print(collections.Counter(p.GetTypeName() for p in stage.Traverse()))
    for p in list(stage.Traverse())[:15]:
        print(p.GetPath(),p.GetTypeName())
    for kind in ['Mesh','PointInstancer','Material']:
        p=next((p for p in stage.Traverse() if p.GetTypeName()==kind),None)
        if p:
            print(kind,p.GetPath(),[(a.GetName(),str(a.GetTypeName())) for a in p.GetAttributes() if a.HasAuthoredValue()])
            print([str(a.GetTargets())[:240] for a in p.GetRelationships()])
            if kind=='Mesh':print(len(UsdGeom.Mesh(p).GetPointsAttr().Get()))
