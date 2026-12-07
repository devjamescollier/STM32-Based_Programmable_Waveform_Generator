#!/bin/sh
# Regenerate every Rev B release output with the VER-02..VER-05 options (run from anywhere; KiCad may be open,
# these are read-only exports). Usage: release_outputs.sh
set -e
cd "$(dirname "$0")/../../.."
KC=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
P=Hardware/KiCad_Files/STM32-Based_Programmable_Waveform_Generator
N=STM32-Based_Programmable_Waveform_Generator
R=Hardware/RevB/release
T=$(mktemp -d)
q() { "$@" 2>&1 | grep -v Fontconfig || true; }
# VER-02 BOM
q $KC sch export bom --fields 'Reference,Value,Footprint,LCSC,MPN,${QUANTITY},${DNP}' --labels 'Reference,Value,Footprint,LCSC,MPN,Qty,DNP' \
  --group-by 'Value,Footprint,LCSC' --ref-range-delimiter '' -o $R/bom_raw.csv $P.kicad_sch >/dev/null
python3 Hardware/RevB/tools/make_jlc_bom.py $R/bom_raw.csv Manufacturing/JLCPCB/Waveform_Generator_RevB_JLCPCB_BOM.csv $R/ver02_bom_check.md
# VER-03 CPL + VER-05 position file
q $KC pcb export pos --format csv --units mm --side both -o $R/pos_all.csv $P.kicad_pcb >/dev/null
cp $R/pos_all.csv Manufacturing/Assembly/${N}-RevB-all-pos.csv
python3 - <<'PY'
import csv
R="Hardware/RevB/release"
rows=list(csv.DictReader(open(f"{R}/pos_all.csv")))
out="Manufacturing/JLCPCB/Waveform_Generator_RevB_JLCPCB_CPL.csv"
with open(out,"w",newline="") as f:
    w=csv.writer(f); w.writerow(["Designator","Mid X","Mid Y","Layer","Rotation"])
    for r in rows:
        rot=float(r["Rot"])%360; rot=int(rot) if abs(rot-round(rot))<1e-6 else round(rot,3)
        w.writerow([r["Ref"],f'{float(r["PosX"]):.6f}',f'{float(r["PosY"]):.6f}',r["Side"].capitalize(),rot])
bom=set()
for r in csv.DictReader(open("Manufacturing/JLCPCB/Waveform_Generator_RevB_JLCPCB_BOM.csv")):
    bom|={x.strip() for x in r["Designator"].split(",")}
cpl=[r["Ref"] for r in rows]
print("CPL rows",len(cpl),"unique",len(set(cpl)),"| BOM designators",len(bom),"| in BOM not CPL:",sorted(bom-set(cpl)),"| in CPL not BOM:",sorted(set(cpl)-bom))
PY
# VER-04 Gerbers + drill + zip
q $KC pcb export gerbers --board-plot-params -o Manufacturing/Gerbers/ $P.kicad_pcb >/dev/null
q $KC pcb export drill --format excellon --excellon-separate-th --excellon-units mm --generate-map --map-format gerberx2 -o Manufacturing/Gerbers/ $P.kicad_pcb >/dev/null
(cd Manufacturing/Gerbers && rm -f ../JLCPCB/Waveform_Generator_RevB_Gerbers.zip && zip -q ../JLCPCB/Waveform_Generator_RevB_Gerbers.zip *.gbr *.drl *.gbrjob -x '*drl_map*')
# VER-05 images
q $KC pcb export svg --layers F.Cu,B.Cu,F.SilkS,Edge.Cuts --mode-single --fit-page-to-board --exclude-drawing-sheet -o $T/layout.svg $P.kicad_pcb >/dev/null
qlmanage -t -s 2000 -o $T $T/layout.svg >/dev/null 2>&1; cp $T/layout.svg.png Docs/Images/${N}_Schematic_Layout.png
q $KC pcb render --side top --quality high --width 2000 --height 1600 -o Docs/Images/${N}_3D_Model.png $P.kicad_pcb >/dev/null
q $KC sch export pdf -o Docs/Images/${N}_Schematic.pdf $P.kicad_sch >/dev/null
q $KC sch export svg -o $T $P.kicad_sch >/dev/null
qlmanage -t -s 2400 -o $T $T/${N}.svg >/dev/null 2>&1; cp $T/${N}.svg.png Docs/Images/${N}_Schematic.png
echo "release outputs regenerated"
