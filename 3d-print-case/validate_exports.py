"""Read and validate exported STEP and binary STL files. Usage: python validate_exports.py [output_dir]."""
import numpy as np,struct,json,sys
from pathlib import Path
import cadquery as cq
out=Path(sys.argv[1] if len(sys.argv)>1 else Path(__file__).parent/"output")
result={"notice":"Computational geometry checks only; no physical or safety validation.","stl":{},"step":{}}
for p in sorted(out.glob('*.stl')):
 with p.open('rb') as f:
  f.read(80);n=struct.unpack('<I',f.read(4))[0]; a=np.fromfile(f,dtype=np.dtype([('normal','<f4',(3,)),('v','<f4',(3,3)),('att','<u2')]))
 verts=np.round(a['v'].reshape(-1,3),5);u,ind=np.unique(verts,axis=0,return_inverse=True); tri=ind.reshape(-1,3)
 e=np.sort(np.concatenate((tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]])),axis=1);_,ct=np.unique(e,axis=0,return_counts=True)
 closed=bool(np.all(ct==2))
 assert n==len(a) and closed
 result["stl"][p.name]={"triangles":n,"unique_vertices":len(u),"closed_two_faces_per_edge":closed,"min_z_mm":float(verts[:,2].min())}
for p in sorted(out.glob('*.step')):
 s=cq.importers.importStep(str(p)); solids=s.solids().vals()
 valid=all(q.isValid() for q in solids)
 assert len(solids)>0 and valid
 result["step"][p.name]={"solid_count":len(solids),"all_valid":valid}
result["assembly_case_interference_mm3"]=json.loads((out/'metrics.json').read_text())["case_interference_mm3"]
(out/"validation.json").write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
