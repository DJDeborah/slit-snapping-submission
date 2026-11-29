# Shape-led RR/RL mechanics evidence

Figure 4 reconstructs saved source and same-shortening candidate fields to connect allowable contact release, initial instability and finite collective motion. It uses the archived identified 29-coordinate RR/RL finite-director model with V; it is distinct from recent N3/N4 V=0 comparisons.

`selected_physical_fields.csv` contains source positions, initial mode displacement and candidate positions for every sampled carrier/slit-arm segment. `selected_node_states.csv` contains all registered nodal positions. `selected_states_q_and_event_certificates.json` preserves complete source/candidate generalized coordinates, contact charts and critical-point certificates.

`selected_all_curvature_blocks.csv` and `selected_all_energy_blocks.csv` retain the ungrouped signed full-system records. Grouped energy curves are purely arithmetic summaries; no cross term is removed. `physical_mode_participation_percent.csv` preserves the lower/middle/upper contributions. `SOURCE_HASH_MANIFEST.json` identifies original files and byte-matched snapshots.

The finite reconstruction does not invent a continuum section thickness or a CAD boundary. Its mode is displayed only in an inset at 3-mm RMS amplitude. The candidate is a stable equilibrium at the same prescribed shortening and remains distinct from a native dynamic snapshot or a unique attractor prediction.

Reproduce with `E:/anaconda/python.exe -X utf8 Code/redraw_shape_led_figure04.py` from the package. No solver or eigensolver is invoked.
