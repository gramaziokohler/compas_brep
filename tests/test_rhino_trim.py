"""Rhino-backend coverage of ``Brep.trimmed`` on faces with sharp corners.

Lofting or extruding a polyline gives one side face with the corners inside it. For such
a face, ``Rhino.Geometry.Brep.Trim`` can return the side it should discard, or nothing.
"""

import pytest
from compas.geometry import Plane
from compas.geometry import Point

from compas_brep import Brep
from compas_brep import NurbsCurve

pytestmark = pytest.mark.rhino

SQUARE = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
DIAMOND = [(1, 0), (0, 1), (-1, 0), (0, -1)]


def _open_loft(corners):
    closed = corners + corners[:1]
    return Brep.from_loft([NurbsCurve.from_points([Point(x, y, z) for x, y in closed], degree=1) for z in (-2, 2)])


def _assert_keeps_side_opposite_normal(brep, plane, volume):
    part = brep.trimmed(plane)
    assert part.is_solid
    assert max((vertex.point - plane.point).dot(plane.normal) for vertex in part.vertices) < 1e-6
    # Only the size: which way a capped solid faces is a separate matter (#37).
    assert abs(part.volume) == pytest.approx(volume)


@pytest.mark.parametrize("sign, volume", [(1, 5.0), (-1, 3.0)], ids=["below", "above"])
def test_trimmed_solid_keeps_the_side_opposite_the_normal(sign, volume):
    """Rhino's Trim returned the upper part for both plane directions."""
    prism = _open_loft(DIAMOND)
    prism.cap_planar_holes()
    _assert_keeps_side_opposite_normal(prism, Plane([0, 0, 0.5], [sign * 0.3, sign * 0.1, sign * 1.0]), volume)


@pytest.mark.parametrize("sign, volume", [(1, 10.0), (-1, 6.0)], ids=["below", "above"])
def test_trimmed_open_shell_keeps_the_side_opposite_the_normal(sign, volume):
    """Rhino's Trim returned nothing for the lower part."""
    _assert_keeps_side_opposite_normal(_open_loft(SQUARE), Plane([0, 0, 0.5], [0, 0, sign]), volume)


def test_trimmed_leaves_the_original_unchanged():
    shell = _open_loft(SQUARE)
    shell.trimmed(Plane([0, 0, 0.5], [0, 0, -1]))
    assert len(Brep.from_native(shell.native_brep).faces) == 1
