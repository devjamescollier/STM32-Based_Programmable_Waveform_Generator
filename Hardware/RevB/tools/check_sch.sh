#!/bin/sh
# ERC + netlist export + diff against the Rev A baseline. Usage: check_sch.sh [--rename ...]
set -e
cd "$(dirname "$0")/../../.."
KC=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
P=Hardware/KiCad_Files/STM32-Based_Programmable_Waveform_Generator
O=Hardware/RevB/work; mkdir -p $O
$KC sch erc --format json --severity-all -o $O/erc.json $P.kicad_sch 2>/dev/null | grep -i violations
python3 -c "
import json;d=json.load(open('$O/erc.json'))
for s in d['sheets']:
  for v in s['violations']: print('  ERC',v['severity'],v['type'],'|',v['description'],'|',[i['description'] for i in v['items']])"
$KC sch export netlist -o $O/netlist.net $P.kicad_sch >/dev/null 2>&1
python3 Hardware/RevB/tools/netdiff.py Hardware/RevB/baseline/netlist.net $O/netlist.net "$@"
