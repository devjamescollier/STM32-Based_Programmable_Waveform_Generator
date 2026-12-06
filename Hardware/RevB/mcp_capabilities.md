# KiCad MCP server capabilities (Phase 0, §2.1)

Server: KiCAD-MCP-Server (local, `~/Tools/KiCAD-MCP-Server`), 248 tools in 20 categories.
Backend: **IPC** (realtime, connected to running KiCad 10.0.5) for the **PCB**.
Schematic tools edit `.kicad_sch` **on disk** (S-expression), not via IPC. Rule 7 therefore applies:
Eeschema must stay closed while they run (at discovery time no `.kicad_sch.lck` exists; the PCB and project are open in KiCad).
`kicad-cli` 10.0.5 is available as the verification fallback (§2.3).

| Capability | Needed for | Status | Tool(s) |
|---|---|---|---|
| Read schematic (symbols, fields, nets) | everything | Yes | `list_schematic_components`, `get_schematic_component`, `list_schematic_nets`, `get_net_connections`, `list_schematic_labels` |
| Edit symbol fields (Value, Footprint, LCSC, MPN, Datasheet) | HW-01…HW-22 | Yes | `edit_schematic_component`, `set_schematic_component_property`, `batch_edit_schematic_components` |
| Add or remove symbols, draw wires and labels | HW-02,04,05,06,09,10,13,15 | Yes (file-based; verify by ERC + netlist) | `add_schematic_component`, `delete_schematic_component`, `add_schematic_wire`, `delete_schematic_wire`, `add_schematic_net_label`, `batch_add_and_connect`, `connect_to_net` |
| Run ERC | all | Yes | `run_erc`; fallback `kicad-cli sch erc` |
| Export netlist | VER-01 | Yes | `export_netlist` / `generate_netlist`; fallback `kicad-cli sch export netlist` |
| Update PCB from schematic | Phase 3 | Partial (to be proven on first use; else [HUMAN] F8) | `sync_schematic_to_board` |
| Move, rotate or flip footprints; change footprint | HW-01,03,12–21 | Yes / Partial for "Update Footprint from Library" | `move_component`, `rotate_component`, `edit_component`, `replace_component` |
| Create or delete tracks and vias; set width | HW-14–17 | Yes | `route_trace`, `route_pad_to_pad`, `delete_trace`, `modify_trace`, `add_via`, `query_traces` |
| Create, edit and refill zones | HW-16 | Yes | `add_copper_pour`, `add_zone`, `query_zones`, `refill_zones` |
| Add silkscreen text and graphics | HW-19, 20 | Yes | `add_board_text`, `move_footprint_text`, `update_graphic` |
| Edit board outline; add mounting holes | HW-21 | Yes | `replace_board_outline`, `add_board_outline`, `add_mounting_hole` |
| Run DRC (with zone refill) | all | Yes | `run_drc`, `get_drc_violations`; fallback `kicad-cli pcb drc --schematic-parity` (refill via `refill_zones` first) |
| Export Gerbers, drill, position, BOM, PDF, 3D render | VER-03…05 | Yes | `export_gerbers`, `export_drill`, `export_pos`, `export_bom`, `export_sch_pdf`, `export_3d`; fallback `kicad-cli` |
| JLCPCB part lookup (LCSC/stock/Basic) | VER-02 | Yes (local catalog; stock may be stale) | `search_jlcpcb_parts`, `get_jlcpcb_part` |

**Strategy: Full capability**, with `kicad-cli` as the independent verifier for every ERC/DRC/netlist check.
Items to prove on first use (a fallback to [HUMAN] steps if they misbehave): `sync_schematic_to_board`, footprint update from library (HW-18).

Tooling not available: `arm-none-eabi-gcc` (needed for the Phase 7 build check; install with `brew install --cask gcc-arm-embedded`), `gerbv` (VER-04 render falls back to `kicad-cli` SVG/PNG export).
