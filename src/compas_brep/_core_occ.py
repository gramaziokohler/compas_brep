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


@plugin(category="brep-serialization", requires=["OCP"])
def brep_to_data(brep):
    return _adapter(brep).__data__


@plugin(category="brep-serialization", requires=["OCP"])
def brep_rebuild(brep, data):
    from compas_brep import Brep as BackendBrep

    brep._native_brep = BackendBrep.__from_data__(data).native_brep


@plugin(category="brep-queries", requires=["OCP"])
def brep_frame(brep):
    return _adapter(brep).frame


@plugin(category="brep-queries", requires=["OCP"])
def brep_topology(brep):
    from OCP.TopAbs import TopAbs_SHELL
    from OCP.TopAbs import TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer

    adapter = _adapter(brep)

    def components(kind):
        result = []
        explorer = TopExp_Explorer(brep.native_brep, kind)
        while explorer.More():
            result.append(Brep(explorer.Current()))
            explorer.Next()
        return result

    return dict(
        vertices=adapter.vertices,
        edges=adapter.edges,
        trims=adapter.trims,
        loops=adapter.loops,
        faces=adapter.faces,
        shells=components(TopAbs_SHELL),
        solids=components(TopAbs_SOLID),
    )


class _Classification(dict):
    def __missing__(self, key):
        raise NotImplementedError("OCP classification is not implemented: " + key)


@plugin(category="brep-queries", requires=["OCP"])
def brep_classification(brep):
    from OCP.BRep import BRep_Tool
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.TopAbs import TopAbs_COMPOUND
    from OCP.TopAbs import TopAbs_COMPSOLID
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopAbs import TopAbs_SHELL
    from OCP.TopAbs import TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer

    native = brep.native_brep
    kind = native.ShapeType()
    shells = []
    explorer = TopExp_Explorer(native, TopAbs_SHELL)
    while explorer.More():
        shells.append(explorer.Current())
        explorer.Next()
    closed = all(BRep_Tool.IsClosed_s(shell) for shell in shells) if shells else BRep_Tool.IsClosed_s(native)
    return _Classification(
        orientation=int(native.Orientation()),
        type=int(kind),
        is_valid=BRepCheck_Analyzer(native).IsValid(),
        is_closed=closed,
        is_solid=kind == TopAbs_SOLID,
        is_shell=kind == TopAbs_SHELL,
        is_surface=kind == TopAbs_FACE,
        is_compound=kind == TopAbs_COMPOUND,
        is_compoundsolid=kind == TopAbs_COMPSOLID,
        is_infinite=native.Infinite(),
    )


@plugin(category="brep-operations", requires=["OCP"])
def brep_tessellate(brep, linear_deflection=None, angular_deflection=None, **kwargs):
    if angular_deflection is not None:
        raise NotImplementedError("The provider does not expose angular deflection yet")
    return _adapter(brep).to_tesselation(0.1 if linear_deflection is None else linear_deflection, **kwargs)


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
    return _wrap(_adapter(brep).trimmed(plane))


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
