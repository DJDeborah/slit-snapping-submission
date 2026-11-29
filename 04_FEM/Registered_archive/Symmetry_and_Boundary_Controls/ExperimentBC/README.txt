ExperimentBC: observed metal pose, conditional nominal-core replay and boundary observability

Word figure: Figures/03_IMG4069_Word_Boundary_Evidence.png/.pdf. Five-case table: Data/Five_Specimens_BC_Word_Table.csv. Full-cohort evidence: Figures01/02, not intended to be shrunk to A4 width.
Chinese manuscript/report input: 实验边界证据与修改建议.txt.
Model input: Data/IMG_####_metal_rigid_pose_and_nominal_end_replay.csv/.npz. Fixed initial-axisxright/yup/mm; CCWrad; nominalcorebottom(0,0),top(0,60). Top/bottomT00..T22 are rigid metal transforms in this frame. Using them as core-end BC adds a no-slip/no-terminal-compliance assumption; these are not measured hidden core boundary conditions. Raw similarity transforms and scale diagnostics remain inNPZ.
Top(800,390),bottom(800,960)sourcepx reference-point positions are preserved when similarity scale is removed. Tmm=F Mpixel F^-1. Source inputs unchanged.
Data/Initial_Core_End_and_Grip_Insertion_Observability.json: free stem/insertion/contact band remain null because singleview occlusion cannot identify them.
Data/BC_Observability_Contract.json: measured metal motion versus interior material/chord proxies versus unidentifiable slip/interface details.
Data/Independent_Metal_Edge_Angles.json: partial independent blue-line optical angle fit; rejected support is null. Each fit has original crop points; threshold100distinctx samples and150px span. Not every sample has a visible blue-line mark.
QA/*Numerical_Check.json verifies rigid transform convention and reference-point preservation. Initial photographic overlays and edge-fit images remain inQA.
All outputs localF; no original source modified.
