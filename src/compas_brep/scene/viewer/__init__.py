"""Display the geometry of compas_brep in the `"Viewer"` scene context."""

from compas.scene import register_scene_operation
from compas_viewer.scene import ViewerScene
from compas_viewer.scene.runtime import clear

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
    """Prepare the transient Viewer render state of a scene object."""
    viewer_scene = getattr(runtime, "scene", runtime)
    if not isinstance(viewer_scene, ViewerScene):
        raise TypeError("Viewer draw operations require a Viewer or ViewerScene runtime.")
    render_type = helper_type(HELPER_TYPES, sceneobject.item)
    viewer_scene.render_objects[sceneobject.guid] = render_type(sceneobject=sceneobject, runtime=runtime)
    return []


def register_scene_operations() -> None:
    """Register the draw and clear operations of `BrepGeometryObject` for the Viewer."""
    register_scene_operation("Viewer", BrepGeometryObject, "draw", draw)
    register_scene_operation("Viewer", BrepGeometryObject, "clear", clear)
