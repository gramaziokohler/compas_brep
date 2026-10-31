"""Integration through public COMPAS dispatch, without manual registration."""

import pytest
from compas.data import json_dumps
from compas.data import json_loads
from compas.geometry import Box
from compas.geometry import Brep
from compas.geometry import Frame
from compas.geometry import Translation

pytestmark = pytest.mark.occ


def test_core_brep_provider_roundtrip_and_transform():
    brep = Brep.from_box(Box(1))
    assert type(brep) is Brep
    assert brep.volume == pytest.approx(1)
    assert brep.is_closed
    assert len(brep.vertices) == 8
    assert len(brep.faces) == 6
    copy = json_loads(json_dumps(brep))
    copy.transform(Translation.from_vector([3, 0, 0]))
    assert list(copy.centroid) == pytest.approx([3, 0, 0])
    assert list(brep.centroid) == pytest.approx([0, 0, 0])
    mesh, edges = copy.to_tesselation()
    assert mesh.number_of_faces() > 0
    assert edges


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
