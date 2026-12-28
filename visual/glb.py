#!/usr/bin/env python3
"""Extrude verified geometry to glTF. Full matrix via GPU instancing, detail via standard nodes."""
import sys,json,struct,hashlib,re,os
from pathlib import Path
import gdstk
import numpy as np
sys.path.insert(0,'phys')
from metrology import rectangles
from geometry import METALS,D25

def srgb(hexcolor):
    v=np.array(list(bytes.fromhex(hexcolor[1:])))/255.
    return list(np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4))+[1.]

def faces(size):
    # Buffer coordinates are in um. glTF is y-up, with negative Z pointing north.
    p=[];norm=[]
    for dim in range(3):
        for sign in (1,-1):
            idx=(dim+1)%3
            normal=np.eye(3)[dim]*sign
            corners=[]
            for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                vertex=normal.copy();vertex[idx]=x;vertex[(idx+1)%3]=y*sign
                corners.append(vertex*size/2)
            for v in [0,1,2,0,2,3]:
                p.append(corners[v]);norm.append(normal)
    return p,norm

class Model:
    def __init__(self,full,h):
        self.full=full
        self.blob=bytearray()
        self.data=dict(asset={'version':'2.0','generator':'OMEGA SG13G2 measured boxes, display scale 1 unit per um'},
            scene=0,scenes=[{'nodes':[]}],nodes=[],meshes=[],accessors=[],bufferViews=[],materials=[],
            extras={'input_sha256':h,'axes':'GDS X, z height, -GDS Y','unit':'um','display_scale':1000000})
        if full:
            self.data['extensionsUsed']=self.data['extensionsRequired']=['EXT_mesh_gpu_instancing']
    def put(self,val):
        arr=np.asarray(val,dtype='<f4')
        i=len(self.data['accessors'])
        self.data['bufferViews'].append(dict(buffer=0,byteOffset=len(self.blob),byteLength=arr.nbytes,target=34962))
        self.blob.extend(arr.tobytes())
        self.data['accessors'].append(dict(bufferView=i,byteOffset=0,componentType=5126,type='VEC3',count=len(arr),
            min=arr.min(axis=0).tolist(),max=arr.max(axis=0).tolist()))
        return i
    def layer(self,m,boxes):
        name,color=METALS[m]
        # boxes are x1,y1,x2,y2,z1,z2 in integer nm
        size=boxes[:,[2,5,3]]-boxes[:,[0,4,1]]
        assert (size==size[0]).all()
        centers=(boxes[:,[2,5,3]]+boxes[:,[0,4,1]])*np.array([1,1,-1])/2000
        verts,norm=faces(size[0]/1000)
        idx=len(self.data['meshes'])
        self.data['materials'].append(dict(name=name,pbrMetallicRoughness=dict(
            baseColorFactor=srgb(color),metallicFactor=.25,roughnessFactor=.43)))
        self.data['meshes'].append(dict(name=name,primitives=[dict(
            attributes=dict(POSITION=self.put(verts),NORMAL=self.put(norm)),material=idx,mode=4)]))
        if self.full:
            nodes=[dict(name=name,mesh=idx,extensions={'EXT_mesh_gpu_instancing':{
                'attributes':{'TRANSLATION':self.put(centers)}}})]
        else:
            nodes=[dict(name=f'{name}_{i}',mesh=idx,translation=c.tolist()) for i,c in enumerate(centers)]
        for n in nodes:
            self.data['scenes'][0]['nodes'].append(len(self.data['nodes']))
            self.data['nodes'].append(n)
    def write(self,file):
        self.data['buffers']=[dict(byteLength=len(self.blob))]
        raw=json.dumps(self.data,separators=(',',':')).encode()
        raw+=b' '*((-len(raw))%4)
        with file.open('wb') as w:
            w.write(struct.pack('<4sIII4s',b'glTF',2,28+len(raw)+len(self.blob),len(raw),b'JSON'))
            w.write(raw)
            w.write(struct.pack('<I4s',len(self.blob),b'BIN\0'))
            w.write(self.blob)

def verify(file,expected):
    data=file.read_bytes()
    magic,version,total,n,typ=struct.unpack('<4sIII4s',data[:20])
    assert (magic,version,total,typ)==(b'glTF',2,len(data),b'JSON')
    desc=json.loads(data[20:n+20])
    assert data[n+24:n+28]==b'BIN\0'
    def get(i):
        view=desc['bufferViews'][i]
        return np.frombuffer(data,dtype='<f4',offset=28+n+view['byteOffset'],count=view['byteLength']//4).reshape(-1,3)
    names={v[0]:k for k,v in METALS.items()}
    counts={}
    for idx,mesh in enumerate(desc['meshes']):
        m=names[mesh['name']]
        p=mesh['primitives'][0]
        verts=get(p['attributes']['POSITION'])
        nodes=[x for x in desc['nodes'] if x['mesh']==idx]
        if 'extensions' in nodes[0]:
            xyz=get(nodes[0]['extensions']['EXT_mesh_gpu_instancing']['attributes']['TRANSLATION'])
        else:xyz=np.array([x['translation'] for x in nodes])
        lo=np.rint((xyz+verts.min(axis=0))*1000).astype('int32')
        hi=np.rint((xyz+verts.max(axis=0))*1000).astype('int32')
        recovered=np.c_[lo[:,0],-hi[:,2],hi[:,0],-lo[:,2],lo[:,1],hi[:,1]]
        assert np.array_equal(recovered,expected[m]),m
        counts[m]=len(xyz)
    return dict(file=str(file),sha256=hashlib.sha256(data).hexdigest(),counts=counts,
                roundtrip='every bounding box in integer nm matched',units='1 displayed unit per um')

def main(path):
    info=json.loads(Path('reports/geometry.json').read_text())['streams'][0]
    h=hashlib.sha256(path.read_bytes()).hexdigest()
    assert h==info['sha256']
    lib=gdstk.read_gds(path)
    top,=lib.top_level()
    results=[]
    for full,stem in [(False,'crossings'),(True,'grid_1000x1000')]:
        g=Model(full,h); boxes={}
        if full:
            for m in [50,66,67]:
                r=rectangles(top,m,(info['first_center_nm'][0]-200)/1000,41.5)
                z,t=map(float,re.search(r'z\('+METALS[m][0]+r',.*?zstart: ([0-9.]+),\s+height: ([0-9.]+)',D25.read_text()).groups())
                z1,z2=round(z*1000),round((z+t)*1000)
                assert len(r)==(1000000 if m==66 else 1000)
                boxes[m]=np.column_stack([r,np.full(len(r),z1,dtype='int32'),np.full(len(r),z2,dtype='int32')])
        else:
            a=np.array(json.loads(Path('figures/crop.json').read_text())['boxes_nm'])
            boxes={m:a[a[:,0]==m,1:] for m in [50,66,67]}
        for m in [50,66,67]:g.layer(m,boxes[m])
        dst=Path('figures')/(stem+'.glb')
        g.write(dst)
        results.append(verify(dst,boxes))
        print(results[-1])
    Path('reports/glb.json').write_text(json.dumps(dict(input_sha256=h,models=results),indent=2)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]))
