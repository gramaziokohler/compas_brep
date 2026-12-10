"""Draw the geometry of compas_brep in the `"Rhino"` scene context."""

from compas.scene import register_scene_operation
from compas_rhino.scene import clear  # type: ignore

from compas_brep.brep import Brep
from compas_brep.curves import NurbsCurve
from compas_brep.scene import BrepGeometryObject
from compas_brep.scene import helper_type
from compas_brep.surfaces import NurbsSurface

from .brepobject import RhinoBrepObject
from .curveobject import RhinoNurbsCurveObject
from .surfaceobject import RhinoNurbsSurfaceObject

HELPER_TYPES = {
    Brep: RhinoBrepObject,
    NurbsCurve: RhinoNurbsCurveObject,
    NurbsSurface: RhinoNurbsSurfaceObject,
}


def draw(scene, sceneobject, runtime):
    """Bake the geometry of a scene object into the active Rhino document."""
    return helper_type(HELPER_TYPES, sceneobject.item)(sceneobject).draw()


def register_scene_operations() -> None:
    """Register the draw and clear operations of `BrepGeometryObject` for Rhino."""
    register_scene_operation("Rhino", BrepGeometryObject, "draw", draw)
    register_scene_operation("Rhino", BrepGeometryObject, "clear", clear)
