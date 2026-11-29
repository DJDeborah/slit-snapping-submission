# -*- coding: utf-8 -*-
"""Export deformed mesh and element-averaged Mises stress from an Abaqus ODB.

Usage:
    abaqus python export_asymmetric_mesh_stress.py job.odb out_prefix frame1 frame2 ...
"""
from __future__ import print_function

import csv
import sys

from odbAccess import openOdb


def main():
    if len(sys.argv) < 4:
        raise SystemExit("usage: abaqus python export_asymmetric_mesh_stress.py job.odb out_prefix frame1 frame2 ...")
    odb_path = sys.argv[1]
    out_prefix = sys.argv[2]
    frame_ids = [int(value) for value in sys.argv[3:]]
    odb = openOdb(odb_path, readOnly=True)
    step = odb.steps[odb.steps.keys()[-1]]
    inst = odb.rootAssembly.instances[odb.rootAssembly.instances.keys()[0]]

    with open(out_prefix + "_elements.csv", "wb") as handle:
        writer = csv.writer(handle)
        writer.writerow(["element", "n1", "n2", "n3", "n4"])
        for element in inst.elements:
            connection = list(element.connectivity)
            while len(connection) < 4:
                connection.append("")
            writer.writerow([element.label] + connection[:4])

    initial = dict((int(node.label), (float(node.coordinates[0]), float(node.coordinates[1]))) for node in inst.nodes)
    with open(out_prefix + "_nodes.csv", "wb") as handle:
        writer = csv.writer(handle)
        writer.writerow(["frame", "time", "node", "x0", "y0", "ux", "uy", "x", "y"])
        for frame_id in frame_ids:
            frame = step.frames[frame_id]
            displacement = frame.fieldOutputs["U"].getSubset(region=inst).values
            umap = dict((int(value.nodeLabel), (float(value.data[0]), float(value.data[1]))) for value in displacement)
            for label in sorted(initial.keys()):
                x0, y0 = initial[label]
                ux, uy = umap.get(label, (0.0, 0.0))
                writer.writerow([frame_id, frame.frameValue, label, x0, y0, ux, uy, x0 + ux, y0 + uy])

    with open(out_prefix + "_stress.csv", "wb") as handle:
        writer = csv.writer(handle)
        writer.writerow(["frame", "time", "element", "mises"])
        for frame_id in frame_ids:
            frame = step.frames[frame_id]
            accum = {}
            count = {}
            for value in frame.fieldOutputs["S"].getSubset(region=inst).values:
                label = int(value.elementLabel)
                mises = float(value.mises)
                accum[label] = accum.get(label, 0.0) + mises
                count[label] = count.get(label, 0) + 1
            for label in sorted(accum.keys()):
                writer.writerow([frame_id, frame.frameValue, label, accum[label] / count[label]])
    odb.close()
    print("wrote", out_prefix + "_nodes.csv", out_prefix + "_elements.csv", out_prefix + "_stress.csv")


if __name__ == "__main__":
    main()
