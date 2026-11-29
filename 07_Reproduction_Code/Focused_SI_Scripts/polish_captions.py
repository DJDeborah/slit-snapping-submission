from pathlib import Path
import json
O=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Focused_20261129')
p=O/'Evidence/final_manifest.json'
figs=json.loads(p.read_text(encoding='utf-8'))
repl={
1:('The reference plate defines','The restored reference plate defines'),
2:('The lip construction gives','The restored lip construction gives'),
7:('(a) Continuum sections and displacement fields for the one-slit control. (b) Width–cut-depth parameter map showing sampled branches and opening regimes. The axes are W/H and S/W, where W is body width, H is height and S is slit depth. The field colour is normalized lateral displacement.',None)
}
for z in figs:
 n=z['number']
 if n in [1,2]:a,b=repl[n];z['caption']=z['caption'].replace(b,a)
 if n==7:z['caption']=repl[n][0]
 if n==2:z['context']=z['context'].replace('retain the finite-rotation derivation','give the finite-rotation derivation')
 if n==5:
  z['context']='This supports the force–energy interpretation of Main Figure 5b–g. Releasing internal opening coordinates reduces the relaxed axial tangent, while the barrier and the energy difference between minima describe distinct aspects of the conditional energy channel. Sections S6–S8 give the stability and energy definitions.'
 if n==6:
  z['caption']=z['caption'].replace(' Original section shapes are retained.','')
  z['context']='The grid represents the boundary and symmetry transformations derived in Section S9.B. Each cell transforms the complete specimen geometry and its boundary conditions; its letter identifies a symmetry-equivalent boundary-value problem.'
 if n==7:z['context']='This control tests the local opening law used by the finite-kinematics model in Main Figure 2. Varying body width and slit depth changes the local opening regime. This complements the end-neck study in Main Figure 4, where the shared carrier changes while local slit geometry is fixed.'
 if n==9:
  z['caption']=z['caption'].replace('Saved opening-angle','Opening-angle').replace('Original Abaqus fields','Abaqus fields')
  z['context']='This comparison tests the signed reference geometry used in Main Figure 2. Changing pretilt alters geometry and branch selection while the fitted local parameters are held fixed. The one-slit derivation in Section S10.3.1 specifies the signed kinematics and contact condition. Parameter transfer across these controls does not establish every multi-slit dynamic landing.'
 if n==10:
  z['caption']=z['caption'].replace('archived rate and mesh controls','rate and mesh controls').replace(' All oscillations are retained.','')
  z['context']='These checks qualify the FEM comparisons in Main Figures 2 and 4. Doubling the narrow-neck loading time leaves substantial event transients, so that test does not establish a unique equilibrium landing. Panels c,d test the separately registered core-clamped specimens. Section S8 states the numerical protocol.'
 if n==11:
  z['caption']=z['caption'].replace('(a) Original RR','(a) From left to right, RR').replace('Original photographs','Photographs')
  z['context']='This is the specimen and fixture reference for the four measured head histories in Main Figure 3. Exchanging the rectangular and crossbar ends changes the physical end constraint. Main Figure 4 instead varies rectangular neck widths.'
 if n==12:z['context']='This supplements Main Figure 4a,b by resolving finite equilibrium events under module-position and upper-neck variation. The Main maps classify visible aperture crossings, while these maps record contact-release and stability-loss events. Sections S6 and S11 define event registration and contact words.'
 if n==14:z['caption']=z['caption'].replace('Original model profiles','Model profiles')
 if n==16:
  z['caption']=z['caption'].replace('Actual exported input meshes','Input meshes').replace('All saved designs','All tested designs')
  z['context']='This complements the unilateral-contact derivation underlying Main Figure 2 in an independent three-slit LLL geometry. Gap changes both the reference geometry and the contact bound. Section S16.1 differentiates the equilibrium and release equations with respect to gap, showing why release input and post-event tangent can have different sensitivities.'
p.write_text(json.dumps(figs,ensure_ascii=False,indent=2),encoding='utf-8')
print('Figure captions and scientific context polished.')
