"""Separate-family effective horizontal port configuration, archived models unchanged.

Two configuration parameters eta_i scale only the fixed C-to-mouth section
offset: d_i = eta_i*d_i_CAD and C_i^0 = R_i^0 - d_i. Eta=0 gives the
mouth-attached control; eta=1 the CAD envelope centreline; eta=2 the opposite
edge. Eta may lie in [-0.5,2.5], so an effective C can leave the material.
All physical mouth points, heights, full RS lengths, rigid root vectors and
real vertical 5-mm necks are unchanged. No global monkeypatch is used.
"""
from pathlib import Path
import os
import sys
import json

os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['OMP_NUM_THREADS'] = '1'
sys.dont_write_bytecode = True
BASE = Path(r'H:\OneDriveTemp\D2\Research\slide6\2026-9-7\geometry_locked_recheck')
sys.path.insert(0, str(BASE))
from centreline_model import (CentrelineBeam, CADLockedBeam, envelope_ports,
                              get_case, run_path, events, first_open,
                              GEOS, FES, CASES, FE, S, m16, clean, angle, wrap,
                              LEVELS, TARGET, NOMINAL_GAUGE, rotation)
import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE/'results'
OUT.mkdir(parents=True, exist_ok=True)


class FlexiblePortBeam(CentrelineBeam):
    def __init__(self, g, params, pr=2, coupling='signed', eta=(1., 1.), quad=6, arc=True):
        eta = np.asarray(eta, float)
        if eta.shape != (2,) or not np.all(np.isfinite(eta)):
            raise ValueError('eta must contain two finite configuration parameters.')
        if np.any(eta < -.5) or np.any(eta > 2.5):
            raise ValueError('This version certifies eta only in [-0.5,2.5].')
        self.centreline_ready = False
        # Establish unchanged physical mouths, root geometry, true boundaries,
        # DOFs and finite-lip contact using the existing read-only baseline.
        CADLockedBeam.__init__(self, g, params, pr=pr, coupling=coupling, quad=quad, arc=arc)
        Ccad, dcad, audit = envelope_ports(g)
        self.eta = eta.copy()
        self.cad_centreline_ports_mm = Ccad.copy()
        self.cad_section_offsets_mm = dcad.copy()
        self.section_offsets_mm = eta[:, None, None]*dcad
        C = g['mouths']-self.section_offsets_mm
        self.effective_ports_mm = C.copy()
        # Compatibility alias only: for eta != 1 these are effective ports,
        # not literal CAD centreline locations.
        self.centreline_ports_mm = C.copy()
        self.envelope_audit = audit
        for i in range(2):
            for j in range(2):
                self.ref[f'C{2*i+j+1}'] = C[i, j]/S
                self.ref[f'R{2*i+j+1}'] = g['mouths'][i, j]/S
        self.ref['P2'] = self.ref['C2'].copy()
        for seq in self.carrier_groups:
            a, b = seq[0], seq[-1]
            for j, key in enumerate(seq[1:-1], 1):
                self.ref[key] = (1-j/(len(seq)-1))*self.ref[a]+j/(len(seq)-1)*self.ref[b]
        self.geo_ready = False
        self.cacheq = None
        self.terms, self.elastic_term, self.elastic_lengths = [], {}, []
        lookup = {(a, b): e for e, (a, b, _) in enumerate(self.elastic)}

        def add_elastic(a, b):
            e = lookup[a, b]
            v = self.ref[b]-self.ref[a]
            c = np.zeros(self.N)
            c[self.BIDX[e]] = 1
            self.elastic_term[e] = len(self.terms)
            self.terms.append((1, np.linalg.norm(v), angle(v), c, e, b))
            self.elastic_lengths.append((e, np.linalg.norm(v)*S))

        def section_link(i, j, sign, destination):
            d = self.section_offsets_mm[i, j]/S
            c = np.zeros(self.N)
            c[self.DIDX[f'C{2*i+j+1}']] = 1
            # Eta=0 legitimately creates a zero LENGTH rigid geometric term,
            # not a zero-length elastic element. Its derivatives vanish.
            self.terms.append((sign, np.linalg.norm(d), angle(d), c, None, destination))

        add_elastic('B', 'P1')
        for gi, seq in enumerate(self.carrier_groups):
            for a, b in zip(seq[:-1], seq[1:]):
                add_elastic(a, b)
            if gi < 2:
                section_link(gi, 0, +1, f'R{2*gi+1}')
                for j, sign in [(0, -1), (1, 1)]:
                    v = self.virtual_rays[gi, j]
                    c = np.zeros(self.N)
                    c[self.GIDX[gi]] = 1
                    if gi == 0 and j == 0:
                        c[self.TIDX[gi]] = -self.sg[gi]
                    if gi == 1 and j == 1:
                        c[self.TIDX[gi]] = self.sg[gi]
                    if j == 1:
                        d = self.root_vectors_mm[gi]/S
                        chi = np.zeros(self.N)
                        chi[self.GIDX[gi]] = 1
                        chi[self.TIDX[gi]] = (-1 if gi == 0 else 1)*self.sg[gi]/2
                        self.terms.append((1, np.linalg.norm(d), angle(d), chi, None, f'S{gi+1}p'))
                    self.terms.append((sign, np.linalg.norm(v), angle(v), c, None,
                                       f'S{gi+1}m' if j == 0 else f'R{2*gi+2}'))
                section_link(gi, 1, -1, f'C{2*gi+2}')
        add_elastic('P3', 'T')
        self.tL = np.array([a*b for a, b, *_ in self.terms])
        self.tp = np.array([t[2] for t in self.terms])
        self.tC = np.array([t[3] for t in self.terms])
        self.tE = np.zeros((len(self.terms), self.N))
        for j, t in enumerate(self.terms):
            if t[4] is not None:
                self.tE[j, t[4]] = 1
        self.names = ['B']+[t[-1] for t in self.terms]
        # Rebuild PR energy using the new effective lengths; retain physical
        # neck widths/lengths and the same inherited normalized emod.
        self.K = self.material()
        if arc:
            xx, ww = np.polynomial.legendre.leggauss(quad)
            xx, ww = (xx+1)/2, ww/2
            LL, PP, CC, EE, owners = [], [], [], [], []
            for ti, (sign, length, phi, c, e, name) in enumerate(self.terms):
                curved = e is not None and not self.elastic[e][2].startswith('neck')
                for x, w in zip(xx if curved else [0], ww if curved else [1]):
                    cc, ee = c.copy(), np.zeros(self.N)
                    if e is not None:
                        ee[e] = 1
                    if curved:
                        a, b, _ = self.elastic[e]
                        cc = np.zeros(self.N)
                        cc[self.BIDX[e]] = 6*x*(1-x)
                        if a in self.DIDX:
                            cc[self.DIDX[a]] += (1-x)-3*x*(1-x)
                        if b in self.DIDX:
                            cc[self.DIDX[b]] += x-3*x*(1-x)
                    LL.append(sign*length*w)
                    PP.append(phi)
                    CC.append(cc)
                    EE.append(ee)
                    owners.append(ti)
            self.aL, self.aP = np.array(LL), np.array(PP)
            self.aC, self.aE = np.array(CC), np.array(EE)
            self.aggregate = np.zeros((len(self.terms), len(LL)))
            self.aggregate[owners, np.arange(len(LL))] = 1
        self.geo_ready = True
        self.centreline_ready = True
        self.cacheq = None
        self.initial = self.nodes(np.zeros(self.N))
        self.initial_error = max(np.linalg.norm(self.initial[f'R{2*i+j+1}']*S-g['mouths'][i, j])
                                 for i in range(2) for j in range(2))


def make(params, case='RL08', pr=2, coupling='signed', eta=(1., 1.), **kw):
    g, _ = get_case(case)
    return FlexiblePortBeam(g, params, pr=pr, coupling=coupling, eta=eta, **kw)


def qa():
    rng = np.random.default_rng(90709)
    checks, limits = [], []
    for case in ['RL08', 'RR24']:
        g, _ = get_case(case)
        for eta in [(0., 0.), (1., 1.), (-.5, 2.5), (2., 2.), (.4, -0.2)]:
            m = make([-.7, -.8, .8], case, eta=eta)
            n = m.nodes(np.zeros(m.N))
            q = rng.normal(0, .07, m.N)
            J, H = m.derivatives(q)
            eye, h = np.eye(m.N), 1e-6
            Jfd = np.column_stack([(m.calc(q+eye[j]*h)[0].sum(axis=0)-m.calc(q-eye[j]*h)[0].sum(axis=0))/(2*h)
                                  for j in range(m.N)])
            Hfd = np.stack([(m.derivatives(q+eye[j]*h)[0]-m.derivatives(q-eye[j]*h)[0])/(2*h)
                           for j in range(m.N)], axis=2)
            rec = m.record((np.r_[q, 0., 0.], 'OO', 0., 0., True, q*0), 0.)
            boundary_error = max(np.linalg.norm(n[k]-m.ref[k])*S for k in ['B', 'P1', 'P3', 'T'])
            rs_y = max(abs(n[f'R{2*i+j+1}'][1]-n[f'S{i+1}'+('m' if j == 0 else 'p')][1])*S
                       for i in range(2) for j in range(2))
            y_error = float(np.max(abs(m.effective_ports_mm[:, :, 1]-g['mouths'][:, :, 1])))
            necks = {kind: (m.ref[b]-m.ref[a])*S for a, b, kind in m.elastic if kind.startswith('neck')}
            assert all(abs(v[0]) < 1e-10 and abs(v[1]-5.) < 1e-10 for v in necks.values())
            row = dict(case=case, eta=m.eta, N=m.N, mouth_initial_error_mm=m.initial_error,
                       endpoint_error_mm=boundary_error, RS_initial_vertical_error_mm=rs_y,
                       effective_port_y_error_mm=y_error,
                       random_RS_norm_error_mm=rec['max_RS_length_error_mm'],
                       random_section_norm_error_mm=rec['max_section_offset_norm_error_mm'],
                       random_section_vector_error_mm=rec['max_section_offset_vector_error_mm'],
                       random_root_vector_error_mm=rec['max_root_vector_error_mm'],
                       Jacobian_relative_error=np.linalg.norm(J-Jfd)/np.linalg.norm(J),
                       Hessian_relative_error=np.linalg.norm(H-Hfd)/np.linalg.norm(H),
                       true_neck_vectors_mm=necks, effective_ports_mm=m.effective_ports_mm,
                       section_offsets_mm=m.section_offsets_mm,
                       reference_nodes_mm={k: v*S for k, v in m.ref.items()})
            assert max(m.initial_error, boundary_error, rs_y, y_error,
                       rec['max_RS_length_error_mm'], rec['max_section_offset_vector_error_mm']) < 1e-10
            assert row['Jacobian_relative_error'] < 1e-7 and row['Hessian_relative_error'] < 1e-7
            if eta in [(0., 0.), (1., 1.)]:
                old = CADLockedBeam(g, [-.7, -.8, .8]) if eta[0] == 0 else CentrelineBeam(g, [-.7, -.8, .8])
                delta = dict(case=case, eta=eta, energy_K_max_error=float(np.max(abs(m.K-old.K))),
                             closure_max_error=float(np.max(abs(m.closure(q, 1.)-old.closure(q, 1.)))),
                             Jacobian_max_error=float(np.max(abs(m.derivatives(q)[0]-old.derivatives(q)[0]))),
                             Hessian_max_error=float(np.max(abs(m.derivatives(q)[1]-old.derivatives(q)[1]))))
                assert max(delta[k] for k in ['energy_K_max_error', 'closure_max_error', 'Jacobian_max_error', 'Hessian_max_error']) < 1e-12
                limits.append(delta)
            checks.append(row)
            print(case, eta, 'geometry/FD passed', flush=True)
    smoke = []
    for case, eta in [('RL08', (-.5, 2.5)), ('RR24', (2., .25)), ('RL08', (0., 0.))]:
        m = make([-1.55, -1.25, .956], case, eta=eta)
        d = run_path(m, .5, 4.)
        r = dict(case=case, eta=eta, rows=len(d), Umax=float(d.U.max()),
                 all_admissible=bool(d.admissible.all()), max_kkt=float(d.kkt.max()))
        assert r['all_admissible'] and r['Umax'] == 4.
        smoke.append(r)
    result = dict(model='Flexible horizontal C-R offsets with separate eta1/eta2',
                  eta_bounds=[-.5, 2.5], configuration_parameters_only=['eta1', 'eta2'],
                  physical_reference_invariants_unchanged=True, old_files_unchanged=True,
                  checks=checks, eta_zero_one_equivalence=limits, short_path_smoke=smoke)
    (OUT/'FLEXIBLE_PORT_QA.json').write_text(json.dumps(clean(result), indent=2), encoding='utf-8')
    return result


if __name__ == '__main__':
    qa()
