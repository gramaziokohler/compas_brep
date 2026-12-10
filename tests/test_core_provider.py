"""Integration through public COMPAS dispatch, without manual registration."""

import pytest
from compas.data import json_dumps
from compas.data import json_loads
from compas.geometry import Box
from compas.geometry import Brep
from compas.geometry import Frame
from compas.geometry import Translation
from compas.geometry import brep_json_context

pytestmark = pytest.mark.occ


def test_core_brep_provider_roundtrip_and_transform():
    brep = Brep.from_box(Box(1))
    assert type(brep) is Brep
    assert brep.volume == pytest.approx(1)
    assert brep.is_closed
    assert len(brep.vertices) == 8
    assert len(brep.faces) == 6
    with brep_json_context(backend="ocp", units="mm"):
        copy = json_loads(json_dumps(brep))
    copy.transform(Translation.from_vector([3, 0, 0]))
    assert list(copy.centroid) == pytest.approx([3, 0, 0])
    assert list(brep.centroid) == pytest.approx([0, 0, 0])
    tessellation = copy.to_tessellation()
    assert tessellation.number_of_triangles >= 12
    assert len(tessellation.polylines) == 12


def test_core_brep_boolean_returns_core_object():
    first = Brep.from_box(Box(1))
    second = Brep.from_box(Box(1, frame=Frame([0.5, 0, 0], [1, 0, 0], [0, 1, 0])))
    result = first + second
    assert type(result) is Brep
    assert result.volume == pytest.approx(1.5)
    assert result.is_valid


@pytest.mark.parametrize("method", ["fix", "heal", "sew", "make_solid", "cap_planar_holes"])
def test_core_mutating_operations_replace_native_payload(method):
    brep = Brep.from_box(Box(1))
    if method == "make_solid":
        brep = brep.shells[0]
    getattr(brep, method)()
    assert brep.is_valid
    assert abs(brep.volume) == pytest.approx(1)


def test_core_compound_preserves_disconnected_solids():
    first = Brep.from_box(Box(1))
    second = Brep.from_box(Box(1, frame=Frame([3, 0, 0], [1, 0, 0], [0, 1, 0])))
    compound = Brep.from_breps([first, second])
    assert compound.volume == pytest.approx(2)
    assert len(compound.solids) == 2
    assert compound.is_closed
    with brep_json_context(backend="ocp", units="mm"):
        assert json_loads(json_dumps(compound)).volume == pytest.approx(2)


def test_core_boolean_list_operands():
    first = Brep.from_box(Box(1))
    second = Brep.from_box(Box(1, frame=Frame([0.5, 0, 0], [1, 0, 0], [0, 1, 0])))
    result = Brep.from_boolean_difference([first], [second])
    assert result.volume == pytest.approx(0.5)
    assert result.is_solid


@pytest.mark.parametrize("kind", ["box", "sphere", "cylinder", "cone", "torus"])
def test_core_primitive_serialization(kind):
    import compas.geometry as g

    shape = {"box": g.Box(1), "sphere": g.Sphere(1), "cylinder": g.Cylinder(1, 2), "cone": g.Cone(1, 2), "torus": g.Torus(2, 1)}[kind]
    brep = getattr(Brep, "from_" + kind)(shape)
    with brep_json_context(backend="ocp", units="mm"):
        restored = json_loads(json_dumps(brep))
    assert type(restored) is Brep
    assert restored.is_valid
    assert restored.volume == pytest.approx(brep.volume)


def test_core_topology_types_and_shared_vertex_identity():
    from compas.geometry import BrepEdge
    from compas.geometry import BrepFace
    from compas.geometry import BrepLoop
    from compas.geometry import BrepTrim
    from compas.geometry import BrepVertex

    brep = Brep.from_box(Box(1))
    assert all(isinstance(vertex, BrepVertex) for vertex in brep.vertices)
    assert all(isinstance(edge, BrepEdge) for edge in brep.edges)
    assert all(isinstance(face, BrepFace) for face in brep.faces)
    assert all(isinstance(loop, BrepLoop) for loop in brep.loops)
    assert all(isinstance(trim, BrepTrim) for trim in brep.trims)
    vertex = brep.vertices[0]
    assert len(brep.vertex_edges(vertex)) == 3
    assert len(brep.vertex_neighbors(vertex)) == 3
    assert len(brep.vertex_faces(vertex)) == 3


def test_core_classification_queries():
    from compas.geometry import BrepOrientation
    from compas.geometry import BrepType

    box = Brep.from_box(Box(2))
    assert box.type == BrepType.SOLID
    assert box.orientation == BrepOrientation.FORWARD
    assert box.is_valid and box.is_closed and box.is_solid
    assert not (box.is_shell or box.is_surface or box.is_compound or box.is_compoundsolid or box.is_infinite)
    with pytest.raises(NotImplementedError):
        box.is_convex
    compound = Brep.from_breps([box, Brep.from_box(Box(1, frame=Frame([5, 0, 0], [1, 0, 0], [0, 1, 0])))])
    assert compound.type == BrepType.COMPOUND and compound.is_compound
    assert len(compound.shells) == 2


def test_core_bounding_boxes():
    brep = Brep.from_box(Box(2, 4, 6, frame=Frame([1, 2, 3], [1, 0, 0], [0, 1, 0])))
    aabb = brep.aabb
    assert [aabb.xsize, aabb.ysize, aabb.zsize] == pytest.approx([2, 4, 6], abs=1e-6)
    assert list(aabb.frame.point) == pytest.approx([1, 2, 3], abs=1e-6)
    obb = brep.obb
    assert sorted([obb.xsize, obb.ysize, obb.zsize]) == pytest.approx([2, 4, 6], abs=1e-6)
    assert list(obb.frame.point) == pytest.approx([1, 2, 3], abs=1e-6)


def test_core_copy_is_independent():
    brep = Brep.from_box(Box(1))
    copy = brep.copy()
    copy.transform(Translation.from_vector([5, 0, 0]))
    assert list(brep.centroid) == pytest.approx([0, 0, 0])
    assert list(copy.centroid) == pytest.approx([5, 0, 0])


def test_core_tessellation_resolution_uses_degrees():
    from compas.geometry import Sphere

    sphere = Brep.from_sphere(Sphere(1))
    coarse = sphere.to_tessellation(linear_deflection=0.1, angular_deflection=30)
    fine = sphere.to_tessellation(linear_deflection=0.001, angular_deflection=5)
    assert fine.number_of_triangles > coarse.number_of_triangles
    assert coarse.number_of_triangles == sphere.to_tessellation(linear_deflection=0.1, angular_deflection=30).number_of_triangles


def test_core_plugins_match_core_extension_points():
    import ast
    from pathlib import Path

    import compas

    import compas_brep._core_occ as provider

    def declared(root, decorator):
        names = set()
        for path in Path(root).rglob("*.py"):
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node, ast.FunctionDef):
                    for item in node.decorator_list:
                        if isinstance(item, ast.Call) and getattr(item.func, "id", None) == decorator:
                            keywords = {k.arg: k.value.value for k in item.keywords if isinstance(k.value, ast.Constant)}
                            names.add((keywords.get("category"), keywords.get("pluggable_name") or node.name))
        return names

    plugins = declared(Path(provider.__file__).parent / "_core_occ.py", "plugin")
    assert plugins - declared(compas.HERE, "pluggable") == set()
