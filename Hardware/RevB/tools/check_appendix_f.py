#!/usr/bin/env python3
"""VER-01 helper: every pin-level netlist change vs baseline must be explained by Appendix F
(or by the G3-C connector swap). Usage: check_appendix_f.py BASE.net NEW.net"""
import sys, importlib.util
spec = importlib.util.spec_from_file_location("nd", __file__.replace("check_appendix_f.py", "netdiff.py"))
nd = importlib.util.module_from_spec(spec); spec.loader.exec_module(nd)
REN = {"TH1": "F1", "D2": "D3", "D3": "D2", "R13": "R14", "R14": "R13"}
pa, _ = nd.parse(sys.argv[1]); pb, _ = nd.parse(sys.argv[2])
pa = {(REN.get(r, r), p): n for (r, p), n in pa.items()}
N = lambda s: {x.lstrip("/") for x in s} if s else None
EXPECTED_NEW = {  # Appendix F "Added" (+ G3-C, G5-A)
    ("C15","1"):"+5V", ("C15","2"):"GND",  # user datasheet review 2026-12-06: LDL1117 input cap (DS §6.2), not in Appendix F
    ("R16","1"):"PB5", ("R16","2"):"GND", ("R17","1"):"PB9", ("R17","2"):"+3.3V",
    ("R20","1"):"PF2", ("R20","2"):"+3.3V", ("C13","1"):"PF2", ("C13","2"):"GND",
    ("C12","1"):"+3.3V", ("C12","2"):"GND", ("D6","1"):"VBUS", ("D6","2"):"GND",
    ("D7","1"):"GND", ("D7","2"):"OUT", ("R18","1"):"PA9", ("R18","2"):"SW1_RAW",
    ("R19","1"):"PA8", ("R19","2"):"SW3_RAW", ("C14","1"):"U5B_INV", ("C14","2"):"U5B_OUT",
    ("R21","2"):"GND", ("R22","2"):"GND",
}
EXPECTED_MOVE = {  # existing pins whose net changes per Appendix F
    ("SW1","2"):"SW1_RAW", ("SW3","2"):"SW3_RAW", ("F1","2"):"VBUS",
    ("C2","1"):"OUT", ("J3","2"):"OUT", ("R9","1"):"OUT",
    ("U5","6"):"U5B_INV", ("R7","1"):"U5B_INV", ("R8","2"):"U5B_INV",
    ("U5","7"):"U5B_OUT", ("R7","2"):"U5B_OUT", ("R15","2"):"U5B_OUT",
}
ok, bad = 0, []
for k in sorted(set(pa) | set(pb)):
    a, b = N(pa.get(k)), N(pb.get(k))
    if a == b: continue
    want = EXPECTED_NEW.get(k) or EXPECTED_MOVE.get(k)
    if want and b == {want}: ok += 1; continue
    if k[0] == "J2": ok += 1; continue                       # G3-C connector swap (checked separately)
    if k[0] in ("R21", "R22") and k[1] == "1" and b and next(iter(b)).startswith("Net-(J2-CC"): ok += 1; continue
    if k[0] in ("D2","D3","R13","R14") and a and b and all(x.startswith("Net-(D") for x in a | b): ok += 1; continue  # auto-name follows swapped designator
    bad.append((k, a, b))
missing = [k for k in EXPECTED_NEW if N(pb.get(k)) != {EXPECTED_NEW[k]}]
print(f"explained changes: {ok}; unexplained: {len(bad)}; expected-but-missing: {len(missing)}")
for x in bad: print("  UNEXPLAINED", x)
for x in missing: print("  MISSING", x, pb.get(x))
sys.exit(1 if bad or missing else 0)
