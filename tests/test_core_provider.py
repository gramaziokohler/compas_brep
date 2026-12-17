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


@pytest.mark.skipif(not hasattr(Brep, "distance_to_brep"), reason="Requires compas>3.0.0")
def test_core_from_polygon_with_holes():
    from compas.geometry import Polygon

    boundary = Polygon([[0, 0, 0], [4, 0, 0], [4, 4, 0], [0, 4, 0]])
    holes = [
        Polygon([[1, 1, 0], [2, 1, 0], [2, 2, 0], [1, 2, 0]]),
        Polygon([[3, 3, 0], [2.5, 3, 0], [2.5, 3.5, 0], [3, 3.5, 0]]),
    ]
    brep = Brep.from_polygon(boundary, holes=holes)
    assert type(brep) is Brep
    assert brep.is_valid
    assert len(brep.faces) == 1
    assert len(brep.faces[0].loops) == 3
    assert brep.area == pytest.approx(16 - 1 - 0.25)
    assert Brep.from_polygon(boundary).area == pytest.approx(16)


@pytest.mark.skipif(not hasattr(Brep, "distance_to_brep"), reason="Requires compas>3.0.0")
@pytest.mark.parametrize(("offset", "distance"), [(1, 0), (0.5, 0), (3, 2)])
def test_core_distance_to_brep(offset, distance):
    first = Brep.from_box(Box(1))
    second = Brep.from_box(Box(1, frame=Frame([offset, 0, 0], [1, 0, 0], [0, 1, 0])))
    assert first.distance_to_brep(second) == pytest.approx(distance)


@pytest.mark.skipif(not hasattr(Brep, "distance_to_brep"), reason="Requires compas>3.0.0")
def test_core_distance_to_brep_is_zero_for_containment():
    assert Brep.from_box(Box(3)).distance_to_brep(Brep.from_box(Box(1))) == pytest.approx(0)


def test_core_overlap_returns_touching_faces():
    first = Brep.from_box(Box(1))
    second = Brep.from_box(Box(1, frame=Frame([1, 0, 0], [1, 0, 0], [0, 1, 0])))
    faces_a, faces_b = first.overlap(second, tolerance=1e-6)
    # The touching faces, and the faces that meet them along an edge.
    assert len(faces_a) == len(faces_b) == 5
    assert sorted(face.area for face in faces_a) == pytest.approx([1] * 5)
    assert sum(face.centroid.x == pytest.approx(0.5) for face in faces_a) == 1
    assert sum(face.centroid.x == pytest.approx(0.5) for face in faces_b) == 1
    assert all(face in first.faces for face in faces_a)


def test_core_overlap_without_contact_is_empty():
    first = Brep.from_box(Box(1))
    second = Brep.from_box(Box(1, frame=Frame([3, 0, 0], [1, 0, 0], [0, 1, 0])))
    assert first.overlap(second) == ([], [])


@pytest.mark.parametrize("cut", ["plane", "frame"])
def test_core_slice_returns_section_edges(cut):
    from compas.geometry import Plane

    frame = Frame([0, 0, 0.25], [1, 0, 0], [0, 1, 0])
    section = Brep.from_box(Box(1)).slice(Plane.from_frame(frame) if cut == "plane" else frame)
    assert type(section) is Brep
    assert len(section.edges) == 4
    assert sum(edge.length for edge in section.edges) == pytest.approx(4)
    assert len(section.points) == 4
    assert all(point.z == pytest.approx(0.25) for point in section.points)


def test_core_trimmed_solid_is_a_solid():
    from compas.geometry import Plane

    trimmed = Brep.from_box(Box(1)).trimmed(Plane([0, 0, 0], [0, 0, 1]))
    assert trimmed.is_solid
    assert trimmed.volume == pytest.approx(0.5)
