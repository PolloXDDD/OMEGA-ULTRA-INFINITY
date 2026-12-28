# Metal2 reinforcement on the routed 6 × 4 core

The [archived physical checkpoint](6x4-power.zip) contains GDSII, OASIS, LEF, CDL, both connectivity maps, extraction summaries and timing logs. It is an engineering snapshot. Use the live project directory and the results for its exact commit for release review.

The starting point was [the public RTL rebuild](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/runs/52351407802), including artifact `omega-route-checkpoint` (ID 18074264471, SHA-256 `17790ad625d74fa796d5fdef796933b15407659332c512e140eb9ba2799106ac`). The [DEF comparison](stitch.json) checks every new record in SPECIALNETS, every prior record and all unchanged sections. The pre- and post-change gate netlists are byte identical. OMEGA_TX retains the 600 nm discharge channel.

| Net | M2 vertical straps | Via1 cuts |
| --- | ---: | ---: |
| VDPWR | 8,377 | 25,284 |
| VGND | 9,319 | 33,837 |
| Total | 17,696 | 59,121 |

Each 260 nm conductor crosses two or more Metal1 rails of the same polarity. Only the matching crossings receive cuts. The [independent geometry comparison](geometry_delta.json) subtracts the [previous GDSII](../drive/revised/6x4-revised.zip) from the new one. It measures an increase from 14.126% to 28.692% in the left 800 × 710.64 µm strip before adding any filler. Every new M2 rectangle and Via1 cut matched the [planned coordinates](bridges.tsv.gz). The M1 footprint did not change. This extra strip test supplements the 800 × 800 µm die windows.

The highest estimated load rose from [134.11 fF](before_loads.json) to 134.81 fF at row 794. OpenRCX extraction after reinforcement includes the new grounded or powered conductors. The estimate adds a local lead and a library input capacitance. It does not include shuttle-level fill.

To check the archive, extract it to a new folder and run `sha256sum -c SHA256SUMS` from there. To reproduce the routing change, place the original route.def, route.odb and route.v in build/before and run `bash phys/stitch.sh` from the project root with the pinned layout PDK and OpenROAD. Follow with `bash phys/run_pnr.sh extract` using the 6 × 4 implementation.

## Qualification inputs

The [integration study](6x4-qualification.zip) extends the checkpoint with two **study-only** OASIS files, raw density results for the upper-power fixture, the extracted signal parasitics and the inputs for the bank simulations. Unpack it beside the original checkpoint in a clean scratch directory. Check the second archive with `sha256sum -c reports/power/inputs.sha256`. The official density run on the projected upper-power fixture returned zero markers. Removing projected straps and filler is essential for an individual submission.

The upper-power fixture preserves all 1,000 endpoint assignments across 2,256 TopVia2 cuts, eight switched power bars, nine ground bars and 18 separate through tracks. The 489,281 full-height translated strips gave a lowest Metal2 area fraction of 29.429%. A separate area substitution in historical surroundings reached 25.224% in the least-covered Metal2 window. The latter result has little margin and depends on surrounding geometry. Neither study can validate placement in a future production die.
