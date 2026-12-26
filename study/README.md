# Local metal fill study

The separate [OASIS](omega_fill_study.oas) and [GDSII](omega_fill_study.gds) files in this directory add nine fill layer pairs with datatype 22. Tiny Tapeout restricts the layers accepted in an individual macro. Shuttle integration also changes the geometry surrounding that macro. Use the [pre-fill GDSII](../gds/tt_um_polloxddd_omega.gds) for the Tiny Tapeout project and keep the study files outside the submission directory.

The [first trial](../reports/fill/trial/density.log) gave 34.24% Metal2 coverage at a gap of 0.75 µm. The second trial used 0.61 µm. The [mask comparison](../reports/fill/masks.json) removes only the new layers in memory, then checks the coordinates, hierarchy and multiplicity of every original shape.

The 0.61 µm gap brought Metal2 coverage to 36.52%. The [density report](../reports/fill/density.log) for that copy has [zero markers](../reports/fill/density_status.log). The [Tiny Tapeout layer check](../reports/fill/layer_policy.json) found that the macro uses 25 allowed layer/datatype pairs. All nine additional pairs in this study fall outside the list allowed for the individual submission.

The [stream comparison](../reports/fill/streams.json) covers all 88 cells. Both streams have identical density marker counts. Remote checks on this OASIS file found zero [main DRC](../reports/actions/ihp/study-drc.zip) and [density](../reports/actions/ihp/study-density.zip) markers. The [LVS comparison](../reports/actions/ihp/study-lvs.zip) matched ports and nets. These checks cover an isolated block. Integration changes the boundaries, power distribution, local density and capacitive load. Repeat verification with the shuttle operator's final fill.
