"""Pip-installable OCP operations for the public COMPAS Brep contract.

The public object remains compas.geometry.Brep. Provider wrappers are temporary
views of its native payload; kernel-specific topology stays with this package.
"""

from compas.geometry import Brep
from compas.plugins import plugin


def _adapter(brep):
    from compas_brep import Brep as BackendBrep

    result = getattr(brep, "_compas_brep_adapter", None)
    if result is None or result.native_brep is not brep.native_brep:
        result = BackendBrep()
        result._native_brep = brep.native_brep
        brep._compas_brep_adapter = result
    return result


def _compound(breps):
    from OCP.BRep import BRep_Builder
    from OCP.TopoDS import TopoDS_Compound

    native = TopoDS_Compound()
    builder = BRep_Builder()
    builder.MakeCompound(native)
    for brep in breps:
        builder.Add(native, brep.native_brep)
    return native


def _wrap(result):
    if isinstance(result, list):
        return _wrap(result[0]) if len(result) == 1 else Brep(_compound(result))
    core = Brep(result.native_brep)
    core._compas_brep_adapter = result
    return core


def _operand(brep):
    return _adapter(Brep(_compound(brep))) if isinstance(brep, list) else _adapter(brep)


@plugin(category="brep-factories", requires=["OCP"])
def from_box(*args, **kwargs):
    from compas_brep import Brep as BackendBrep

    return _wrap(BackendBrep.from_box(*args, **kwargs))


@plugin(category="brep-factories", requires=["OCP"])
def from_cylinder(*args, **kwargs):
    from compas_brep import Brep as BackendBrep

    return _wrap(BackendBrep.from_cylinder(*args, **kwargs))


@plugin(category="brep-factories", requires=["OCP"])
def from_sphere(*args, **kwargs):
    from compas_brep import Brep as BackendBrep

    return _wrap(BackendBrep.from_sphere(*args, **kwargs))


@plugin(category="brep-factories", requires=["OCP"])
def from_cone(*args, **kwargs):
    from compas_brep import Brep as BackendBrep

    return _wrap(BackendBrep.from_cone(*args, **kwargs))


@plugin(category="brep-factories", requires=["OCP"])
def from_torus(*args, **kwargs):
    from compas_brep import Brep as BackendBrep

    return _wrap(BackendBrep.from_torus(*args, **kwargs))


@plugin(category="brep-factories", requires=["OCP"])
def from_mesh(*args, **kwargs):
    from compas_brep import Brep as BackendBrep

    return _wrap(BackendBrep.from_mesh(*args, **kwargs))


@plugin(category="brep-factories", requires=["OCP"])
def from_loft(*args, **kwargs):
    from compas_brep import Brep as BackendBrep

    return _wrap(BackendBrep.from_loft(*args, **kwargs))


@plugin(category="brep-factories", requires=["OCP"])
def from_curves(*args, **kwargs):
    from compas_brep import Brep as BackendBrep

    return _wrap(BackendBrep.from_curves(*args, **kwargs))


@plugin(category="brep-factories", requires=["OCP"])
def from_polygons(*args, **kwargs):
    from compas_brep import Brep as BackendBrep

    return _wrap(BackendBrep.from_polygons(*args, **kwargs))


@plugin(category="brep-factories", requires=["OCP"])
def from_polygon(polygon, holes=()):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon
    from OCP.gp import gp_Pnt
    from OCP.ShapeFix import ShapeFix_Face

    def wire(polygon):
        maker = BRepBuilderAPI_MakePolygon()
        for point in polygon.points:
            maker.Add(gp_Pnt(*point))
        maker.Close()
        return maker.Wire()

    face = BRepBuilderAPI_MakeFace(wire(polygon), True)
    for hole in holes:
        face.Add(wire(hole))
    # The holes need the opposite orientation of the boundary, whatever the orientation of the input.
    fixer = ShapeFix_Face(face.Face())
    fixer.FixOrientation()
    return Brep(fixer.Face())


@plugin(category="brep-factories", requires=["OCP"])
def from_brepfaces(*args, **kwargs):
    from compas_brep import Brep as BackendBrep

    return _wrap(BackendBrep.from_brepfaces(*args, **kwargs))


@plugin(category="brep-factories", requires=["OCP"])
def from_native(native_brep):
    return Brep(native_brep)


@plugin(category="brep-factories", requires=["OCP"])
def from_breps(breps):
    return Brep(_compound(breps))


@plugin(category="brep-factories", requires=["OCP"])
def from_plane(plane, domain_u=(-1, 1), domain_v=(-1, 1)):
    from compas_brep import Brep as BackendBrep

    return _wrap(BackendBrep.from_plane(plane, domain_u, domain_v))


@plugin(category="brep-factories", requires=["OCP"])
def from_extrusion(curve, vector, cap_ends=True):
    if not cap_ends:
        raise NotImplementedError("The OCP provider does not implement uncapped extrusion")
    from compas_brep import Brep as BackendBrep

    return _wrap(BackendBrep.from_extrusion(curve, vector, cap_ends))


@plugin(category="brep-factories", requires=["OCP"])
def from_pipe(path, radius):
    from compas_brep import Brep as BackendBrep

    return _wrap(BackendBrep.from_pipe(path, radius))


@plugin(category="brep-interchange", pluggable_name="ocp.read", requires=["OCP"])
def read_brep_interchange(data):
    from compas_brep.backend.occ.interchange import read_brep

    return read_brep(data)


@plugin(category="brep-interchange", pluggable_name="ocp.write", requires=["OCP"])
def write_brep_interchange(native, *, units):
    from compas_brep.backend.occ.interchange import write_brep

    return write_brep(native, units=units)


@plugin(category="brep-interchange", pluggable_name="writer_backend", requires=["OCP"])
def brep_interchange_writer_backend(native):
    """Claim native OCP shapes for the OCP interchange writer."""
    from OCP.TopoDS import TopoDS_Shape

    return "ocp" if isinstance(native, TopoDS_Shape) else None


@plugin(category="brep-queries", requires=["OCP"])
def brep_frame(brep):
    return _adapter(brep).frame


def _subshapes(native, kind):
    """The distinct subshapes of a kind, each once even if it is shared, such as an edge between two faces."""
    from OCP.TopExp import TopExp_Explorer

    # TopoDS hashing ignores orientation, so it identifies shapes as IsSame does.
    result = {}
    explorer = TopExp_Explorer(native, kind)
    while explorer.More():
        shape = explorer.Current()
        result.setdefault(hash(shape), shape)
        explorer.Next()
    return list(result.values())


def _unsupported(query):
    raise NotImplementedError("The OCP provider does not implement the Brep query: " + query)


# =============================================================================
# Classification
# =============================================================================


@plugin(category="brep-queries", requires=["OCP"])
def brep_orientation(brep):
    # TopAbs_Orientation has the values of compas.geometry.BrepOrientation.
    return int(brep.native_brep.Orientation())


@plugin(category="brep-queries", requires=["OCP"])
def brep_type(brep):
    # TopAbs_ShapeEnum has the values of compas.geometry.BrepType.
    return int(brep.native_brep.ShapeType())


@plugin(category="brep-queries", requires=["OCP"])
def brep_is_valid(brep):
    from OCP.BRepCheck import BRepCheck_Analyzer

    return BRepCheck_Analyzer(brep.native_brep).IsValid()


@plugin(category="brep-queries", requires=["OCP"])
def brep_is_closed(brep):
    from OCP.BRep import BRep_Tool
    from OCP.TopAbs import TopAbs_SHELL

    native = brep.native_brep
    shells = _subshapes(native, TopAbs_SHELL)
    return all(BRep_Tool.IsClosed_s(shell) for shell in shells) if shells else BRep_Tool.IsClosed_s(native)


@plugin(category="brep-queries", requires=["OCP"])
def brep_is_infinite(brep):
    return brep.native_brep.Infinite()


@plugin(category="brep-queries", requires=["OCP"])
def brep_is_solid(brep):
    from OCP.TopAbs import TopAbs_SOLID

    return brep.native_brep.ShapeType() == TopAbs_SOLID


@plugin(category="brep-queries", requires=["OCP"])
def brep_is_shell(brep):
    from OCP.TopAbs import TopAbs_SHELL

    return brep.native_brep.ShapeType() == TopAbs_SHELL


@plugin(category="brep-queries", requires=["OCP"])
def brep_is_surface(brep):
    from OCP.TopAbs import TopAbs_FACE

    return brep.native_brep.ShapeType() == TopAbs_FACE


@plugin(category="brep-queries", requires=["OCP"])
def brep_is_compound(brep):
    from OCP.TopAbs import TopAbs_COMPOUND

    return brep.native_brep.ShapeType() == TopAbs_COMPOUND


@plugin(category="brep-queries", requires=["OCP"])
def brep_is_compoundsolid(brep):
    from OCP.TopAbs import TopAbs_COMPSOLID

    return brep.native_brep.ShapeType() == TopAbs_COMPSOLID


@plugin(category="brep-queries", requires=["OCP"])
def brep_is_orientable(brep):
    _unsupported("is_orientable")


@plugin(category="brep-queries", requires=["OCP"])
def brep_is_convex(brep):
    _unsupported("is_convex")


@plugin(category="brep-queries", requires=["OCP"])
def brep_is_manifold(brep):
    _unsupported("is_manifold")


# =============================================================================
# Bounds
# =============================================================================


@plugin(category="brep-queries", requires=["OCP"])
def brep_aabb(brep):
    from compas.geometry import Box
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib

    bounds = Bnd_Box()
    BRepBndLib.Add_s(brep.native_brep, bounds, True)
    low, high = bounds.CornerMin(), bounds.CornerMax()
    return Box.from_diagonal(([low.X(), low.Y(), low.Z()], [high.X(), high.Y(), high.Z()]))


@plugin(category="brep-queries", requires=["OCP"])
def brep_obb(brep):
    from compas.geometry import Box
    from compas.geometry import Frame
    from OCP.Bnd import Bnd_OBB
    from OCP.BRepBndLib import BRepBndLib

    bounds = Bnd_OBB()
    BRepBndLib.AddOBB_s(brep.native_brep, bounds, True, True, True)
    center, xaxis, yaxis = bounds.Center(), bounds.XDirection(), bounds.YDirection()
    frame = Frame([center.X(), center.Y(), center.Z()], [xaxis.X(), xaxis.Y(), xaxis.Z()], [yaxis.X(), yaxis.Y(), yaxis.Z()])
    return Box(2 * bounds.XHSize(), 2 * bounds.YHSize(), 2 * bounds.ZHSize(), frame=frame)


# =============================================================================
# Topology
# =============================================================================


@plugin(category="brep-queries", requires=["OCP"])
def brep_vertices(brep):
    return list(_adapter(brep).vertices)


@plugin(category="brep-queries", requires=["OCP"])
def brep_edges(brep):
    return list(_adapter(brep).edges)


@plugin(category="brep-queries", requires=["OCP"])
def brep_trims(brep):
    return list(_adapter(brep).trims)


@plugin(category="brep-queries", requires=["OCP"])
def brep_loops(brep):
    return list(_adapter(brep).loops)


@plugin(category="brep-queries", requires=["OCP"])
def brep_faces(brep):
    return list(_adapter(brep).faces)


@plugin(category="brep-queries", requires=["OCP"])
def brep_shells(brep):
    from OCP.TopAbs import TopAbs_SHELL

    return [Brep(shell) for shell in _subshapes(brep.native_brep, TopAbs_SHELL)]


@plugin(category="brep-queries", requires=["OCP"])
def brep_solids(brep):
    from OCP.TopAbs import TopAbs_SOLID

    return [Brep(solid) for solid in _subshapes(brep.native_brep, TopAbs_SOLID)]


# =============================================================================
# Copies and tessellation
# =============================================================================


@plugin(category="brep-operations", requires=["OCP"])
def brep_copy(brep):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy

    return Brep(BRepBuilderAPI_Copy(brep.native_brep).Shape())


@plugin(category="brep-operations", requires=["OCP"])
def brep_to_tessellation(brep, *, linear_deflection, angular_deflection):
    from math import radians

    from compas.geometry import Tessellation
    from OCP.BRep import BRep_Tool
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRepTools import BRepTools
    from OCP.GCPnts import GCPnts_TangentialDeflection
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopAbs import TopAbs_REVERSED
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS

    native = brep.native_brep
    # Remove triangulations of earlier calls, which OCC would otherwise reuse at their resolution.
    BRepTools.Clean_s(native)
    BRepMesh_IncrementalMesh(native, linear_deflection, False, radians(angular_deflection), True).Perform()
    vertices = []
    triangles = []
    for shape in _subshapes(native, TopAbs_FACE):
        face = TopoDS.Face(shape)
        location = TopLoc_Location()
        triangulation = BRep_Tool.Triangulation_s(face, location)
        if triangulation is None:
            continue
        transformation = location.Transformation()
        offset = len(vertices)
        for index in range(1, triangulation.NbNodes() + 1):
            point = triangulation.Node(index).Transformed(transformation)
            vertices.append([point.X(), point.Y(), point.Z()])
        reversed_face = face.Orientation() == TopAbs_REVERSED
        for index in range(1, triangulation.NbTriangles() + 1):
            a, b, c = triangulation.Triangle(index).Get()
            triangles.append([offset + a - 1, offset + c - 1, offset + b - 1] if reversed_face else [offset + a - 1, offset + b - 1, offset + c - 1])
    polylines = []
    for shape in _subshapes(native, TopAbs_EDGE):
        edge = TopoDS.Edge(shape)
        if BRep_Tool.Degenerated_s(edge):
            continue
        sampler = GCPnts_TangentialDeflection(BRepAdaptor_Curve(edge), radians(angular_deflection), linear_deflection)
        polylines.append([[sampler.Value(index).X(), sampler.Value(index).Y(), sampler.Value(index).Z()] for index in range(1, sampler.NbPoints() + 1)])
    return Tessellation(vertices=vertices, triangles=triangles, polylines=polylines)


@plugin(category="brep-operations", requires=["OCP"])
def brep_transform(brep, transformation):
    adapter = _adapter(brep)
    adapter.transform(transformation)
    brep._native_brep = adapter.native_brep


@plugin(category="brep-queries", requires=["OCP"])
def brep_area(brep):
    return _adapter(brep).area


@plugin(category="brep-queries", requires=["OCP"])
def brep_volume(brep):
    return _adapter(brep).volume


@plugin(category="brep-queries", requires=["OCP"])
def brep_centroid(brep):
    return _adapter(brep).centroid


@plugin(category="brep-operations", requires=["OCP"])
def from_boolean_union(brep_a, brep_b):
    from compas_brep import Brep as BackendBrep

    return _wrap(BackendBrep.from_boolean_union(_operand(brep_a), _operand(brep_b)))


@plugin(category="brep-operations", requires=["OCP"])
def from_boolean_difference(brep_a, brep_b):
    from compas_brep import Brep as BackendBrep

    return _wrap(BackendBrep.from_boolean_difference(_operand(brep_a), _operand(brep_b)))


@plugin(category="brep-operations", requires=["OCP"])
def from_boolean_intersection(brep_a, brep_b):
    from compas_brep import Brep as BackendBrep

    return _wrap(BackendBrep.from_boolean_intersection(_operand(brep_a), _operand(brep_b)))


@plugin(category="brep-operations", requires=["OCP"])
def brep_contains(brep, object):
    return _adapter(brep).contains(object)


@plugin(category="brep-operations", requires=["OCP"])
def brep_split(brep, cutter):
    return [_wrap(part) for part in _adapter(brep).split(_adapter(cutter))]


@plugin(category="brep-operations", requires=["OCP"])
def brep_trimmed(brep, plane):
    from OCP.TopAbs import TopAbs_COMPOUND
    from OCP.TopoDS import TopoDS_Iterator

    native = _adapter(brep).trimmed(plane).native_brep
    # The trim keeps its parts in a compound: a single part, such as the half of a solid, is returned as itself.
    if native.ShapeType() == TopAbs_COMPOUND:
        parts = []
        iterator = TopoDS_Iterator(native)
        while iterator.More():
            parts.append(iterator.Value())
            iterator.Next()
        if len(parts) == 1:
            native = parts[0]
    return Brep(native)


@plugin(category="brep-operations", requires=["OCP"])
def brep_slice(brep, plane):
    from compas.geometry import Plane
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    from OCP.gp import gp_Dir
    from OCP.gp import gp_Pln
    from OCP.gp import gp_Pnt

    plane = Plane.from_frame(plane) if hasattr(plane, "zaxis") else plane
    face = BRepBuilderAPI_MakeFace(gp_Pln(gp_Pnt(*plane.point), gp_Dir(*plane.normal))).Face()
    section = BRepAlgoAPI_Section(brep.native_brep, face)
    section.Build()
    return Brep(section.Shape()) if section.IsDone() else None


@plugin(category="brep-operations", requires=["OCP"])
def brep_overlap(brep_a, brep_b, linear_deflection=None, angular_deflection=None, tolerance=0.0, relative=False):
    # OCP does not bind the overlap maps of BRepExtrema_ShapeProximity, so the faces are compared by
    # their exact distance instead of their tessellations, and the deflection arguments are not needed.
    # As with ShapeProximity, faces that meet along an edge overlap.
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.Precision import Precision

    tolerance = max(tolerance, Precision.Confusion_s())

    def boxed(brep):
        result = []
        for face in _adapter(brep).faces:
            box = Bnd_Box()
            BRepBndLib.Add_s(face.native_face, box)
            box.Enlarge(tolerance)
            result.append((face, box))
        return result

    faces_a = boxed(brep_a)
    faces_b = boxed(brep_b)
    overlap_a = []
    overlap_b = []
    for face_a, box_a in faces_a:
        for face_b, box_b in faces_b:
            if box_a.IsOut(box_b):
                continue
            if BRepExtrema_DistShapeShape(face_a.native_face, face_b.native_face).Value() <= tolerance:
                if face_a not in overlap_a:
                    overlap_a.append(face_a)
                if face_b not in overlap_b:
                    overlap_b.append(face_b)
    return overlap_a, [face for face, _ in faces_b if face in overlap_b]


@plugin(category="brep-operations", requires=["OCP"])
def brep_distance(brep_a, brep_b):
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape

    query = BRepExtrema_DistShapeShape(brep_a.native_brep, brep_b.native_brep)
    if not query.IsDone():
        raise RuntimeError("OCC failed to compute the distance between the Breps.")
    return query.Value()


@plugin(category="brep-operations", requires=["OCP"])
def brep_cap_planar_holes(brep, tolerance=None):
    if tolerance is not None:
        raise NotImplementedError("The provider does not expose capping tolerance")
    adapter = _adapter(brep)
    adapter.cap_planar_holes()
    return _wrap(adapter)


@plugin(category="brep-operations", requires=["OCP"])
def brep_flip(brep):
    adapter = _adapter(brep)
    adapter.flip()
    return _wrap(adapter)


@plugin(category="brep-operations", requires=["OCP"])
def brep_fix(brep):
    adapter = _adapter(brep)
    adapter.fix()
    return _wrap(adapter)


@plugin(category="brep-operations", requires=["OCP"])
def brep_heal(brep):
    adapter = _adapter(brep)
    adapter.heal()
    return _wrap(adapter)


@plugin(category="brep-operations", requires=["OCP"])
def brep_sew(brep):
    adapter = _adapter(brep)
    adapter.sew()
    return _wrap(adapter)


@plugin(category="brep-operations", requires=["OCP"])
def brep_make_solid(brep):
    adapter = _adapter(brep)
    adapter.make_solid()
    return _wrap(adapter)


@plugin(category="brep-io", requires=["OCP"])
def from_step(filename):
    from compas_brep import Brep as BackendBrep

    return _wrap(BackendBrep.from_step(filename))


@plugin(category="brep-io", requires=["OCP"])
def from_iges(filename):
    from compas_brep import Brep as BackendBrep

    return _wrap(BackendBrep.from_iges(filename))


@plugin(category="brep-io", requires=["OCP"])
def brep_to_step(brep, filepath, **kwargs):
    _adapter(brep).to_step(str(filepath), **kwargs)
    return True


@plugin(category="brep-io", requires=["OCP"])
def brep_to_iges(brep, filepath, **kwargs):
    _adapter(brep).to_iges(str(filepath), **kwargs)
    return True


@plugin(category="brep-io", requires=["OCP"])
def brep_to_stl(brep, filepath, **kwargs):
    _adapter(brep).to_stl(str(filepath), **kwargs)
    return True
