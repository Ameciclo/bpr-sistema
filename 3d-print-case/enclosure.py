"""Parametric saddle IoT enclosure, revision 0.2 · transverse PCB. All dimensions mm.
Run: python enclosure.py [parameters.json] [output_directory]
Requires CadQuery 2.7 (pip install cadquery). Axes: cell axis Z, saddle side +Y.
STL lid is exported roof-down; STEP lid is exported in assembled position.
"""
from pathlib import Path
import sys, json, math
import cadquery as cq

HERE=Path(__file__).resolve().parent
P=json.loads(Path(sys.argv[1] if len(sys.argv)>1 else HERE/'parameters.json').read_text())
OUT=Path(sys.argv[2] if len(sys.argv)>2 else HERE/'output'); OUT.mkdir(parents=True,exist_ok=True)
globals().update(P)
eps=0.05
# Derive minimum rectangular cell chamber including short-slide contact insertion.
ix=max(battery_diameter+2*battery_radial_clearance, contact_width+2*(contact_gap+contact_groove_wall+0.5))
iy=max(battery_diameter+2*battery_radial_clearance,contact_height+2*(contact_slide_distance+0.35))
bx=ix+2*wall; by=iy+2*wall+wire_channel_depth
yc=wire_channel_depth/2
bmin=-iy/2-wall; bmax=iy/2+wall+wire_channel_depth
ci_x=bx+2*assembly_clearance
ci_y=by+2*assembly_clearance
# Keep overlap/case dimensions identical to revision 0.1.
cx=ci_x+2*wall; cy=ci_y+2*wall
cmin=yc-ci_y/2; cmax=yc+ci_y/2
front=yc-cy/2
plate_z=wall+solder_clearance+0.2
spring_work=spring_free_height-spring_compression
cell_lo=plate_z+contact_thickness+spring_work
cell_hi=cell_lo+battery_length
body_top=cell_hi-battery_extraction_reveal
cap_lo=body_top-lid_overlap
pos_z=cell_hi+positive_contact_projection
pos_top=pos_z+contact_thickness
separator_z=pos_top+solder_clearance+0.05
separator_top=separator_z+separator_thickness
board_z=separator_top+solder_under_clearance
board_top=board_z+xiao_pcb_thickness
# The USB connector faces the front (-Y); PCB is parallel to the cap roof.
board_ymin=cmin+xiao_usb_setback
board_y=board_ymin+xiao_length/2
board_ymax=board_y+xiao_length/2
usb_center=board_top+usb_connector_height/2
head_top=max(board_top+xiao_top_component_height+xiao_roof_clearance+wall,
             usb_center+usb_opening_height/2+1.45)
roof_in=head_top-wall
ant_z=cap_lo-antenna_body_gap_from_seam-antenna_length
coax_z=board_z-0.20
# Assert space for the loose hand-soldered region; do not let the walls become PCB gauges.
assert xiao_width+2*solder_side_allowance+2*assembly_clearance < ci_x
assert board_ymax+solder_end_allowance < min(cmax-assembly_clearance,bmax-0.8)-0.25
assert board_ymin >= cmin+0.2
assert ant_z > 5 and antenna_width < bx-2*external_radius
assert usb_opening_height > usb_connector_height+1 and usb_opening_width > usb_connector_width+1
assert separator_thickness>=1.2 and solder_under_clearance>=2
assert usb_plug_stem < wall+xiao_usb_setback-0.3
tie_zs=[body_top/2-tie_spacing/2,body_top/2+tie_spacing/2]
assert spring_work>0 and spring_compression>0
assert wire_channel_depth>=wire_diameter_max+0.15
assert lid_overlap>=snap_length+2
assert snap_projection>assembly_clearance and snap_projection<assembly_clearance+wall-0.8
assert tie_zs[0]>tie_width/2+tie_outer_wall and tie_zs[1]<cap_lo-tie_width/2-tie_outer_wall
assert contact_slide_distance>contact_engagement+contact_gap
assert 0<external_radius<min(bx,by)/2
assert xiao_edge_keepout>0.4
assert antenna_width<ci_x-1
assert abs(tie_orientation_degrees)<=25, "Keep the two transverse tie tunnels within ±25°."
assert abs(tie_orientation_degrees)<1e-6 or tie_zs[1]+abs(math.sin(math.radians(tie_orientation_degrees))*tie_length/2)+tie_width/2+tie_outer_wall<cap_lo, "Upper rotated tunnel collides with lid"

def box(x,y,z,dx,dy,dz):
    return cq.Workplane("XY").box(dx,dy,dz,centered=(True,True,False)).translate((x,y,z))
def rounded(x,y,z,dx,dy,dz,r):
    w=box(x,y,z,dx,dy,dz)
    return w.edges("|Z").fillet(min(r,dx/2-0.01,dy/2-0.01)) if r>0 else w
def xz_poly(points,y,depth):
    # XZ workplane normal points -Y; y denotes center of extrusion.
    return cq.Workplane("XZ",origin=(0,y+depth/2,0)).polyline(points).close().extrude(depth)
def add(a,b):
    return a.union(b)

body=rounded(0,yc,0,bx,by,body_top,external_radius)
body=body.cut(rounded(0,0,wall,ix,iy,body_top-wall+1,max(0.7,external_radius-wall/2)))
# Fully recessed wire route, open toward cell chamber; depth preserves external wall.
body=body.cut(box(0,iy/2+wire_channel_depth/2-eps,wall,wire_channel_width,wire_channel_depth+2*eps,body_top-wall+1))
# Low contact pocket with ledges and drop-and-short-slide rails.
# Rail pair carries force on its ledges; short lips capture the far plate edge.
cw,ch,ct,cg=contact_width,contact_height,contact_thickness,contact_gap
rail_x=cw/2+cg+contact_groove_wall/2
rail_end=ch/2-contact_engagement/2
def bottom_holder():
    h=None
    for s in (-1,1):
        # bottom bearing ledge leaves the solder well and wire path open in centre.
        ledge=box(s*(cw/2-0.3),0,wall,2.4,ch+2*cg,plate_z-wall)
        side=box(s*rail_x,0,plate_z-eps,contact_groove_wall,ch+2*cg,ct+cg+0.75)
        lip=box(s*(cw/2+cg-contact_groove_lip/2),rail_end,plate_z+ct+cg,contact_groove_lip+2*cg,contact_engagement+cg,0.75)
        h=ledge.union(side).union(lip) if h is None else h.union(ledge).union(side).union(lip)
    # Rear stops avoid central wire path, two short raised stops.
    for s in (-1,1):
        h=h.union(box(s*(cw/2-1),ch/2+cg+0.4,wall,2.4,0.8,plate_z-wall+ct+cg+0.55))
    # low nose blocks on front edge; plate crosses by tilting slightly before engaging lips.
    for s in (-1,1):
        h=h.union(box(s*(cw/2-0.6),-ch/2-cg-0.3,wall,1.4,0.6,plate_z-wall+0.35))
    return h
body=body.union(bottom_holder())
# Longitudinal smooth broad support ribs, clear of recessed wire.
for s in (-1,1):
    h=body_top-wall-6
    body=body.union(rounded(s*(ix/2-retention_rib_projection/2),0,wall+3,retention_rib_projection+0.15,3.0,h,0.2))
# Front/back locating pads: anti-rattle supports, wire remains recessed.
for s in (-1,1):
    body=body.union(rounded(s*3.2,-iy/2+retention_rib_projection/2,wall+3,2.6,retention_rib_projection+0.15,body_top-wall-6,0.2))
# Closed reinforced cable-tie tunnels, transverse X. Rounded profile with short roof span.
# Rotatable in XZ plane about the mount-normal axis; no bore into cell chamber.
for z in tie_zs:
    od=tie_height+tie_outer_wall+0.65
    outer=rounded(0,bmax+od/2-0.45,z-(tie_width+2*tie_outer_wall)/2,tie_length,od+0.9,tie_width+2*tie_outer_wall,0.6)
    # Slot cross-section YZ: round the four entry edges; slot passes X.
    tunnel=box(0,bmax+tie_height/2+0.4,z-tie_width/2,tie_length+2,tie_height,tie_width)
    tunnel=tunnel.edges("|X").fillet(min(0.65,tie_height/2-0.05,tie_width/2-0.05))
    # chamfer entrance with short enlarged rounded pockets, no intrusion through inner wall
    for s in (-1,1):
        mouth=box(s*(tie_length/2-0.15),bmax+tie_height/2+0.4,z-tie_width/2-0.3,1.1,tie_height+0.5,tie_width+0.6)
        mouth=mouth.edges("|X").fillet(0.65)
        tunnel=tunnel.union(mouth)
    loop=outer.cut(tunnel)
    if tie_orientation_degrees: loop=loop.rotate((0,bmax,z),(0,bmax+1,z),tie_orientation_degrees)
    body=body.union(loop)
# Broad ramped snap bumps, integral body. Lid wall elastically opens ≈0.45 mm per side.
snap_mid=body_top-lid_overlap/2
for s in (-1,1):
    pts=[(s*(bx/2-0.35),snap_mid-snap_length/2),(s*(bx/2+snap_projection),snap_mid-0.60),
         (s*(bx/2+snap_projection),snap_mid+0.60),(s*(bx/2-0.35),snap_mid+snap_length/2)]
    body=body.union(xz_poly(pts,yc,snap_width))
# Exterior negative marking (engraved, 0.45 mm).
body=body.cut(box(0,bmin+0.15,5,5,0.9,0.8))
body=body.clean()

# Lid with external 0.6 mm lower-edge bevel forming a shallow glue fillet.
lid_outer=rounded(0,yc,cap_lo,cx,cy,head_top-cap_lo,external_radius+0.8)
try: lid_outer=lid_outer.edges("<Z").chamfer(0.6)
except Exception: pass
lid=lid_outer.cut(rounded(0,yc,cap_lo-1,ci_x,ci_y,head_top-wall-cap_lo+1,max(0.8,external_radius+assembly_clearance)))
# Closed recesses for snaps, remaining outer wall >= 1.2 mm.
for s in (-1,1):
    inner=ci_x/2
    depth=snap_projection-assembly_clearance+0.28
    pocket=box(s*(inner+depth/2-eps),yc,snap_mid-snap_length/2-0.3,depth+eps,snap_width+0.6,snap_length+0.6)
    lid=lid.cut(pocket)
    # Narrow side stops preserve passage for the wide solder envelope at the mouth.
    # The two larger rear stops carry the axial stop force on the original body rim.
    stop_inner=bx/2-0.18
    lid=lid.union(box(s*(stop_inner+(ci_x/2-stop_inner+0.4)/2),0,body_top,ci_x/2-stop_inner+0.4,6,1.5))
    rear_stop_y=bmax-0.8
    lid=lid.union(box(s*5.6,(rear_stop_y+cmax+0.4)/2,body_top,4.2,cmax+0.4-rear_stop_y,1.5))
assert xiao_width+2*solder_side_allowance < 2*(bx/2-0.18)-0.35, "Solder envelope is too wide to pass the rim stops."
# Dedicated labyrinth vent along away-from-saddle face. Leave lower exit UNSEALED.
lid=lid.cut(box(0,cmin-vent_depth/2+eps,cap_lo-0.5,vent_width,vent_depth+2*eps,body_top-cap_lo+2.0))
# Vent identification notch on outside of the lower lip, NOT a second opening.
lid=lid.cut(box(0,yc-cy/2+0.15,cap_lo+1.0,vent_width+1.5,0.65,0.45))
# Separator is a small removable internal cartridge: solid barrier + positive contact holder.
# Leave contact-rail solder well underneath, and use two offset edge passages for wires.
# Narrow centre clears the two rim stops when installing from mouth; ears bypass those stops.
stop_inner=bx/2-0.55
sep_w=2*(stop_inner-separator_clearance)
sep_l=ci_y-2*(separator_clearance+0.35)-1.0
divider=rounded(0,yc,separator_z,sep_w,sep_l,separator_thickness,1.4)
holder=bottom_holder().rotate((0,0,0),(0,1,0),180).translate((0,0,pos_top+plate_z))
divider=divider.union(holder)
# Four broad ears on the cartridge sit on four upper wall stops; two pairs of ramped ears
# snap into blind pockets. Positive cell spring force points toward those stops.
ear_y=[yc-6.5,yc+6.5]
ear_half=2.2
for s in (-1,1):
    for yy in ear_y:
        x0=sep_w/2-0.2
        x1=ci_x/2-assembly_clearance
        divider=divider.union(box(s*(x0+x1)/2,yy,separator_z,x1-x0,2*ear_half,separator_thickness))
        div_snap=ci_x/2+separator_snap_projection
        pts=[(s*(x1-0.25),separator_z+0.05),(s*div_snap,separator_z+0.65),
             (s*div_snap,separator_top-0.50),(s*(x1-0.25),separator_top-0.05)]
        divider=divider.union(xz_poly(pts,yy,2*ear_half-0.4))
        # pocket follows the ear, retains it downwards and has a fixed upper stop
        depth=separator_snap_projection+assembly_clearance
        lid=lid.cut(box(s*(ci_x/2+depth/2-eps),yy,separator_z-0.18,depth+eps,2*ear_half+0.6,separator_thickness+0.35))
        # hard stop at the top, outside solder envelope except its very edge
        stop_x0=ci_x/2-0.82; stop_x1=ci_x/2+0.45
        lid=lid.union(box(s*(stop_x0+stop_x1)/2,yy,separator_top+0.1,stop_x1-stop_x0,2*ear_half,1.0))
# Wire slots at opposite edges; barrier remains solid directly over positive terminal.
# Positive lead routes through an offset hole at +Y, negative through perimeter recess.
positive_hole_y=ch/2+1.8
divider=divider.cut(cq.Workplane("XY").center(0,positive_hole_y).circle(1.4).extrude(separator_thickness+0.8).translate((0,0,separator_z-0.4)))
divider=divider.cut(box(0,yc+sep_l/2-0.35,separator_z-0.1,wire_channel_width,2.2,separator_thickness+0.2))
# Two shallow gripping recesses give nonmetallic extraction tool access without prying on PCB.
for s in (-1,1):
    divider=divider.cut(box(s*(sep_w/2-0.40),yc,separator_z-0.2,1.6,3.0,separator_thickness+0.4))
divider=divider.clean()

# PCB positioning referenced exclusively from its top face; keep long castellated edges open.
# Top face seats on four pads at short-end corners. Front edge enters fixed USB-side catches;
# rear edge snaps under two roof-anchored flex arms. No rails surrounding soldered long edges.
def yz_poly(points,x,depth):
    # local YZ plane extrudes +X
    return cq.Workplane("YZ",origin=(x-depth/2,0,0)).polyline(points).close().extrude(depth)
for s in (-1,1):
    xx=s*xiao_clip_x
    for edge,dy in ((board_ymin,1),(board_ymax,-1)):
        # Seat from component face, just inside short edge (bare PCB keepout at corners).
        pad_y=edge+dy*0.58
        lid=lid.union(box(xx,pad_y,board_top,xiao_clip_width,1.05,roof_in-board_top+0.10))
    # front: fixed catch, USB first. Small hook only on short edge, not on soldered long sides.
    fy0=cmin-0.25; fy1=board_ymin-xiao_clip_flex_clearance
    front_neck=box(xx,(fy0+fy1)/2,board_z-0.70,xiao_clip_width+0.5,fy1-fy0,roof_in-board_z+0.85)
    front_hook=box(xx,board_ymin+(xiao_clip_capture-xiao_clip_flex_clearance)/2,board_z-0.70,xiao_clip_width+0.5,xiao_clip_capture+xiao_clip_flex_clearance+0.15,0.52)
    lid=lid.union(front_neck).union(front_hook)
    # rear: short-end latch with insertion ramp, free on the -Z side, attached to roof.
    rear_in=board_ymax+xiao_clip_flex_clearance
    rear_out=rear_in+1.15
    beam=box(xx,(rear_in+rear_out)/2,board_z-0.82,xiao_clip_width+0.4,rear_out-rear_in,roof_in-board_z+0.95)
    hook=yz_poly([(rear_in+0.2,board_z-0.9),(rear_out,board_z-0.9),
                  (rear_out,board_z-0.12),(board_ymax-xiao_clip_capture,board_z-0.12),
                  (board_ymax-xiao_clip_capture,board_z-0.38)],xx,xiao_clip_width+0.4)
    lid=lid.union(beam).union(hook)
# USB opening: cut through only the front wall, aligned with connector and ample cable body.
window=box(0,front+wall/2,usb_center-usb_opening_height/2,usb_opening_width,wall+2,usb_opening_height).edges("|Y").fillet(1.1)
if usb_access: lid=lid.cut(window)
# External antenna cable feed-through, beside PCB, on side of cap. Seal after routing.
feed=cq.Solid.makeCylinder(coax_feedthrough_diameter/2,wall+2,cq.Vector(ci_x/2-1,coax_feedthrough_y,coax_z),cq.Vector(1,0,0))
lid=lid.cut(feed)
# Positive mark on front face, below USB and separate from vent.
markz=body_top+4.2
lid=lid.cut(box(0,front+0.15,markz,5,0.8,0.8))
lid=lid.cut(box(0,front+0.15,markz-2.1,0.8,0.8,5))
lid=lid.clean()

# Tiny optional press-fit TPU weather cover, print flange down (not battery retaining).
plug_flange=rounded(0,0,0,usb_opening_width+2.8,usb_opening_height+2.4,usb_plug_flange,1.7)
plug_stem=rounded(0,0,usb_plug_flange,usb_opening_width+usb_plug_interference,usb_opening_height+usb_plug_interference,usb_plug_stem,1.1)
plug_grip=rounded(usb_opening_width/2+2.0,0,0,3.8,4.2,usb_plug_flange,0.9)
# Flat flange and lateral pull tab on build plate; soft stem faces upwards.
plug_print=plug_flange.union(plug_stem).union(plug_grip).clean()
# assembled plug stem points +Y, closed flange outside.
plug=plug_print.rotate((0,0,0),(1,0,0),-90).translate((0,front-usb_plug_flange,usb_center))
plug_stl=plug_print

# Component proxies; actual dimensions of connector/resistors/wiring must be measured.
cell=cq.Workplane("XY").circle(battery_diameter/2).extrude(battery_length-battery_terminal_visual_height).translate((0,0,cell_lo))
cell=cell.union(cq.Workplane("XY").circle(min(4,battery_diameter/4)).extrude(battery_terminal_visual_height).translate((0,0,cell_hi-battery_terminal_visual_height)))
negative=box(0,0,plate_z,cw,ch,ct)
positive=box(0,0,pos_z,cw,ch,ct).union(cq.Workplane("XY").circle(min(3,cw/4)).extrude(positive_contact_projection).translate((0,0,cell_hi)))
try:
    path=cq.Wire.makeHelix(spring_work/3.5,spring_work-0.3,spring_diameter_visual/2)
    spr=cq.Workplane("XZ",origin=(spring_diameter_visual/2,0,plate_z+ct+0.15)).circle(0.24)
    spring=spr.sweep(cq.Workplane(obj=path.translate((0,0,plate_z+ct+0.15))),isFrenet=True)
except Exception:
    spring=cq.Workplane("XY").circle(spring_diameter_visual/2).circle(spring_diameter_visual/2-0.35).extrude(spring_work).translate((0,0,plate_z+ct))
pcb=box(0,board_y,board_z,xiao_width,xiao_length,xiao_pcb_thickness)
chips=box(0,board_y+1.2,board_top,xiao_width-5,xiao_length-9,xiao_top_component_height)
usb=box(0,board_ymin+usb_connector_length/2,board_top,usb_connector_width,usb_connector_length,usb_connector_height)
# Resistive divider and protruding solder envelopes BELOW PCB, no clamping along long edges.
resistors=[]
for s in (-1,1):
    resistors.append(box(s*(xiao_width/2+0.15),board_y+1.2*s,board_z-resistor_height,resistor_length,resistor_width,resistor_height))
# Optional protection circuit shares side space below PCB; reserve is schematic.
# It must be selected and verified with the actual electronics before energizing.
protection=box(0,board_y+1.3,separator_top+0.3,protection_width,protection_length,protection_height)
antenna=box(0,bmin-antenna_external_offset-antenna_thickness/2,ant_z,antenna_width,antenna_thickness,antenna_length)
def wire(points,radius):
    pieces=[]
    for a,b in zip(points,points[1:]):
        a,b=cq.Vector(*a),cq.Vector(*b);v=b-a
        if v.Length>0.01: pieces.append(cq.Solid.makeCylinder(radius,v.Length,a,v.normalized()))
    return cq.Compound.makeCompound(pieces)
negative_wire=wire([(0,0,plate_z-0.8),(0,iy/2+wire_channel_depth/2,plate_z-0.8),(0,iy/2+wire_channel_depth/2,body_top+1),(0,yc+sep_l/2,separator_top+0.4),(1,board_y+7,board_z-0.45)],wire_diameter_max/2)
positive_wire=wire([(0,0,pos_top+0.7),(0,positive_hole_y,pos_top+1.2),(0,positive_hole_y,separator_top+0.3),(-1,board_y+4,board_z-0.5)],0.45)
# Route is indicative; external service loop and bends to be adjusted to real coax.
coax=wire([(antenna_width/2-1,bmin-antenna_thickness-0.1,ant_z+antenna_length-1),
           (antenna_width/2+4,bmin-1.0,cap_lo-0.8),(cx/2+1.0,bmin-1.0,coax_z-7),
           (cx/2+1.0,coax_feedthrough_y,coax_z),(ci_x/2-1.0,coax_feedthrough_y,coax_z),
           (xiao_width/2-0.8,board_y+4,board_z-0.45)],0.36)
parts=[("Body",body,(0.22,0.40,0.48)),("Head",lid,(0.34,0.55,0.62)),("Insulating separator",divider,(0.83,0.73,0.52)),
       ("USB cover TPU",plug,(0.15,0.20,0.22)),("18650",cell,(0.21,0.60,0.39)),("Negative contact",negative,(0.75,0.79,0.80)),
       ("Spring",spring,(0.82,0.84,0.86)),("Positive contact",positive,(0.81,0.75,0.50)),("XIAO PCB",pcb,(0.03,0.42,0.20)),
       ("XIAO components",chips,(0.16,0.17,0.18)),("USB-C",usb,(0.7,0.74,0.76)),("FPC antenna",antenna,(0.92,0.54,0.11)),
       ("R1",resistors[0],(0.67,0.44,0.27)),("R2",resistors[1],(0.67,0.44,0.27)),("Protection reserve",protection,(0.30,0.51,0.22)),
       ("Negative wire",negative_wire,(0.08,0.08,0.09)),("Positive wire",positive_wire,(0.82,0.08,0.08)),("Coax",coax,(0.68,0.43,0.16))]
def solid(obj): return obj.val() if isinstance(obj,cq.Workplane) else obj
body_s,lid_s,div_s,plug_s=map(solid,(body,lid,divider,plug_print))
for name,s in [("body",body_s),("head",lid_s),("separator",div_s),("plug",plug_s)]:
    print(name,"solids",len(s.Solids()),"valid",s.isValid())
    if len(s.Solids())!=1: print([(round(q.Volume(),2),[round(getattr(q.BoundingBox(),a),2) for a in ('xmin','xmax','ymin','ymax','zmin','zmax')]) for q in s.Solids()])
    assert s.isValid() and len(s.Solids())==1, f"{name} invalid or disconnected"
checks={}
for n,a,b in [("body/head",body,lid),("body/separator",body,divider),("head/separator",lid,divider),
              ("cell/head",cell,lid),("cell/separator",cell,divider),("positive contact/separator",positive,divider),
              ("PCB/head",pcb,lid),("PCB/separator",pcb,divider),("XIAO chips/head",chips,lid),
              ("USB/head",usb,lid),("antenna/body",antenna,body),("R1/head",resistors[0],lid),
              ("R2/head",resistors[1],lid),("R1/separator",resistors[0],divider),("R2/separator",resistors[1],divider)]:
    vol=solid(a).intersect(solid(b)).Volume(); checks[n]=round(vol,4);print(n,round(vol,5));assert vol<0.15, f"{n} collision"
# TPU fit intentional interference (not checked as rigid): no collision with actual USB connector.
assert solid(plug).intersect(solid(usb)).Volume()<0.1
# STL orientations: body bottom down, lid roof down, cartridge flat barrier down with holder up.
div_print=divider.rotate((0,0,0),(1,0,0),180).translate((0,0,separator_top))
lid_print=lid.rotate((0,0,0),(1,0,0),180).translate((0,0,head_top))
for name,nom,ori in [("01_body_v02",body,body),("02_head_v02",lid.translate((0,0,-cap_lo)),lid_print),
                     ("03_insulating_separator_v02",divider.translate((0,0,-separator_z)),div_print),
                     ("04_usb_cover_TPU_v02",plug_print,plug_stl)]:
    cq.exporters.export(nom,str(OUT/(name+".step")))
    cq.exporters.export(ori,str(OUT/(name+".stl")),tolerance=0.045,angularTolerance=0.10)
asm=cq.Assembly(name="Saddle_IoT_V02")
for name,obj,color in parts: asm.add(solid(obj),name=name.replace(" ","_").replace("-","_"),color=cq.Color(*color))
asm.save(str(OUT/"05_assembled_v02.step"))
offsets={"Body":(0,0,0),"Head":(0,0,86),"Insulating separator":(0,0,22),"USB cover TPU":(0,-21,86),
         "18650":(-36,0,9),"Negative contact":(0,-25,9),"Spring":(0,-25,9),"Positive contact":(0,-16,17),
         "XIAO PCB":(0,0,42),"XIAO components":(0,0,42),"USB-C":(0,0,42),"FPC antenna":(-31,0,0),
         "R1":(0,0,42),"R2":(0,0,42),"Protection reserve":(27,0,15)}
exploded=cq.Assembly(name="Exploded_v02")
for name,obj,color in parts:
    if name in offsets: exploded.add(solid(obj).translate(cq.Vector(*offsets[name])),name=name.replace(" ","_").replace("-","_"),color=cq.Color(*color))
exploded.save(str(OUT/"06_exploded_v02.step"))
bounds=body_s.fuse(lid_s).BoundingBox()
metrics={"external_x_mm":bounds.xlen,"external_y_mm_including_ties":bounds.ylen,"external_z_mm":bounds.zlen,
 "body_cross_section_mm":[bx,by],"head_cross_section_mm":[cx,cy],"body_length_mm":body_top,"head_length_mm":head_top-cap_lo,
 "head_exposed_mm":head_top-body_top,"pcb_under_clearance_mm":solder_under_clearance,"pcb_solder_envelope_width_mm":xiao_width+2*solder_side_allowance,
 "separator_thickness_mm":separator_thickness,"usb_window_mm":[usb_opening_width,usb_opening_height],
 "spring_installed_mm":spring_work,"spring_compression_mm":spring_compression,
 "body_volume_cm3":body_s.Volume()/1000,"head_volume_cm3":lid_s.Volume()/1000,
 "separator_volume_cm3":div_s.Volume()/1000,"usb_plug_volume_cm3":plug_s.Volume()/1000,
 "PETG_solid_g":(body_s.Volume()+lid_s.Volume()+div_s.Volume())/1000*material_density_petg,
 "ASA_solid_g":(body_s.Volume()+lid_s.Volume()+div_s.Volume())/1000*material_density_asa,
 "TPU_cover_g":plug_s.Volume()/1000*material_density_tpu,"case_interference_mm3":checks["body/head"],
 "intersections_mm3":checks,"vent_nominal_section_mm2":vent_width*vent_depth}
(OUT/"metrics.json").write_text(json.dumps(metrics,indent=2));print(json.dumps(metrics,indent=2))
