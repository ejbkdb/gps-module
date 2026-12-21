#!/bin/sh
# Use in a copy. Regeneration overwrites all manual CAD and BOM edits.
set -eu
cd "$(dirname "$0")/.."
python3 Source/layout.py
cd Hardware
kicad-cli version > ../Checks/KiCad-version.txt
kicad-cli sch erc --exit-code-violations RC15.kicad_sch -o ../Checks/ERC.txt
kicad-cli pcb drc --schematic-parity --refill-zones --save-board --exit-code-violations -o ../Checks/DRC.txt RC15.kicad_pcb
kicad-cli pcb drc --schematic-parity --all-track-errors --exit-code-violations -o ../Checks/DRC.txt RC15.kicad_pcb
kicad-cli sch export pdf -o ../Schematic.pdf RC15.kicad_sch
kicad-cli sch export netlist --format kicadxml -o ../Checks/Schematic.xml RC15.kicad_sch
work=$(mktemp -d ./plots.XXXXXXXX)
trap 'rm -rf "$work"' EXIT
kicad-cli pcb export gerbers --use-drill-file-origin --check-zones --layers F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,Edge.Cuts -o "$work/" RC15.kicad_pcb
kicad-cli pcb export drill --drill-origin plot -o "$work/" RC15.kicad_pcb
python3 - "$work" <<'PY'
import zipfile,sys,pathlib
with zipfile.ZipFile('../Manufacturing/RC15-B02-Gerbers-REVIEW.zip','w',8) as z:
 for f in sorted(pathlib.Path(sys.argv[1]).iterdir()):
  if f.suffix=='.gbrjob' or (f.suffix=='.drl' and '\nX' not in f.read_text()):continue
  z.write(f,f.name)
PY
