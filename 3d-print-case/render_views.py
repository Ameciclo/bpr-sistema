"""Technical renders from tessellated CAD geometry, not conceptual illustrations."""
import sys, runpy, numpy as np
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
import cadquery as cq
from functools import lru_cache
HERE=Path(__file__).resolve().parent
D=runpy.run_path(str(HERE/"enclosure.py"))
globals().update(D)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.facecolor':'#f3f6f7','figure.facecolor':'#f3f6f7'})
COL='#182e38'; MUT='#49616c'
def as_shape(obj): return obj.val() if isinstance(obj,cq.Workplane) else obj
cache={}
def mesh(obj):
    s=as_shape(obj); key=id(s)
    verts,tri=s.tessellate(0.12,0.22)
    v=np.array([q.toTuple() for q in verts]); return v[np.array(tri)]
def draw(ax, items, camera=(1,-1,.55), vertical=(0,0,1), title="", note="", labels=[]):
    cam=np.asarray(camera,float); cam/=np.linalg.norm(cam)
    right=np.cross(np.asarray(vertical,float),cam); right/=np.linalg.norm(right)
    up=np.cross(cam,right)
    basis=np.array([right,up,cam]).T
    tris=[]; colors=[]
    light=np.asarray([-.5,-.8,1.1]);light/=np.linalg.norm(light)
    for name,obj,c in items:
        t=mesh(obj); proj=t@basis
        normal=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); norm=np.linalg.norm(normal,axis=1); valid=norm>1e-9
        normal[valid]/=norm[valid,None]
        fac=np.clip(.70+.38*(normal@light),.45,1.06)
        visible=(normal@cam)>1e-7
        tris.extend(proj[visible]); colors.extend(np.clip(np.array(c)[None,:]*fac[visible,None],0,1))
    # Orthographic Z-buffer, so internal faces never draw through the outer shell.
    tris=np.asarray(tris); colors=np.asarray(colors)
    lo=tris[:,:,:2].reshape(-1,2).min(axis=0); hi=tris[:,:,:2].reshape(-1,2).max(axis=0)
    scale=1250/max(hi-lo)
    lo=lo-1.0/scale;hi=hi+1.0/scale
    wh=np.ceil((hi-lo)*scale).astype(int)+1; w,h=map(int,wh)
    screen=tris.copy();screen[:,:,:2]=(screen[:,:,:2]-lo)*scale
    rgb=np.zeros((h,w,3),dtype=np.uint8);rgb[:]=[243,246,247]
    zbuf=np.full((h,w),-np.inf,dtype=np.float32)
    for t,c in zip(screen,colors):
        x0,y0,z0=t[0];x1,y1,z1=t[1];x2,y2,z2=t[2]
        den=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
        if abs(den)<1e-8: continue
        xmin=max(0,int(np.floor(min(x0,x1,x2)))); xmax=min(w-1,int(np.ceil(max(x0,x1,x2))))
        ymin=max(0,int(np.floor(min(y0,y1,y2)))); ymax=min(h-1,int(np.ceil(max(y0,y1,y2))))
        yy,xx=np.ogrid[ymin:ymax+1,xmin:xmax+1]
        q=((y1-y2)*(xx-x2)+(x2-x1)*(yy-y2))/den
        r=((y2-y0)*(xx-x2)+(x0-x2)*(yy-y2))/den
        p=1-q-r
        zz=q*z0+r*z1+p*z2
        zslice=zbuf[ymin:ymax+1,xmin:xmax+1]
        good=(q>=-1e-7)&(r>=-1e-7)&(p>=-1e-7)&(zz>zslice)
        zslice[good]=zz[good]
        rgb[ymin:ymax+1,xmin:xmax+1][good]=np.round(255*c).astype(np.uint8)
    ax.imshow(rgb,origin="lower",extent=(lo[0],lo[0]+(w-1)/scale,lo[1],lo[1]+(h-1)/scale),interpolation="bilinear")
    span=hi-lo;ax.set_xlim(lo[0]-span[0]*.10,hi[0]+span[0]*.10);ax.set_ylim(lo[1]-span[1]*.08,hi[1]+span[1]*.08)
    ax.set_aspect('equal');ax.axis('off')
    ax.set_title(title,loc='left',fontweight='bold',fontsize=15,color=COL,pad=12)
    if note: ax.text(0,-.035,note,transform=ax.transAxes,fontsize=9,va='top',color=MUT,wrap=True)
    for label,point,where in labels:
        x,y,_=np.asarray(point)@basis
        ax.annotate(label,xy=(x,y),xytext=where,textcoords='axes fraction',fontsize=9.3,color=COL,
                    ha='left' if where[0]<.5 else 'right',va='center',
                    arrowprops=dict(arrowstyle='-',color='#607c88',lw=1.15,shrinkA=3,shrinkB=1),
                    bbox=dict(boxstyle='round,pad=.2',fc='#f3f6f7',ec='none',alpha=.93))
def fig(name,panels,figsize=(12,9)):
    f,axs=plt.subplots(1,len(panels),figsize=figsize,squeeze=False)
    for ax,args in zip(axs[0],panels): draw(ax,**args)
    f.subplots_adjust(left=.06,right=.94,bottom=.12,top=.89,wspace=.23)
    f.savefig(OUT/name,dpi=180,bbox_inches='tight',pad_inches=.25);plt.close(f)
B=parts[0]; L=parts[1]; D=parts[2]; U=parts[3]
ant_part=next(p for p in parts if p[0]=="FPC antenna")
fig("07_assembled_v02.png",[
 dict(items=[B,L,U,ant_part],camera=(1,-1,.30),title="V0.2 · lado da rua",note="Antena FPC externa no corpo; abertura USB-C fechada pelo tampão TPU.",labels=[("Tampão USB-C",(0,front-1,usb_center),(.98,.86)),("Encaixe original",(0,front,cap_lo+1),(.02,.64)),("FPC adesiva",(0,bmin-.4,ant_z+antenna_length/2),(.98,.40))]),
 dict(items=[B,L],camera=(1,1,.38),title="V0.2 · lado do selim",note="Corpo e abraçadeiras da V0.1 preservados. Comprimento total: 89,9 mm.",labels=[("Cabeça de 26,2 mm",(0,cmax,head_top-5),(.97,.84)),("Abraçadeiras",(0,bmax+3,tie_zs[1]),(.02,.48))])],(11,8))
# Actual half cut of shell, divider shown with cut as insulating barrier; electronics left complete.
cutter=box(52,0,-2,102,100,head_top+5)
section=[("body",body.cut(cutter),(.22,.40,.48)),("head",lid.cut(cutter),(.34,.55,.62)),
         ("separator",divider.cut(cutter),(.83,.73,.52))]+[p for p in parts[4:] if p[0] not in ("USB cover TPU","Coax")]
fig("08_cutaway_v02.png",[
 dict(items=section,camera=(1,-.27,.15),title="Corte longitudinal",note="XIAO deitado com chips voltados ao teto. Resistores e soldas abaixo; isolação do contato por divisória.",labels=[("Chips → teto",(0,board_y,board_top+1),(.03,.94)),("PCB horizontal",(0,board_y,board_z+.5),(.98,.84)),("3,5 mm livres para soldas",(0,board_y,board_z-1.7),(.98,.73)),("Divisória 1,6 mm",(0,0,separator_z+.7),(.02,.67)),("Contato positivo",(0,0,pos_z),(.98,.59)),("18650",(0,0,cell_lo+32),(.02,.37)),("Mola",(0,0,plate_z+2),(.98,.10))])],(8,10))
# Enlarged electronic head with local exploded offsets, not whole battery.
head_ex=[]
head_offsets={"Head":(0,0,57),"Insulating separator":(0,0,0),"Positive contact":(0,-14,-3),
 "XIAO PCB":(0,0,19),"XIAO components":(0,0,19),"USB-C":(0,0,19),"R1":(0,0,19),"R2":(0,0,19),
 "Protection reserve":(19,0,5),"USB cover TPU":(0,-13,57)}
for n,o,c in parts:
    if n in head_offsets: head_ex.append((n,as_shape(o).translate(cq.Vector(*head_offsets[n])),c))
fig("09_head_exploded_v02.png",[
 dict(items=head_ex,camera=(1,-1,.58),title="Cabeça eletrônica · montagem",note="Carcaça, placa XIAO e cartucho isolante. O contato positivo entra nas guias no cartucho antes de inseri-lo.",labels=[("Carcaça da tampa",(0,0,head_top+57),(.82,.94)),("Tampão TPU",(0,front-12,usb_center+57),(.03,.76)),("Chips e USB-C",(0,board_y,board_top+20),(.98,.62)),("PCB, região inferior livre",(0,board_y,board_z+19),(.02,.48)),("Proteção (reserva)",(19,0,separator_top+6),(.98,.32)),("Divisória + suporte",(0,0,separator_top),(.03,.19)),("Contato positivo",(0,-14,pos_z-3),(.98,.06))])],(9,9))
# View underside of cap (from open end) shows top-face pads and four short-edge clips.
fig("10_pcb_mount_usb_v02.png",[
 dict(items=[L],camera=(.55,-.70,-1),vertical=(0,-1,0),title="Tampa vista pela boca",note="Quatro apoios recebem a face superior do PCB; os ganchos ficam nos lados curtos.",labels=[("Apoios superiores",(xiao_clip_x,board_ymax-.5,board_top),(.98,.84)),("Travas curtas flexíveis",(-xiao_clip_x,board_ymax+.3,board_z-.5),(.02,.60)),("Entrada USB-C",(0,front,usb_center),(.96,.14))]),
 dict(items=[("cap",lid.cut(box(52,0,cap_lo-1,102,100,head_top-cap_lo+4)),(.34,.55,.62)),
             ("PCB",pcb,(.03,.42,.20)),("chips",chips,(.16,.17,.18)),("USB",usb,(.7,.74,.76)),
             ("R1",resistors[0],(.67,.44,.27)),("R2",resistors[1],(.67,.44,.27)),
             ("separator",divider,(.83,.73,.52)),("positive",positive,(.81,.75,.50))],
      camera=(1,-.38,.23),title="Corte da tampa isolada",note="Conector lateral acessível com a tampa instalada; área de solda não recebe pressão.",labels=[("USB-C",(0,board_ymin,usb_center),(.02,.75)),("Face superior encostada",(0,board_y,board_top),(.98,.84)),("Folga sob PCB",(0,board_y,board_z-2),(.98,.49)),("Contato separado",(0,0,pos_z),(.04,.15))])],(13,7))
print("Rendered the four V0.2 CAD drawings.")
