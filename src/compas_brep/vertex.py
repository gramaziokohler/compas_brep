from __future__ import annotations

from compas.geometry import BrepVertex as CoreBrepVertex
from compas.geometry import Point


class BrepVertex(CoreBrepVertex):
    """Pure Python implementation of a Brep vertex."""

    def __init__(self, point: Point) -> None:
        super().__init__()
        self._point = Point(*point)

    @property
    def point(self) -> Point:
        return self._point

    @property
    def native_vertex(self) -> BrepVertex:
        return self

    def __repr__(self) -> str:
        return f"BrepVertex({self._point})"
