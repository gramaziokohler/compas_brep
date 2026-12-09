"""Tests for cylinder surface extraction, codec, and round-trip (issue 02)."""

import json
import math

import pytest
from compas.geometry import Cylinder
from compas.geometry import CylindricalSurface
from compas.geometry import Frame
from compas.tolerance import TOL

from compas_brep import Brep

pytestmark = pytest.mark.occ

RADIUS = 0.5
HEIGHT = 2.0


@pytest.fixture
def cylinder_brep():
    return Brep.from_cylinder(Cylinder(RADIUS, HEIGHT))


@pytest.fixture
def cylinder_face(cylinder_brep):
    return next(f for f in cylinder_brep.faces if isinstance(f.surface, CylindricalSurface))


# =============================================================================
# 1. CylindricalSurface extraction
# =============================================================================


def test_cylindrical_surface_extraction_cylinder_face_returns_cylindrical_surface(cylinder_face):
    assert isinstance(cylinder_face.surface, CylindricalSurface)


def test_cylindrical_surface_extraction_cylinder_radius_correct(cylinder_face):
    assert abs(cylinder_face.surface.radius - RADIUS) <= TOL.absolute


def test_cylindrical_surface_extraction_cylinder_frame_is_frame(cylinder_face):
    assert isinstance(cylinder_face.surface.frame, Frame)


def test_cylindrical_surface_extraction_cylinder_frame_origin_near_center(cylinder_face):
    origin = cylinder_face.surface.frame.point
    assert abs(origin.x) < TOL.absolute
    assert abs(origin.y) < TOL.absolute


def test_cylindrical_surface_extraction_cylinder_point_at_geometric_accuracy(cylinder_face):
    """COMPAS point_at agrees with OCC adaptor at equivalent parameters."""
    from OCP.BRepAdaptor import BRepAdaptor_Surface

    occ_face = cylinder_face.native_face
    adaptor = BRepAdaptor_Surface(occ_face)
    surface = cylinder_face.surface

    # Sample 4 points at known OCC angles/heights and compare with COMPAS
    # OCC: u ∈ [0, 2π] (angle), v ∈ [0, height]
    # COMPAS: u ∈ [0, 1] (u_compas * 2π = angle), v = actual z
    test_params = [
        (0.0, 0.0),
        (math.pi / 2, 0.5),
        (math.pi, 1.0),
        (3 * math.pi / 2, 1.5),
    ]
    for u_occ, v_occ in test_params:
        occ_pt = adaptor.Value(u_occ, v_occ)
        compas_pt = surface.point_at(u_occ / (2 * math.pi), v_occ)
        dx = occ_pt.X() - compas_pt.x
        dy = occ_pt.Y() - compas_pt.y
        dz = occ_pt.Z() - compas_pt.z
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)
        assert dist <= 1e-6, f"OCC vs COMPAS mismatch at u={u_occ:.3f}, v={v_occ:.3f}: dist={dist}"


# =============================================================================
# 2. BrepFace API: surface_type, is_cylinder, __repr__
# =============================================================================


def test_brep_face_cylinder_api_surface_type_cylinder(cylinder_face):
    assert cylinder_face.surface_type == "cylinder"


def test_brep_face_cylinder_api_is_cylinder_true(cylinder_face):
    assert cylinder_face.is_cylinder is True


def test_brep_face_cylinder_api_is_nurbs_false_for_cylinder(cylinder_face):
    assert cylinder_face.is_nurbs is False


def test_brep_face_cylinder_api_is_planar_false_for_cylinder(cylinder_face):
    assert cylinder_face.is_planar is False


def test_brep_face_cylinder_api_repr_reports_cylinder(cylinder_face):
    assert "cylinder" in repr(cylinder_face)


def test_brep_face_cylinder_api_planar_face_surface_type(cylinder_brep):
    planar_face = next(f for f in cylinder_brep.faces if f.is_planar)
    assert planar_face.surface_type == "plane"
    assert planar_face.is_cylinder is False


# =============================================================================
# 3. JSON round-trip
# =============================================================================


def test_cylinder_round_trip_round_trip_preserves_cylinder_type(cylinder_brep):
    data = cylinder_brep.__data__
    surface_types = [f["surface"]["type"] for f in data["faces"]]
    assert "cylinder" in surface_types


def test_cylinder_round_trip_round_trip_face_count(cylinder_brep):
    data = cylinder_brep.__data__
    restored = Brep.__from_data__(data)
    assert len(restored.faces) == len(cylinder_brep.faces)


def test_cylinder_round_trip_round_trip_volume(cylinder_brep):
    data = cylinder_brep.__data__
    restored = Brep.__from_data__(data)
    expected = math.pi * RADIUS**2 * HEIGHT
    assert abs(restored.volume - expected) < 0.01


def test_cylinder_round_trip_json_round_trip(cylinder_brep):
    data = cylinder_brep.__data__
    restored = Brep.__from_data__(json.loads(json.dumps(data)))
    assert len(restored.faces) == len(cylinder_brep.faces)
    expected = math.pi * RADIUS**2 * HEIGHT
    assert abs(restored.volume - expected) < 0.01


def test_cylinder_round_trip_restored_face_is_cylindrical_surface(cylinder_brep):
    data = cylinder_brep.__data__
    restored = Brep.__from_data__(data)
    cyl_faces = [f for f in restored.faces if isinstance(f.surface, CylindricalSurface)]
    assert len(cyl_faces) >= 1


def test_cylinder_round_trip_restored_viewmesh_non_empty(cylinder_brep):
    data = cylinder_brep.__data__
    restored = Brep.__from_data__(data)
    mesh = restored.to_viewmesh()
    assert mesh.number_of_vertices() > 0
    assert mesh.number_of_faces() > 0


# =============================================================================
# 4. Analytic surface tessellation (no viewer required)
# =============================================================================


def test_analytic_surface_tessellation_tessellate_cylindrical_surface(cylinder_face):
    """CylindricalSurface tessellates to a non-empty mesh via space_u/space_v/point_at."""
    from compas.datastructures import Mesh

    surface = cylinder_face.surface
    u_params = list(surface.space_u(16))
    v_params = list(surface.space_v(8))

    vertices = []
    for u in u_params:
        for v in v_params:
            p = surface.point_at(u, v)
            vertices.append([p.x, p.y, p.z])

    faces = []
    nv = len(v_params)
    for i in range(len(u_params) - 1):
        for j in range(len(v_params) - 1):
            v0 = i * nv + j
            v1 = i * nv + (j + 1)
            v2 = (i + 1) * nv + (j + 1)
            v3 = (i + 1) * nv + j
            faces.append([v0, v1, v2])
            faces.append([v0, v2, v3])

    mesh = Mesh.from_vertices_and_faces(vertices, faces)
    assert mesh.number_of_vertices() > 0
    assert mesh.number_of_faces() > 0


def test_analytic_surface_tessellation_tessellate_parametric_surface_helper(cylinder_face):
    """The shared tessellation helper produces a non-empty mesh for CylindricalSurface."""
    pytest.importorskip("compas_viewer", exc_type=ImportError)  # COMPAS 2 only; no released compas_viewer imports on COMPAS 3
    from compas_brep.scene.viewer.surfaceobject import _tessellate_parametric_surface

    mesh, boundaries = _tessellate_parametric_surface(cylinder_face.surface, 16, 8)
    assert mesh.number_of_vertices() > 0
    assert mesh.number_of_faces() > 0
    assert len(boundaries) == 4
