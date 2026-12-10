"""Draw the geometry of compas_brep in the `"Grasshopper"` scene context.

Unlike the Rhino helpers, which bake geometry into the Rhino document,
these helpers return Rhino.Geometry instances so they can be passed along
as Grasshopper output data.
"""

from compas.plugins import plugin

from compas_brep.brep import Brep
from compas_brep.curves import NurbsCurve
from compas_brep.scene import BrepGeometryObject
from compas_brep.scene import helper_type
from compas_brep.surfaces import NurbsSurface

from .brepobject import BrepObject
from .curveobject import NurbsCurveObject
from .surfaceobject import NurbsSurfaceObject

HELPER_TYPES = {
    Brep: BrepObject,
    NurbsCurve: NurbsCurveObject,
    NurbsSurface: NurbsSurfaceObject,
}


def draw(scene, sceneobject, runtime):
    """Convert the geometry of a scene object to Rhino geometry for Grasshopper."""
    return helper_type(HELPER_TYPES, sceneobject.item)(sceneobject).draw()


def register_scene_operations() -> None:
    """Register the draw and clear operations of `BrepGeometryObject` for Grasshopper."""
    from compas.scene import register_scene_operation
    from compas_ghpython.scene import clear  # type: ignore

    register_scene_operation("Grasshopper", BrepGeometryObject, "draw", draw)
    register_scene_operation("Grasshopper", BrepGeometryObject, "clear", clear)


@plugin(category="factories", requires=["Rhino"])
def register_scene_objects():
    """Register the helpers as `"Grasshopper"` scene objects on COMPAS 2, which loads this module through `__all_plugins__`."""
    from compas.scene import register

    for item_type, sceneobject_type in HELPER_TYPES.items():
        register(item_type, sceneobject_type, context="Grasshopper")
