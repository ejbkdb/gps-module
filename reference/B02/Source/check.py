"""Validate the exported single-board set and schematic against the B02 design data."""
import re,xml.etree.ElementTree as ET,os,csv,json,zipfile
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])
P,D,tr,vias,silk=json.load(open('Source/geometry.json'))
def rows(f):return list(csv.DictReader(open(f)))
placed={r for r,p in P.items() if p['code']}
bom=rows('Manufacturing/JLC-Top-BOM.csv')
cpl=rows('Manufacturing/JLC-Top-CPL.csv')
items=[r for row in bom for r in row['Designator'].split(',')]
assert len(items)==len(cpl)==len(placed)==17
assert set(items)=={row['Designator'] for row in cpl}==placed
for row in bom:
 for r in row['Designator'].split(','):
  assert (row['LCSC Part #'],row['Comment'])==(P[r]['code'],P[r]['mpn'])
for row in cpl:
 p=P[row['Designator']]
 assert row['Layer']=='Top' and int(row['Rotation'])==p['rot']
 assert abs(float(row['Mid X'][:-2])-p['x'])<1e-6 and abs(float(row['Mid Y'][:-2])+p['y']-15)<1e-6
master=rows('Parts/RC15-BOM.csv')
assert {r['References']:r['JLCPCB part'] for r in master if r['Stage']=='Top SMT'}=={r['Designator']:r['LCSC Part #'] for r in bom}
print('PASS  17 top placements across %d part numbers, master BOM and design centroids agree.'%len(bom))
sch=ET.parse('Checks/Schematic.xml')
nodes={node.get('ref')+'.'+node.get('pin'):net.get('name').lstrip('/') for net in sch.findall('./nets/net') for node in net.findall('./node')}
assert set(nodes)==set(D)
for id,q in D.items():
 assert q['n']==nodes[id] or (not q['n'] and nodes[id].startswith('unconnected-'))
print('PASS  All %d pad assignments agree with KiCad XML including unused pins.'%len(nodes))
z=zipfile.ZipFile('Manufacturing/RC15-B02-Gerbers-REVIEW.zip')
assert not z.testzip() and len(z.namelist())==11
def read(ext):return z.read(next(n for n in z.namelist() if n.endswith('.'+ext))).decode()
def loc(x,y,scale=1):return round(float(x)/scale,5),round(float(y)/scale,5)
def marks(ext):return sorted(loc(x,y,1e6) for x,y in re.findall(r'X(\d+)Y(\d+)D03\*',read(ext)))
def pads(side,top=False):return sorted(loc(q['x'],15-q['y']) for q in D.values() if P[q['r']]['b']==side and (not top or q['r'] in placed))
dr=sorted(loc(x,y) for x,y in re.findall(r'^X([\d.]+)Y([\d.]+)',read('drl'),re.M))
assert len(dr)==29 and dr==sorted(loc(x,15-y) for n,(x,y),d in vias) and 'T1C0.200' in read('drl')
for side,cu,mask in [('F','gtl','gts'),('B','gbl','gbs')]:
 assert marks(cu)==sorted(dr+pads(side)),cu
 assert marks(mask)==pads(side),mask
assert marks('gtp')==pads('F',True)
assert 'G36*' in read('g1') and 'G36*' in read('g2')
assert set(re.findall(r'X(\d+)Y(\d+)D0[12]',read('gm1')))=={(x,y) for x in ('0','15000000') for y in ('0','15000000')}
print('PASS  15 x 15 mm outline vertices, 29 plated drill coordinates, both outer copper flash sets,')
print('      both solder mask opening sets, top paste flash coordinates and two inner plane fills.')
print('Scope excludes part orientation in the assembler library, mechanical fit, RF, physical tests and factory DFM.')
