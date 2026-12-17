"""Rhino boolean and geometric operations."""

from __future__ import annotations

from typing import TYPE_CHECKING

import Rhino  # type: ignore
import Rhino.Geometry as rg  # type: ignore
from compas.datastructures import Mesh
from compas.geometry import Box
from compas.geometry import Frame
from compas.geometry import Plane
from compas.geometry import Point
from compas.geometry import Polyline
from compas.tolerance import TOL
from compas_rhino.conversions import plane_to_rhino

from compas_brep.curves import edge_curve_from_data
from compas_brep.edge import BrepEdge
from compas_brep.errors import BrepError
from compas_brep.errors import BrepFilletError
from compas_brep.errors import BrepTrimmingError
from compas_brep.exchange import LOOP_OUTER
from compas_brep.exchange import document_version
from compas_brep.exchange import face_loops_from_data
from compas_brep.exchange import trim_pcurve_from_data
from compas_brep.face import BrepFace
from compas_brep.loop import BrepLoop
from compas_brep.surfaces import surface_from_data
from compas_brep.trim import BrepTrim
from compas_brep.vertex import BrepVertex

from .conversion import brep_to_rhino
from .conversion import rhino_to_brep

if TYPE_CHECKING:
    from compas.geometry import Transformation

    from compas_brep.brep import Brep

# =============================================================================
# Boolean operations
# =============================================================================


_RHINO_TOL = 1e-6  # Rhino boolean ops require at least 1e-6; TOL.absolute (1e-9) is too tight


def _results(results, operation: str) -> list[Brep]:
    """Wrap every Brep a Rhino boolean returned, not just the first.

    Rhino hands back one Brep per resulting piece. ``None`` means the operation
    failed; an empty array means it succeeded and nothing was left.
    """
    if results is None:
        raise BrepError(f"Boolean {operation} failed")
    return [rhino_to_brep(result) for result in results]


def boolean_difference(brep_a: Brep, brep_b: Brep) -> list[Brep]:
    """Boolean subtraction: A - B. One Brep per resulting piece."""
    shape_a = brep_to_rhino(brep_a)
    shape_b = brep_to_rhino(brep_b)
    results = Rhino.Geometry.Brep.CreateBooleanDifference(
        [shape_a],
        [shape_b],
        max(TOL.absolute, _RHINO_TOL),
    )
    return _results(results, "difference")


def boolean_union(brep_a: Brep, brep_b: Brep) -> list[Brep]:
    """Boolean union: A + B. One Brep per resulting piece."""
    shape_a = brep_to_rhino(brep_a)
    shape_b = brep_to_rhino(brep_b)
    results = Rhino.Geometry.Brep.CreateBooleanUnion(
        [shape_a, shape_b],
        max(TOL.absolute, _RHINO_TOL),
    )
    return _results(results, "union")


def boolean_intersection(brep_a: Brep, brep_b: Brep) -> list[Brep]:
    """Boolean intersection: A & B. One Brep per resulting piece."""
    shape_a = brep_to_rhino(brep_a)
    shape_b = brep_to_rhino(brep_b)
    results = Rhino.Geometry.Brep.CreateBooleanIntersection(
        [shape_a],
        [shape_b],
        max(TOL.absolute, _RHINO_TOL),
    )
    return _results(results, "intersection")


# =============================================================================
# Instance operations
# =============================================================================


def cap_planar_holes_outward(rhino_brep: rg.Brep, tolerance: float) -> rg.Brep | None:
    """Cap planar holes in a native Brep, or return ``None`` if Rhino capped nothing."""
    capped = rhino_brep.CapPlanarHoles(tolerance)
    # The caps follow the open shell, so one that faces inward closes into an inside-out solid.
    if capped is not None and capped.SolidOrientation == rg.BrepSolidOrientation.Inward:
        capped.Flip()
    return capped


def rhino_trimmed(brep: Brep, plane: Plane) -> Brep:
    """Rhino implementation of brep.trimmed(plane)."""
    shape = brep_to_rhino(brep).DuplicateBrep()
    # Rhino's Trim can return the wrong side, or nothing, for a face with sharp corners in it.
    shape.Faces.SplitKinkyFaces(Rhino.RhinoMath.DefaultAngleTolerance, True)
    rhino_plane = plane_to_rhino(plane)
    results = shape.Trim(rhino_plane, TOL.absolute)
    if not results:
        raise BrepTrimmingError("Trim operation ended with no result")
    result = results[0]
    capped = cap_planar_holes_outward(result, TOL.absolute)
    if capped:
        result = capped
    return rhino_to_brep(result)


def rhino_split(brep: Brep, cutter: Brep) -> list[Brep]:
    """Rhino implementation of brep.split(cutter_brep)."""
    shape = brep_to_rhino(brep)
    cutter_shape = brep_to_rhino(cutter)
    results = shape.Split(cutter_shape, TOL.absolute)
    return [rhino_to_brep(r) for r in results]


def rhino_slice(brep: Brep, plane: Plane) -> list[Polyline]:
    """Rhino implementation of brep.slice(plane) — returns intersection polylines."""
    shape = brep_to_rhino(brep)
    rhino_plane = plane_to_rhino(plane)
    curves = Rhino.Geometry.Brep.CreateContourCurves(shape, rhino_plane)
    polylines = []
    for crv in curves:
        # Sample the curve to produce a polyline
        nurbs = crv.ToNurbsCurve()
        if nurbs is None:
            continue
        t0 = nurbs.Domain[0]
        t1 = nurbs.Domain[1]
        n_pts = 32
        pts = []
        for i in range(n_pts + 1):
            t = t0 + (t1 - t0) * i / n_pts
            p = nurbs.PointAt(t)
            pts.append(Point(p.X, p.Y, p.Z))
        polylines.append(Polyline(pts))
    return polylines


def rhino_fillet(brep: Brep, radius: float, edges: list[int] | None = None) -> Brep:
    """Fillet edges of a Brep."""
    rhino_brep = brep_to_rhino(brep)
    if edges is not None:
        edge_indices = edges
    else:
        edge_indices = list(range(rhino_brep.Edges.Count))

    fillets = rg.Brep.CreateFilletEdges(
        rhino_brep,
        edge_indices,
        [radius] * len(edge_indices),
        [radius] * len(edge_indices),
        rg.BlendType.Fillet,
        rg.RailType.DistanceFromEdge,
        0.001,
    )
    if fillets and len(fillets) > 0:
        return rhino_to_brep(fillets[0])
    raise BrepFilletError("Fillet operation failed")


def rhino_cap_planar_holes(brep: Brep) -> Brep:
    """Cap planar holes in a Brep."""
    rhino_brep = brep_to_rhino(brep)
    capped = cap_planar_holes_outward(rhino_brep, 0.001)
    if capped is not None:
        return rhino_to_brep(capped)
    return brep


def rhino_contains(brep: Brep, point: Point) -> bool:
    """Check if a point is contained inside a solid Brep."""
    rhino_brep = brep_to_rhino(brep)
    if not rhino_brep.IsSolid:
        return False
    pt = rg.Point3d(point.x, point.y, point.z)
    return rhino_brep.IsPointInside(pt, 0.001, False)


def rhino_flip(brep: Brep) -> Brep:
    """Flip face orientations of a Brep."""
    rhino_brep = brep_to_rhino(brep)
    rhino_brep.Flip()
    return rhino_to_brep(rhino_brep)


def rhino_fix(brep: Brep) -> Brep:
    """Repair a Brep."""
    rhino_brep = brep_to_rhino(brep)
    rhino_brep.Repair(0.001)
    return rhino_to_brep(rhino_brep)


def rhino_tessellate(brep: Brep, linear_deflection: float = 0.1, n: int = 16, n_curves: int = 64) -> tuple[Mesh, list[Polyline]]:
    """Tessellate a Brep via Rhino.Geometry — returns (Mesh, list[Polyline])."""
    rhino_brep = brep_to_rhino(brep)
    params = rg.MeshingParameters.Default
    params.MaximumEdgeLength = linear_deflection
    params.GridAngle = 3.14159 / max(n * 4, 16)

    meshes = rg.Mesh.CreateFromBrep(rhino_brep, params)
    all_verts = []
    all_faces = []
    offset = 0
    for rmesh in meshes:
        rmesh.Faces.ConvertQuadsToTriangles()
        for v in rmesh.Vertices:
            all_verts.append([v.X, v.Y, v.Z])
        for f in rmesh.Faces:
            if f.IsTriangle:
                all_faces.append([offset + f.A, offset + f.B, offset + f.C])
            else:
                all_faces.append([offset + f.A, offset + f.B, offset + f.C])
                all_faces.append([offset + f.A, offset + f.C, offset + f.D])
        offset += rmesh.Vertices.Count

    mesh = Mesh.from_vertices_and_faces(all_verts, all_faces) if all_verts else Mesh()

    boundaries = []
    for i in range(rhino_brep.Edges.Count):
        edge = rhino_brep.Edges[i]
        crv = edge.EdgeCurve
        if crv is None:
            continue
        t0 = crv.Domain.Min
        t1 = crv.Domain.Max
        pts = []
        for j in range(n_curves + 1):
            t = t0 + (t1 - t0) * j / n_curves
            p = crv.PointAt(t)
            pts.append(Point(p.X, p.Y, p.Z))
        if len(pts) >= 2:
            boundaries.append(Polyline(pts))

    return mesh, boundaries


def rhino_copy(brep: Brep) -> Brep:
    """Return a deep copy of a Brep."""
    return rhino_to_brep(brep_to_rhino(brep).Duplicate())


def rhino_transform(brep: Brep, transformation: Transformation) -> Brep:
    """Apply a COMPAS Transformation to a Brep and return the result."""
    rhino_brep = brep_to_rhino(brep).Duplicate()
    m = transformation.matrix
    xform = Rhino.Geometry.Transform(1.0)
    xform.M00 = m[0][0]
    xform.M01 = m[0][1]
    xform.M02 = m[0][2]
    xform.M03 = m[0][3]  # noqa: E702
    xform.M10 = m[1][0]
    xform.M11 = m[1][1]
    xform.M12 = m[1][2]
    xform.M13 = m[1][3]  # noqa: E702
    xform.M20 = m[2][0]
    xform.M21 = m[2][1]
    xform.M22 = m[2][2]
    xform.M23 = m[2][3]  # noqa: E702
    xform.M30 = m[3][0]
    xform.M31 = m[3][1]
    xform.M32 = m[3][2]
    xform.M33 = m[3][3]  # noqa: E702
    rhino_brep.Transform(xform)
    return rhino_to_brep(rhino_brep)


def rhino_area(brep: Brep) -> float:
    """Return the surface area of a Brep."""
    mp = Rhino.Geometry.AreaMassProperties.Compute(brep_to_rhino(brep))
    return mp.Area if mp is not None else 0.0


def rhino_volume(brep: Brep) -> float:
    """Return the enclosed volume of a solid Brep."""
    mp = Rhino.Geometry.VolumeMassProperties.Compute(brep_to_rhino(brep))
    return mp.Volume if mp is not None else 0.0


def rhino_centroid(brep: Brep) -> Point:
    """Return the area centroid of a Brep as a COMPAS Point."""
    mp = Rhino.Geometry.AreaMassProperties.Compute(brep_to_rhino(brep))
    if mp is None:
        return Point(0, 0, 0)
    c = mp.Centroid
    return Point(c.X, c.Y, c.Z)


def rhino_aabb(brep: Brep) -> Box:
    """Return the axis-aligned bounding box of a Brep as a COMPAS Box."""
    bbox = brep_to_rhino(brep).GetBoundingBox(True)
    mn, mx = bbox.Min, bbox.Max
    cx, cy, cz = (mn.X + mx.X) / 2, (mn.Y + mx.Y) / 2, (mn.Z + mx.Z) / 2
    return Box(mx.X - mn.X, mx.Y - mn.Y, mx.Z - mn.Z, frame=Frame(Point(cx, cy, cz), [1, 0, 0], [0, 1, 0]))


def rhino_is_solid(brep: Brep) -> bool:
    """Return True if the Brep is a closed solid."""
    return brep_to_rhino(brep).IsSolid


def rhino_is_valid(brep: Brep) -> bool:
    """Return True if the Brep passes Rhino's validity check."""
    return brep_to_rhino(brep).IsValid


def rhino_rebuild(brep: Brep, data: dict) -> None:
    """Rebuild native Rhino.Geometry.Brep from a STEP-inspired JSON data dict.

    Constructs Python topology from the data dict (same intermediate objects as
    occ_rebuild), then calls brep_to_rhino to build the native Rhino shape which
    is cached on brep._native_brep.
    """
    vertices = [BrepVertex(Point(*xyz)) for xyz in data["vertices"]]

    edges = []
    for ed in data["edges"]:
        start = vertices[ed["start"]]
        end = vertices[ed["end"]]
        curve, domain = edge_curve_from_data(ed["curve"])
        edges.append(BrepEdge(start, end, curve=curve, domain=domain))

    version = document_version(data)

    all_loops = []
    faces = []
    for fd in data["faces"]:
        surface = surface_from_data(fd["surface"])

        outer_loop = None
        inner_loops = []
        for role, loop_data in face_loops_from_data(fd, version):
            trims = []
            for td in loop_data:
                edge_id = td["edge"]
                is_singular = edge_id == -1
                trims.append(
                    BrepTrim(
                        edge=None if is_singular else edges[edge_id],
                        is_reversed=td.get("is_reversed", False),
                        curve_2d=trim_pcurve_from_data(td, version),
                        vertex=vertices[td["vertex"]] if is_singular else None,
                    )
                )
            loop = BrepLoop(trims=trims)
            all_loops.append(loop)
            if role == LOOP_OUTER:
                if outer_loop is not None:
                    raise BrepError("Face has more than one outer loop")
                outer_loop = loop
            else:
                inner_loops.append(loop)

        if outer_loop is None:
            raise BrepError("Face has no outer loop")

        face = BrepFace(
            outer_loop,
            surface=surface,
            is_reversed=fd.get("is_reversed", False),
        )
        for inner_loop in inner_loops:
            face.add_loop(inner_loop)
        faces.append(face)

    brep._vertices = vertices
    brep._edges = edges
    brep._loops = all_loops
    brep._faces = faces
    brep._topology_loaded = True
    brep_to_rhino(brep)
