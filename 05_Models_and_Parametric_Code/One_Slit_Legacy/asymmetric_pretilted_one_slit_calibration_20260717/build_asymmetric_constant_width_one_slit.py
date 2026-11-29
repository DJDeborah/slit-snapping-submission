# -*- coding: utf-8 -*-
"""Abaqus/CAE builder for an asymmetric constant-width pretilted one-slit frame.

Case A/B:
    constant-width pretilted / kink-offset one slit
    the frame kink and slit are shifted upward from mid-height
    left slit, x_kink/(L/2) = sign*tan(5 deg)
    cyclic vertical compression, no indenter

Run inside the target run directory:
    abaqus cae noGUI=build_constant_width_left5_cyclic_no_indenter.py
"""
from __future__ import print_function

import math
import os

from abaqus import *
from abaqusConstants import *
import mesh
import regionToolset


MODEL_NAME = "MODEL_ASYM_PRETILT_ONE_SLIT_CYCLIC"
PART_NAME = "PART_ASYM_PRETILT_ONE_SLIT_CW"
INSTANCE_NAME = PART_NAME + "-1"
JOB_NAME = "SA_asym_pretilt_cw_cyclic"

# Geometry, mm.
L = 100.0
W = 12.5
TILT_DEG = 5.0
# Positive means upward.  The default +0.05 moves the kink/slit from y=0 to
# y=+5 mm in the L=100 mm frame while preserving the previous horizontal
# kink amplitude.  This makes the lower/upper spans 55/45 mm.
KINK_Y_RATIO = 0.05
SLIT_DEPTH_RATIO = 0.60
ROUND_HOLE_RADIUS = 1.25
SLIT_GAP = 0.05

# Dynamic-explicit quasi-static compression.
TOP_U2_MAX = -8.0
STEP_TIME = 24.0
MASS_SCALE_DT = 1.0e-5
FIELD_INTERVALS = 260
HISTORY_INTERVAL = 0.01

# Material, following previous slit-snapping calibration convention.
YOUNG_MODULUS = 0.78
POISSON_RATIO = 0.49
DENSITY = 1.12e-9
THICKNESS = 1.0
DAMPING_ALPHA = 0.0

GLOBAL_MESH_SIZE = 1.35
SLIT_MESH_SIZE = 0.35
ROUND_MESH_SIZE = 0.35
DEVIATION_FACTOR = 0.1
MIN_SIZE_FACTOR = 0.1
NODE_TOL = 0.75


def env_float(name, default):
    raw = os.environ.get(name, "")
    if not raw:
        return default
    try:
        return float(raw)
    except Exception:
        print("Warning: ignoring invalid %s=%r" % (name, raw))
        return default


def env_str(name, default):
    raw = os.environ.get(name, "")
    return raw.strip() if raw.strip() else default


TILT_DEG = env_float("PRETILT_TILT_DEG", TILT_DEG)
KINK_Y_RATIO = env_float("PRETILT_KINK_Y_RATIO", KINK_Y_RATIO)
TOP_U2_MAX = env_float("PRETILT_TOP_U2_MAX", TOP_U2_MAX)
STEP_TIME = env_float("PRETILT_STEP_TIME", STEP_TIME)
TOP_U1_MODE = env_str("PRETILT_TOP_U1_MODE", "fixed").lower()
PRETILT_SIGN = env_float("PRETILT_SIGN", -1.0)
PRETILT_SIGN = -1.0 if PRETILT_SIGN < 0.0 else 1.0
JOB_SUFFIX = env_str("PRETILT_JOB_SUFFIX", "")
if JOB_SUFFIX:
    JOB_NAME = JOB_NAME + "_" + JOB_SUFFIX


def unit(v):
    n = math.hypot(v[0], v[1])
    return (v[0] / n, v[1] / n)


def add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def mul(s, a):
    return (s * a[0], s * a[1])


def normal_left(t):
    return (-t[1], t[0])


def line_intersection(p, d, q, e):
    det = d[0] * e[1] - d[1] * e[0]
    if abs(det) < 1.0e-12:
        return p
    r = sub(q, p)
    u = (r[0] * e[1] - r[1] * e[0]) / det
    return add(p, mul(u, d))


def line_at_y(p, d, y):
    if abs(d[1]) < 1.0e-12:
        return (p[0], y)
    u = (y - p[1]) / d[1]
    return add(p, mul(u, d))


def x_on_line_at_y(p, q, y):
    if abs(q[1] - p[1]) < 1.0e-12:
        return 0.5 * (p[0] + q[0])
    u = (y - p[1]) / (q[1] - p[1])
    return p[0] + u * (q[0] - p[0])


def constant_width_geometry(sign=-1.0):
    yb, yt = -0.5 * L, 0.5 * L
    h = 0.5 * W
    cb = (0.0, yb)
    kink_y = KINK_Y_RATIO * L
    if not (yb + 2.0 * W < kink_y < yt - 2.0 * W):
        raise ValueError("PRETILT_KINK_Y_RATIO places kink too close to an end: %.6g" % KINK_Y_RATIO)
    cm = (sign * math.tan(math.radians(TILT_DEG)) * (0.5 * L), kink_y)
    ct = (0.0, yt)
    tb = unit(sub(cm, cb))
    tt = unit(sub(ct, cm))
    nb = normal_left(tb)
    nt = normal_left(tt)

    lb0 = add(cb, mul(h, nb))
    lb1 = add(cm, mul(h, nb))
    lt0 = add(cm, mul(h, nt))
    lt1 = add(ct, mul(h, nt))
    rb0 = add(cb, mul(-h, nb))
    rb1 = add(cm, mul(-h, nb))
    rt0 = add(cm, mul(-h, nt))
    rt1 = add(ct, mul(-h, nt))

    left_miter = line_intersection(lb0, tb, lt0, tt)
    right_miter = line_intersection(rb0, tb, rt0, tt)
    left_bottom = line_at_y(lb0, tb, yb)
    right_bottom = line_at_y(rb0, tb, yb)
    left_top = line_at_y(lt1, tt, yt)
    right_top = line_at_y(rt1, tt, yt)

    half_gap = 0.5 * SLIT_GAP
    slit_y = cm[1]
    mouth_top = (x_on_line_at_y(left_miter, left_top, slit_y + half_gap), slit_y + half_gap)
    mouth_bot = (x_on_line_at_y(left_bottom, left_miter, slit_y - half_gap), slit_y - half_gap)
    mouth_center_x = 0.5 * (mouth_top[0] + mouth_bot[0])
    depth = SLIT_DEPTH_RATIO * W
    dx_circle = math.sqrt(ROUND_HOLE_RADIUS ** 2 - half_gap ** 2)
    cap_cx = mouth_center_x + depth - ROUND_HOLE_RADIUS
    p_top = (cap_cx - dx_circle, slit_y + half_gap)
    p_bot = (cap_cx - dx_circle, slit_y - half_gap)
    cap_mid = (cap_cx + ROUND_HOLE_RADIUS, slit_y)
    hole_center = (cap_cx, slit_y)

    return {
        "BL": left_bottom,
        "BR": right_bottom,
        "TR": right_top,
        "TL": left_top,
        "left_miter": left_miter,
        "right_miter": right_miter,
        "mouth_top": mouth_top,
        "mouth_bot": mouth_bot,
        "p_top": p_top,
        "p_bot": p_bot,
        "cap_mid": cap_mid,
        "hole_center": hole_center,
        "mouth_center": (mouth_center_x, slit_y),
        "center_shift": cm[0],
        "kink_y": kink_y,
        "lower_span": kink_y - yb,
        "upper_span": yt - kink_y,
        "centerline": (cb, cm, ct),
    }


def point_line_distance(p, a, b):
    vx = b[0] - a[0]
    vy = b[1] - a[1]
    wx = p[0] - a[0]
    wy = p[1] - a[1]
    c1 = vx * wx + vy * wy
    if c1 <= 0.0:
        return math.hypot(p[0] - a[0], p[1] - a[1])
    c2 = vx * vx + vy * vy
    if c2 <= c1:
        return math.hypot(p[0] - b[0], p[1] - b[1])
    t = c1 / c2
    q = (a[0] + t * vx, a[1] + t * vy)
    return math.hypot(p[0] - q[0], p[1] - q[1])


def node_labels_from_filter(nodes, accept):
    labels = []
    for nd in nodes:
        x = float(nd.coordinates[0])
        y = float(nd.coordinates[1])
        if accept(x, y):
            labels.append(int(nd.label))
    return sorted(set(labels))


def make_part_set(part, name, labels):
    if not labels:
        print("Warning: empty part set", name)
        return
    part.Set(name=name, nodes=part.nodes.sequenceFromLabels(labels=tuple(labels)))
    print("Part set %-24s %5d nodes" % (name, len(labels)))


def make_assembly_set(assembly, instance, name, labels):
    if not labels:
        print("Warning: empty assembly set", name)
        return None
    assembly.Set(name=name, nodes=instance.nodes.sequenceFromLabels(labels=tuple(labels)))
    return assembly.sets[name]


def seed_edge_near_point(part, point, size):
    try:
        edge = part.edges.findAt(((float(point[0]), float(point[1]), 0.0),))
        if hasattr(edge, "__len__") and not hasattr(edge, "pointOn"):
            edges = tuple(edge)
        else:
            edges = (edge,)
        part.seedEdgeBySize(
            edges=edges,
            size=size,
            deviationFactor=DEVIATION_FACTOR,
            minSizeFactor=MIN_SIZE_FACTOR,
            constraint=FINER,
        )
    except Exception as exc:
        print("Warning: could not seed edge near %s: %s" % (str(point), str(exc)))


YB, YT = -0.5 * L, 0.5 * L
half_gap = 0.5 * SLIT_GAP
slit_depth = SLIT_DEPTH_RATIO * W
geom = constant_width_geometry(sign=PRETILT_SIGN)

BL = geom["BL"]
BR = geom["BR"]
TR = geom["TR"]
TL = geom["TL"]
left_miter = geom["left_miter"]
right_miter = geom["right_miter"]
mouth_top = geom["mouth_top"]
mouth_bot = geom["mouth_bot"]
p_top = geom["p_top"]
p_bot = geom["p_bot"]
cap_mid = geom["cap_mid"]
hole_center = geom["hole_center"]
mouth_center = geom["mouth_center"]

if MODEL_NAME in mdb.models.keys():
    del mdb.models[MODEL_NAME]
M = mdb.Model(name=MODEL_NAME)
sk = M.ConstrainedSketch(name="SKETCH_ASYM_PRETILT_ONE_SLIT", sheetSize=3.0 * L)

# Left-side slit with a rounded closed end.  Sequence is counterclockwise
# around the actual constant-width solid boundary.
sk.Line(point1=BR, point2=right_miter)
sk.Line(point1=right_miter, point2=TR)
sk.Line(point1=TR, point2=TL)
sk.Line(point1=TL, point2=mouth_top)
sk.Line(point1=mouth_top, point2=p_top)
sk.Arc3Points(point1=p_top, point2=p_bot, point3=cap_mid)
sk.Line(point1=p_bot, point2=mouth_bot)
sk.Line(point1=mouth_bot, point2=BL)
sk.Line(point1=BL, point2=BR)

part = M.Part(name=PART_NAME, dimensionality=TWO_D_PLANAR, type=DEFORMABLE_BODY)
part.BaseShell(sketch=sk)

shear = YOUNG_MODULUS / (2.0 * (1.0 + POISSON_RATIO))
bulk = YOUNG_MODULUS / (3.0 * (1.0 - 2.0 * POISSON_RATIO))
C10 = 0.5 * shear
D1 = 2.0 / bulk
mat = M.Material(name="MAT_NEAR_INCOMPRESSIBLE_NEO_HOOKEAN")
mat.Density(table=((DENSITY,),))
mat.Hyperelastic(
    materialType=ISOTROPIC,
    testData=OFF,
    type=NEO_HOOKE,
    volumetricResponse=VOLUMETRIC_DATA,
    table=((C10, D1),),
)
if DAMPING_ALPHA > 0:
    mat.Damping(alpha=DAMPING_ALPHA)
M.HomogeneousSolidSection(
    name="SEC_PLANE_STRESS_THICKNESS_1",
    material="MAT_NEAR_INCOMPRESSIBLE_NEO_HOOKEAN",
    thickness=THICKNESS,
)
part.SectionAssignment(region=regionToolset.Region(faces=part.faces[:]), sectionName="SEC_PLANE_STRESS_THICKNESS_1")

part.seedPart(size=GLOBAL_MESH_SIZE, deviationFactor=DEVIATION_FACTOR, minSizeFactor=MIN_SIZE_FACTOR)
seed_edge_near_point(part, ((mouth_top[0] + p_top[0]) / 2.0, (mouth_top[1] + p_top[1]) / 2.0), SLIT_MESH_SIZE)
seed_edge_near_point(part, ((mouth_bot[0] + p_bot[0]) / 2.0, (mouth_bot[1] + p_bot[1]) / 2.0), SLIT_MESH_SIZE)
seed_edge_near_point(part, cap_mid, ROUND_MESH_SIZE)
elem_type = mesh.ElemType(elemCode=CPS4R, elemLibrary=EXPLICIT, secondOrderAccuracy=OFF, hourglassControl=DEFAULT)
part.setElementType(regions=(part.faces[:],), elemTypes=(elem_type,))
try:
    part.setMeshControls(regions=part.faces[:], elemShape=QUAD_DOMINATED, technique=FREE)
except Exception:
    pass
part.generateMesh()

all_nodes = list(part.nodes)
labels_bottom = node_labels_from_filter(all_nodes, lambda x, y: abs(y - YB) <= NODE_TOL)
labels_top = node_labels_from_filter(all_nodes, lambda x, y: abs(y - YT) <= NODE_TOL)
labels_upper_lip = node_labels_from_filter(
    all_nodes,
    lambda x, y: point_line_distance((x, y), mouth_top, p_top) <= max(NODE_TOL, 1.8 * SLIT_MESH_SIZE),
)
labels_lower_lip = node_labels_from_filter(
    all_nodes,
    lambda x, y: point_line_distance((x, y), mouth_bot, p_bot) <= max(NODE_TOL, 1.8 * SLIT_MESH_SIZE),
)
labels_tip = node_labels_from_filter(
    all_nodes,
    lambda x, y: math.hypot(x - cap_mid[0], y - cap_mid[1]) <= ROUND_HOLE_RADIUS + 2.0 * ROUND_MESH_SIZE,
)
labels_mouth = node_labels_from_filter(
    all_nodes,
    lambda x, y: math.hypot(x - mouth_center[0], y - mouth_center[1]) <= max(1.2, 2.0 * SLIT_MESH_SIZE),
)
labels_mid_marker = node_labels_from_filter(
    all_nodes,
    lambda x, y: math.hypot(x - hole_center[0], y - hole_center[1]) <= ROUND_HOLE_RADIUS + 2.5 * ROUND_MESH_SIZE,
)

sets = {
    "SET_BOTTOM": labels_bottom,
    "SET_TOP": labels_top,
    "SLIT_1_UPPER_LIP": labels_upper_lip,
    "SLIT_1_LOWER_LIP": labels_lower_lip,
    "SLIT_1_TIP_WALL": labels_tip,
    "SLIT_1_MOUTH_EDGE": labels_mouth,
    "SET_MIDPOINT_MARKER": labels_mid_marker,
}
for name, labels in sets.items():
    make_part_set(part, name, labels)

A = M.rootAssembly
A.DatumCsysByDefault(CARTESIAN)
inst = A.Instance(name=INSTANCE_NAME, part=part, dependent=ON)
asm_sets = {}
for name, labels in sets.items():
    asm_sets[name] = make_assembly_set(A, inst, name, labels)

M.ExplicitDynamicsStep(name="STEP_CYCLIC_COMPRESSION", previous="Initial", timePeriod=STEP_TIME, improvedDtMethod=ON)
M.SmoothStepAmplitude(name="AMP_CYCLIC_TOP_U2", timeSpan=STEP, data=((0.0, 0.0), (0.5 * STEP_TIME, 1.0), (STEP_TIME, 0.0)))

M.DisplacementBC(name="BC_BOTTOM_ENCASTRED", createStepName="Initial", region=asm_sets["SET_BOTTOM"], u1=0.0, u2=0.0)
M.DisplacementBC(
    name="BC_TOP_CYCLIC_VERTICAL",
    createStepName="STEP_CYCLIC_COMPRESSION",
    region=asm_sets["SET_TOP"],
    u1=UNSET if TOP_U1_MODE in ("free", "unset") else 0.0,
    u2=TOP_U2_MAX,
    amplitude="AMP_CYCLIC_TOP_U2",
)

M.ContactProperty("INTPROP_FRICTIONLESS_HARD_CONTACT")
M.interactionProperties["INTPROP_FRICTIONLESS_HARD_CONTACT"].TangentialBehavior(formulation=FRICTIONLESS)
M.interactionProperties["INTPROP_FRICTIONLESS_HARD_CONTACT"].NormalBehavior(
    pressureOverclosure=HARD,
    allowSeparation=ON,
    constraintEnforcementMethod=DEFAULT,
)
try:
    M.ContactExp(name="INT_GENERAL_SELF_CONTACT", createStepName="STEP_CYCLIC_COMPRESSION")
    M.interactions["INT_GENERAL_SELF_CONTACT"].includedPairs.setValuesInStep(stepName="STEP_CYCLIC_COMPRESSION", useAllstar=ON)
    M.interactions["INT_GENERAL_SELF_CONTACT"].contactPropertyAssignments.appendInStep(
        stepName="STEP_CYCLIC_COMPRESSION",
        assignments=((GLOBAL, SELF, "INTPROP_FRICTIONLESS_HARD_CONTACT"),),
    )
except Exception as exc:
    print("Warning: CAE general contact creation failed; input patch still writes contact. %s" % str(exc))

try:
    M.fieldOutputRequests["F-Output-1"].setValues(
        variables=("U", "RF", "V", "A", "S", "LE", "CSTRESS", "CDISP"),
        numIntervals=FIELD_INTERVALS,
    )
except Exception as exc:
    print("Warning: field output edit skipped: %s" % str(exc))
try:
    M.historyOutputRequests["H-Output-1"].setValues(
        variables=("ALLIE", "ALLKE", "ALLWK", "ETOTAL"),
        timeInterval=HISTORY_INTERVAL,
    )
except Exception as exc:
    print("Warning: history output edit skipped: %s" % str(exc))

job = mdb.Job(
    name=JOB_NAME,
    model=MODEL_NAME,
    description="Asymmetric pretilted one slit at shifted kink, cyclic vertical compression, no indenter",
    type=ANALYSIS,
    explicitPrecision=SINGLE,
    nodalOutputPrecision=SINGLE,
)
job.writeInput(consistencyChecking=OFF)


def patch_input(path):
    with open(path, "r") as f:
        txt = f.read()
    txt = txt.replace(
        "*Output, field, variable=PRESELECT",
        "*Output, field, number interval=%d, variable=PRESELECT" % FIELD_INTERVALS,
    )
    txt = txt.replace(
        "*Output, history, variable=PRESELECT",
        "*Output, history, time interval=%.9g, variable=PRESELECT" % HISTORY_INTERVAL,
    )
    if "*Fixed Mass Scaling" not in txt:
        dyn = txt.find("*Dynamic, Explicit")
        if dyn >= 0:
            line1 = txt.find("\n", dyn)
            line2 = txt.find("\n", line1 + 1)
            txt = txt[: line2 + 1] + "*Fixed Mass Scaling, dt=%.9g, type=below min\n" % MASS_SCALE_DT + txt[line2 + 1 :]
    if "*Contact Inclusions, ALL EXTERIOR" not in txt:
        step = txt.find("*Step")
        dyn = txt.find("*Dynamic", step)
        block = (
            "**\n"
            "** GENERAL CONTACT - frictionless hard contact\n"
            "*Contact, op=NEW\n"
            "*Contact Inclusions, ALL EXTERIOR\n"
            "*Contact Property Assignment\n"
            " ,  , INTPROP_FRICTIONLESS_HARD_CONTACT\n"
            "**\n"
        )
        if step >= 0 and dyn >= 0:
            txt = txt[:dyn] + block + txt[dyn:]
    with open(path, "w") as f:
        f.write(txt)


patch_input(JOB_NAME + ".inp")
mdb.saveAs(pathName=JOB_NAME + ".cae")

print("Built", JOB_NAME)
print("  cwd:", os.getcwd())
print("  INP:", os.path.abspath(JOB_NAME + ".inp"))
print("  CAE:", os.path.abspath(JOB_NAME + ".cae"))
print("  geometry: L=%.3f W=%.3f tilt=%.3f sign=%+.0f center_shift=%.6f kink_y=%.6f lower=%.6f upper=%.6f constant_width=ON" % (L, W, TILT_DEG, PRETILT_SIGN, geom["center_shift"], geom["kink_y"], geom["lower_span"], geom["upper_span"]))
print("  slit: side=L depth=%.3f gap=%.3f r=%.3f" % (slit_depth, SLIT_GAP, ROUND_HOLE_RADIUS))
print("  loading: cyclic top U2 %.3f over time %.3f, no indenter" % (TOP_U2_MAX, STEP_TIME))
print("  top_u1_mode:", TOP_U1_MODE)
