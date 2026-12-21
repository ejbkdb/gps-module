"""RC15 B02 design source. Regenerates PCB, schematic, libraries and BOM. Metric top-view coordinates, y down."""
import os,uuid,json,csv
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])
P={}; D={}; tr=[]; vias=[]; silk=[]
G,V,A,S='GND','3V3','VBAT','PACK'
def part(r,x,y,w,h,m,mpn,code,fp,val,rot=0,b='F'):
 P[r]=dict(x=x,y=y,w=w,h=h,m=m,mpn=mpn,code=code,fp=fp,val=val,rot=rot,b=b)
def pad(r,k,x,y,w,h,n='',name=''):
 D[f'{r}.{k}']=dict(r=r,k=k,x=round(x,5),y=round(y,5),w=w,h=h,n=n,name=name or str(k))
def xy(p):return (D[p]['x'],D[p]['y']) if isinstance(p,str) else p
def trace(s,*pts,w=.16,n=None):
 if not n:n=next(D[a]['n'] for a in pts if isinstance(a,str))
 assert n and all(D[a]['n']==n for a in pts if isinstance(a,str))
 for a,b in zip(pts,pts[1:]):
  if xy(a)!=xy(b):tr.append((s,n,xy(a),xy(b),w))
def f(*p,**k):trace('F',*p,**k)
def b(*p,**k):trace('B',*p,**k)
def via(x,y,n,d=.45):
 vias.append((n,(x,y),d));return x,y
def v(a,x,y,d=.45,w=.20):
 p=D[a];z=via(x,y,p['n'],d);trace(P[p['r']]['b'],a,z,w=w);return z
# BMD-350, +90 clockwise from data sheet Fig. 4
part('U1',3.8,4.475,6.4,8.65,'u-blox','BMD-350-A-R','C5597756','BMD350','BMD-350-A-R',270)
pos={}
for j,x in enumerate([-3.875,-2.65,-1.425,-.575,.275,1.125,1.975,2.825,3.90]):
 pos[[1,2,3,5,7,9,11,13,15][j]]=x,2.775
 pos[[39,38,37,35,33,31,29,27,26][j]]=x,-2.775
for j,x in enumerate([-1,-.15,.70,1.55,2.4,3.25]):
 pos[4+2*j]=x,2.125
 pos[[36,34,32,30,28,25][j]]=x,-2.125
for i in range(16,25):pos[i]=(3.9 if i%2==0 else 3.25),(20-i)*.425
for i,x,y in [(40,-1,1.275),(41,.7,1.275),(42,2.4,1.275),(43,2.4,0),(44,2.4,-1.275),(45,.7,-1.275),(46,-1,-1.275),(47,-1,0)]:pos[i]=x,y
pinlist='GND GND GND SWCLK SWDIO P0.20 P0.21 P0.18 P0.16 P0.17 P0.15 P0.13 P0.12 P0.14 GND P0.09 P0.10 P0.11 P0.06 P0.08 P0.05 P0.07 P0.01 P0.00 VDD GND P0.04 P0.02 P0.30 P0.31 P0.29 P0.27 P0.25 P0.26 P0.23 P0.24 GND GND GND GND P0.22 P0.19 GND P0.03 P0.28 GND GND'.split()
for i,(x,y) in sorted(pos.items()):
 name=pinlist[i-1];net={4:'SWCLK',5:'SWDIO',7:'RESET_N',11:'MCU_TX',13:'MCU_RX',22:'RUN',25:V,27:'VSENSE'}.get(i,G if name==G else '')
 pad('U1',i,3.8-y,4.475+x,.4,.4,net,name)
part('U2',8.8,10.4,3,3,'Texas Instruments','SN74LVC1G17DBVR','C7836','SOT23-5','SN74LVC1G17DBVR')
part('U3',12.85,5.35,3,3,'Microne','ME6211C33M5G-N','C82942','SOT23-5','ME6211C33M5G-N')
for r,nets,names in [('U2',['','GPS_TX',G,'RX_BUF',V],'NC A GND Y VCC'),('U3',[A,G,A,'',V],'VIN GND CE NC OUT')]:
 for i,(dx,dy) in enumerate([(-.95,1.15),(0,1.15),(.95,1.15),(.95,-1.15),(-.95,-1.15)]):
  pad(r,i+1,P[r]['x']+dx,P[r]['y']+dy,.62,1.1,nets[i],names.split()[i])
part('Q1',12.85,10.45,3,3,'Alpha & Omega Semiconductor','AO3401A','C15127','SOT23-3','AO3401A')
for i,x,y,n in [(1,11.9,11.55,G),(2,13.8,11.55,A),(3,12.85,9.35,S)]:pad('Q1',i,x,y,.65,1.1,n,['G','S','D'][i-1])
part('J1',11.9,13.6,4.2,1.8,'','Battery lead','','WirePair','Battery lead')
pad('J1',1,10.65,13.6,1.7,1.8,S,'RED+');pad('J1',2,13.15,13.6,1.7,1.8,G,'BLK-')
part('J2',1.05,7.84,1,6.08,'','SWD','','Pogo5','SWD 1.27 mm',b='B')
for i,n in enumerate(['SWDIO','RESET_N','SWCLK',G,V]):pad('J2',i+1,1.05,5.3+1.27*i,.88,.88,n,n)
part('J3',13.12,8.25,2.5,9.4,'','Flywoo cable','','GPS4','Flywoo cable',b='B')
for j,y in enumerate([4.35,6.95,9.55,12.15]):pad('J3',j+1,13.12,y,2.5,1.65,['V_GPS',G,'GPS_TX','GPS_RX'][j],['GPS+','GND','FROM_TX','TO_RX'][j])
def chip(r,x,y,a,z,t,vertical=False):
 mpn,code,val,fp={'47':('CL10A475KO8NNNC','C19666','4.7uF 16V X5R','C0603'),'1':('CL05A105KA5NQNC','C52923','1uF 25V X5R','C0402'),'100':('CL05B104KO5NNNC','C1525','100nF 16V X7R','C0402'),'K':('0402WGF1003TCE','C25741','100k 1%','R0402'),'R':('0402WGF4700TCE','C25117','470R 1%','R0402'),'L':('0402WGF1001TCE','C11702','1k 1%','R0402'),'FB':('BLM15PE600SH1D','C3716993','60R at 100MHz','FB0402'),'D':('CS42EG2C','C6157474','Green LED','LED0402')}[t]
 m={'R':'UNI-ROYAL','C':'Samsung Electro-Mechanics','D':'ChromeLED','F':'Murata'}[r[0]]
 l,h,o,dx,dy=(1.6,.8,.8,.85,.9) if fp=='C0603' else (1,.5,.5,.55,.58)
 part(r,x,y,h if vertical else l,l if vertical else h,m,mpn,code,fp,val,270 if vertical else 0)
 for i,n in enumerate([a,z]):
  d=(2*i-1)*o;pad(r,i+1,x+(0 if vertical else d),y+(d if vertical else 0),dy if vertical else dx,dx if vertical else dy,n,('K','A')[i] if t=='D' else '')
chip('C1',10.55,6.6,A,G,'47',1);chip('C2',10.55,3.85,G,V,'47',1)
chip('C3',8.35,8.01,V,G,'100');chip('C4',7.85,4.72,G,'V_GPS','100',1)
chip('C5',8.98,4.72,G,'V_GPS','1',1);chip('FB1',8.25,3.2,'V_GPS',A,'FB')
chip('R1',9,6.42,'VSENSE',A,'K');chip('R2',7.64,6.40,G,'VSENSE','K',1)
chip('R3',3.9,12.75,'MCU_TX','GPS_RX','R');chip('R4',3.9,11.5,'MCU_RX','RX_BUF','R')
chip('R5',5.45,10.05,'RUN','LED_A','L');chip('R6',7.90,13.94,G,'GPS_TX','K')
chip('D1',6.25,11.55,G,'LED_A','D')
for a,c,e,x in [(1,2,3,1.025),(39,38,37,6.575)]:
 f('U1.'+str(a),'U1.'+str(c),'U1.'+str(e),w=.24);v('U1.'+str(e),x,2.45)
f('U1.40','U1.47','U1.46',w=.2)
v('U1.47',3.80,4.25);v('U1.43',3.8,6.35);v('U1.15',1.84,9.11)
v('U1.26',6.48,9.14);v('U1.25',5.5,7.3,.40,.15)
b(v('U1.5',.475,3.9,.40,.13),(.475,4.725),'J2.1',w=.14)
f('U1.7',(2.10,4.75),w=.13)
b(via(2.10,4.75,'RESET_N',.4),(1.75,5.15),(1.75,5.87),'J2.2',w=.13)
f('U1.4',(2.10,3.9),(3.10,3.9),w=.125)
b(via(3.1,3.9,'SWCLK',.4),(2.53,4.47),(2.53,6.36),'J2.3',w=.13)
v('J2.5',2.18,10.28);b('J2.4',(1.84,9.11))
f('J1.1',(10.65,10.55),(11.85,9.35),'Q1.3',w=.38)
v('J1.2',12.0,14.30,w=.4);v('Q1.1',11.34,10.70)
f('Q1.2',(14.50,10.85),(14.50,7.20),'U3.3',w=.32)
f('U3.3',(13.8,7.72),(11.9,7.72),'U3.1',w=.32)
v('U3.2',12.85,5.65)
f('U3.1',(11.2,5.8),'C1.1','R1.2',w=.25)
v('C1.2',10.55,6.60);v('C2.1',11.4,3.05)
f('C2.2',(11.45,4.65),'U3.5',w=.28);v('C2.2',10.55,3.85,w=.24)
f('R1.1',(8.02,6.9),'R2.2',(7.30,6.9),(6.9,7.3),'U1.27')
v('R2.1',7.04,5.995,.40)
f('FB1.2',(9.70,3.2),(9.70,6.22),'R1.2',w=.24)
f('C4.1','C5.1');v('C4.1',8.415,4.22,.40)
f('FB1.1',(7.12,3.98),(7.12,5.22),'C4.2','C5.2',w=.22)
b(via(7.12,5.22,'V_GPS'),(8.5,5.22),(9.37,4.35),'J3.1',w=.28)
b('J3.2',(10.55,6.60),w=.30)
v('U2.3',9.08,10.55);f('C3.1','U2.5');v('U2.5',7.85,10.18);v('C3.2',9.52,8.01,.40)
f('R6.2',(8.8,13.54),'U2.2');v('R6.1',6.68,13.94)
b(v('U2.2',8.80,12.43),(11.68,9.55),'J3.3')
b(v('U2.4',9.75,10.20),(9.03,9.48),(7.07,9.48),(5.05,11.5),n='RX_BUF')
f('U1.11',(.34,7.135),(.34,10.48),(2.61,12.75),'R3.1',w=.13)
f('U1.13',(.655,7.67),(.655,9.70),(2.455,11.5),'R4.1',w=.12)
b(v('R3.2',5.05,12.75),(5.55,13.25),(10.55,13.25),(11.65,12.15),'J3.4')
v('R4.2',5.05,11.5)
f('U1.22',(4.65,9.75),'R5.1')
f('R5.2',(6.75,10.85),'D1.2');v('D1.1',5.75,12.2)

def out(n,t):Path(n).write_text(t+'\n')
def wr(n,h,rows):
 with open(n,'w',newline='') as a:
  w=csv.writer(a);w.writerow(h);w.writerows(rows)
def pp(r):return [p for p in D.values() if p['r']==r]
def uid(s):return str(uuid.uuid5(uuid.NAMESPACE_DNS,'rc15B02:'+str(s)))
def fmt(v):return str(round(v,5)) if abs(v)>.000001 else '0'
def uv(z):return ' '.join(map(fmt,z))
def loc(z):return uv((z[0]+70,z[1]+60))
def poly(pts):return ' '.join('(xy '+loc(t)+')' for t in pts)
nets=sorted({p['n'] for p in D.values()}-{''})
def no(n):return nets.index(n)+1
def link(r):return 'https://jlcpcb.com/partdetail/'+P[r]['code'] if P[r]['code'] else ''
def fp(r):return P[r]['fp']+'_'+r
def dot(side,x,y):silk.append((side,(x-.04,y),(x+.04,y),.34))
dot('F',.46,1.04);dot('F',11.24,6.95);dot('F',11.25,12.12);dot('B',11.25,4.35);dot('F',7.75,12.56);dot('B',1.05,4.52)
silk.extend([('F',(5.25,11.1),(5.25,12),.14),('F',(8.95,13.55),(9.5,13.55),.14),('F',(9.225,13.275),(9.225,13.825),.14),('F',(14.18,13.55),(14.70,13.55),.14)])
font={'R':'060000404303033346','C':'40000646','1':'1220260636','5':'400003434606','D':'00063645413000','K':'0006 400346','G':'400006464323','V':'0004264440','T':'0040 2026','+':'032343 2026'}
def letters(side,x,y,word,h):
 for c in word:
  for st in font[c].split():
   z=[(x+int(a)*h/6*(1 if side=='F' else -1),y+int(b)*h/6) for a,b in zip(st[::2],st[1::2])]
   for a,b in zip(z,z[1:]):silk.append((side,a,b,.145))
  x+=(1 if side=='F' else -1)*h*1.06
letters('F',8.1,1,'RC15',1.15)
for j,ch in enumerate('DRKGV'):letters('B',2.35,4.95+1.27*j,ch,.7)
for j,ch in enumerate('+GTR'):letters('B',10.72,3.83+2.6*j,ch,1.04)
H='Hardware/'
pc=['(kicad_pcb (version 20211014) (generator rc15)',
 '(general (thickness 1.0)) (paper "A4")',
 '(layers (0 "F.Cu" signal) (1 "In1.Cu" power) (2 "In2.Cu" power) (31 "B.Cu" signal) (34 "B.Paste" user) (35 "F.Paste" user) (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen") (38 "B.Mask" user) (39 "F.Mask" user) (44 "Edge.Cuts" user) (48 "B.Fab" user) (49 "F.Fab" user))',
 '(setup (pad_to_mask_clearance 0.03) (aux_axis_origin 70 75))','(net 0 "")']
def padnet(q):return q['n'] or f'unconnected-({q["r"]}-{q["name"]}-Pad{q["k"]})'
def cadname(n): return n if n.startswith('unconnected-') else '/'+n
nets.extend(sorted(padnet(q) for q in D.values() if not q['n']))
for n in nets:pc.append(f'(net {no(n)} "{cadname(n)}")')
for r,p in P.items():
 x,y,s=p['x'],p['y'],p['b']
 for lib in [False,True]:
  nm=fp(r) if lib else 'RC15:'+fp(r);side='F' if lib else s
  pre='(version 20211014) (generator rc15)' if lib else f'(tstamp {uid("fp"+r)}) (at {loc((x,y))}) (path "/{uid(r)}")'
  a=[f'(footprint "{nm}" {pre} (layer "{side}.Cu") (attr smd'+(' exclude_from_pos_files' if r[0]=='J' else '')+')']
  for kind,txt,dy in [('reference','REF**' if lib else r,-.35),('value',p['val'],.35)]:
   a.append(f'(fp_text {kind} "{txt}" (at 0 {dy}) (layer "{side}.Fab") hide (effects (font (size 0.45 0.45) (thickness 0.08))'+(' (justify mirror)' if side=='B' else '')+'))')
  w,h=p['w']/2,p['h']/2
  a.append(f'(fp_rect (start {-w} {-h}) (end {w} {h}) (layer "{side}.Fab") (width 0.08) (fill none))')
  for q in pp(r):
   layers=f'"{side}.Cu" "{side}.Mask"'+('' if r[0]=='J' else f' "{side}.Paste"')
   net=f'(net {no(padnet(q))} "{cadname(padnet(q))}")' if not lib else ''
   shape='circle' if r=='J2' else 'rect'
   a.append(f'(pad "{q["k"]}" smd {shape} (at {uv((q["x"]-x,(q["y"]-y)*(-1 if lib and s=="B" else 1)))}) (size {q["w"]} {q["h"]}) (layers {layers}) {net})')
  a.append(')')
  if lib:out(H+'RC15.pretty/'+nm+'.kicad_mod','\n'.join(a))
  else:pc+=a
pc.append('(gr_rect (start 70 60) (end 85 75) (layer "Edge.Cuts") (width 0.05) (fill none))')
for s,a,z,w in silk:pc.append(f'(gr_line (start {loc(a)}) (end {loc(z)}) (layer "{s}.SilkS") (width {w}))')
for s,n,a,z,w in tr:pc.append(f'(segment (start {loc(a)}) (end {loc(z)}) (width {w}) (layer "{s}.Cu") (net {no(n)}))')
for n,a,d in vias:pc.append(f'(via (at {loc(a)}) (size {d}) (drill 0.2) (layers "F.Cu" "B.Cu") (net {no(n)}))')
plane=[(.3,.3),(1.34,.3),(1.34,3.35),(6.26,3.35),(6.26,.3),(14.7,.3),(14.7,14.7),(.3,14.7)]
for i,n in enumerate([G,V],1):
 pc.append(f'(zone (net {no(n)}) (net_name "{cadname(n)}") (layer "In{i}.Cu") (hatch edge 0.5) (connect_pads yes (clearance 0.2)) (min_thickness 0.12) (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.3)) (polygon (pts {poly(plane)})))')
for l in ('F.Cu','B.Cu','In1.Cu','In2.Cu'):
 ant=[(1.375,0),(6.225,0),(6.225,3.275),(1.375,3.275)]
 pc.append(f'(zone (net 0) (net_name "") (layer "{l}") (hatch edge 0.4) (connect_pads (clearance 0)) (min_thickness 0.1) (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed)) (polygon (pts {poly(ant)})))')
out(H+'RC15.kicad_pcb','\n'.join(pc)+')')
for name,suffix in [('fp','pretty'),('sym','kicad_sym')]:
 out(H+name+'-lib-table','('+name+'_lib_table (lib (name "RC15")(type "KiCad")(uri "$'+'{KIPRJMOD}/RC15.'+suffix+'")(options "")(descr "RC15 B02 local library")))')
pr={'meta':{'filename':'RC15.kicad_pro','version':1},'board':{'design_settings':{'rules':{'min_clearance':.1,'min_copper_edge_clearance':.25,'min_hole_clearance':.2,'min_hole_to_hole':.25,'min_track_width':.1,'min_via_annular_width':.1,'min_via_diameter':.4,'min_through_hole_diameter':.2,'min_silk_clearance':.075,'min_text_thickness':.12,'min_text_height':.7},'drc_exclusions':[]}},'net_settings':{'classes':[{'name':'Default','clearance':.10,'track_width':.16,'via_diameter':.45,'via_drill':.2}],'meta':{'version':3}},'sheets':[[uid("sch"),'Root']]}
out(H+'RC15.kicad_pro',json.dumps(pr,indent=2))
def face(sz=1.27,just=''):return f'(effects (font (size {sz} {sz}))'+(' (justify '+just+')' if just else '')+')'
def prop(id,txt,x,y,hide=False):
 nm=['Reference','Value','Footprint','Datasheet'][id]
 return f'(property "{nm}" "{txt}" (id {id}) (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.15 1.15))'+(' hide' if hide else '')+'))'
sh=['(kicad_sch (version 20211123) (generator rc15) (uuid '+uid('sch')+') (paper "A3") (title_block (title "RC15   /   Flywoo GPS speed logger") (date "2026-12-19") (rev "B02") (comment 1 "Prototype review  |  15 x 15 mm  |  Protected 1S battery")) (lib_symbols']
ins=[];paths=[];lib=[]
def note(x,y,txt,sz=1.45):
 ins.append(f'(text "{txt}" (at {x} {y} 0) {face(sz,"left bottom")} (uuid {uid(str((x,y,txt)))}))')
note(18,20,'RC15    /    FLYWOO GPS SPEED LOGGER',2.8)
note(18,28,'B02   |   15 x 15 mm   |   4-layer FR-4   |   1S protected LiPo   |   Engineering review',1.6)
for x,y,txt in [(18,44,'01   /   Bluetooth and run storage'),(147,44,'02   /   GPS and serial link'),(283,44,'03   /   Power and battery sense'),(18,199,'04   /   Programming and status'),(147,199,'05   /   Board notes')]:note(x,y,txt,1.95)
positions={'U1':(57,90),'U2':(161,70),'J3':(161,51),'C3':(138,90),'FB1':(184,90),'R6':(161,103),'C4':(137,117),'C5':(183,117),'R3':(137,138),'R4':(183,138),'J1':(265,55),'Q1':(265,76),'U3':(265,101),'C1':(243,126),'C2':(290,126),'R1':(243,145),'R2':(290,145),'J2':(54,180),'R5':(29,207),'D1':(80,207)}
for r,p in P.items():
 pins=pp(r);m=p['val'];ref='RC15:'+r
 cx,cy=positions[r];cx*=1.27;cy*=1.27
 w=15.24 if r=='U1' else (12.7 if r in ('U2','J2','U3','J3') else 8.89)
 cnt=(len(pins)+1)//2
 step=5.08;hh=max(3.81,step*(cnt-1)/2+3.81)
 sy=[f'(symbol "{ref}" (pin_names (offset 0.65)) (in_bom yes) (on_board yes) '+prop(0,r.rstrip('0123456789'),0,hh+5.08)+prop(1,m,0,hh+2.54)+f'(symbol "{r}_0_1" (rectangle (start {-w} {hh}) (end {w} {-hh}) (stroke (width 0.25) (type default) (color 0 0 0 0)) (fill (type background)))) (symbol "{r}_1_1"']
 inst=f'(symbol (lib_id "{ref}") (at {fmt(cx)} {fmt(cy)} 0) (unit 1) (in_bom yes) (on_board yes) (uuid {uid(r)}) '
 foot='RC15:'+fp(r)
 inst+=prop(0,r,cx,cy-hh-5.08)+prop(1,m,cx,cy-hh-2.54)+prop(2,foot,cx,cy,True)+prop(3,'',cx,cy,True)
 for j,q in enumerate(pins):
  i=str(q['k']);n=q['n'];name=q['name']
  sign=-1 if j<cnt else 1
  x=sign*(w+5.08);y=((cnt-1)/2-(j if j<cnt else len(pins)-1-j))*step;angle=0 if sign==-1 else 180
  ty='passive'
  if r=='U1':ty='power_in' if name in ('GND','VDD') else ('input' if name=='SWCLK' else 'bidirectional')
  if r=='U2':ty={'VCC':'power_in','GND':'power_in','Y':'output','A':'input'}.get(name,'passive')
  if (r=='U3' and i=='5') or r=='J1':ty='power_out'
  if r=='J3' and i=='3':ty='output'
  sy.append(f'(pin {ty} line (at {fmt(x)} {fmt(y)} {angle}) (length 5.08) (name "{name}" {face(1.05)}) (number "{i}" {face(1.05)}))')
  pos0=uv((cx+x,cy-y));end=uv((cx+x+sign*3.81,cy-y))
  if n:
   ins.append(f'(wire (pts (xy {pos0}) (xy {end})) (stroke (width 0) (type default) (color 0 0 0 0)) (uuid {uid("wire"+r+i)}))')
   ori='0' if sign==1 else '180'
   ins.append(f'(label "{n}" (at {end} {ori}) {face(1.1,"left bottom")} (uuid {uid("label"+r+i)}))')
  else:ins.append(f'(no_connect (at {pos0}) (uuid {uid("nc"+r+i)}))')
  inst+=f'(pin "{i}" (uuid {uid("pin"+r+i)}))'
 sy.append('))');sh+=sy;lib.append('\n'.join(sy).replace('"RC15:'+r+'"','"'+r+'"'));ins.append(inst+')')
 paths.append(f'(path "/{uid(r)}" (reference "{r}") (unit 1) (value "{m}") (footprint "{foot}"))')
for j,txt in enumerate(['J2 is a 1.27 mm pogo row. Pad 1 is the dot. Pad 5 senses the powered target.','Use SWD to provision the nRF52832. Select the internal low-frequency RC clock.','J3 powers a Flywoo GM10 Nano V3.1 from filtered battery voltage.','Mount the GPS patch skyward. Keep the battery clear of both antennas.','J3.3 receives GPS TX through U2. J3.4 drives GPS RX through R3.','Charge a disconnected Adafruit 1570 pack with the 4410 at 100 mA.','Use the silk labels and assembly guide to check wiring before applying power.']):note(147,210+j*6,txt)
out(H+'RC15.kicad_sch','\n'.join(sh+[')']+ins+['(sheet_instances (path "/" (page "1")))','(symbol_instances']+paths+['))']))
out(H+'RC15.kicad_sym','(kicad_symbol_lib (version 20211014) (generator rc15)\n'+'\n'.join(lib)+')')

groups={}
for r,p in P.items():
 if p['code']:groups.setdefault(p['mpn'],[]).append(r)
wr('Manufacturing/JLC-Top-BOM.csv',['Comment','Designator','Footprint','LCSC Part #'],[[m,','.join(rs),P[rs[0]]['fp'],P[rs[0]]['code']] for m,rs in groups.items()])
wr('Manufacturing/JLC-Top-CPL.csv',['Designator','Mid X','Mid Y','Layer','Rotation'],[[r,fmt(p['x'])+'mm',fmt(15-p['y'])+'mm','Top',p['rot']] for r,p in P.items() if p['code']])
wr('Checks/Pin-map.csv',['Ref','Pad','Name','Net','Layer','X mm from left (top view)','Y mm from bottom','W mm','H mm'],[[q['r'],q['k'],q['name'],q['n'] or 'NC',P[q['r']]['b'],fmt(q['x']),fmt(15-q['y']),q['w'],q['h']] for q in D.values()])
wr('Checks/Netlist.csv',['Net','Pad list'],[[n,' '.join(k for k,p in D.items() if p['n']==n)] for n in nets if not n.startswith('unconnected-')])
notes={'U1':'nRF52832 MCU and BLE. Pin 1 top left. Antenna at top edge.','U2':'Schmitt input buffer for GPS TX. Pin 1 lower left.','U3':'3.3 V LDO. Pin 1 lower left.','Q1':'Reverse-polarity P-MOSFET. Pin 1 lower left.','C1':'LDO input and output','C3':'Buffer and GPS bypass','C5':'GPS bypass','R1':'R1/R2 battery divider. R6 GPS TX pull-down.','R3':'UART series resistors','R5':'LED current limit','D1':'Status LED. Cathode left.','FB1':'Series ferrite on GPS rail'}
rows=[]
for m,rs in groups.items():
 r=rs[0];p=P[r];rows.append(['Top SMT',','.join(rs),len(rs),p['m'],m,p['val'],p['fp'],p['code'],link(r),notes[r]])
for stage,ref,brand,item,role,url,note in [
 ('Hand wire','J3','Flywoo','GOKU GM10 Nano V3.1','GPS receiver + cable','https://flywoo.net/products/goku-gm10-nano-v3.1-gps','12 x 16 x 4.5 mm. Solder cable to pads at both ends.'),
 ('Hand wire','J1','Adafruit','1131','JST-PH 2-pin extension','https://www.adafruit.com/product/1131','Use portion mating with pack. Verify polarity.'),
 ('Removable','PACK','Adafruit','1570','Protected 1S LiPo 100 mAh','https://www.adafruit.com/product/1570','One per device. Add a spare for swapping.'),
 ('Shared','CHG','Adafruit','4410','Micro-Lipo USB-C charger','https://www.adafruit.com/product/4410','Default 100 mA. Leave 500 mA jumper open.'),
 ('Shared','USB','Generic','USB-C supply and cable','Charger input 5 V','','Only to charger'),
 ('Shared','DEBUG','SEGGER','J-Link EDU Mini 8.08.91','SWD probe','https://shop-us.segger.com/product/j-link-edu-mini-8-08-91/','Only for qualifying noncommercial education. Otherwise use licensed J-Link.'),
 ('Shared','J2','Generic','Cortex debug breakout and five leads','SWD harness','https://kb.segger.com/9-pin_JTAG/SWD_connector','Use five contacts on 1.27 mm pitch or temporary wires. Custom order.'),
 ('Shared','TEST','Generic','Bench instruments','Current-limited supply, meter, scope or logic analyzer','','Verify rails and UART levels before attaching GPS.')]:
 rows.append([stage,ref,1,brand,item,role,'External','',url,note])
wr('Parts/RC15-BOM.csv',['Stage','References','Qty per build or bench','Manufacturer','Part','Function or value','Footprint','JLCPCB part','Source','Assembly note'],rows)
out('Source/geometry.json',json.dumps([P,D,tr,vias,silk],indent=1))
