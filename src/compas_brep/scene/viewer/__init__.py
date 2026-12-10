"""Display the geometry of compas_brep in the `"Viewer"` scene context."""

from compas.geometry import ConicalSurface
from compas.geometry import CylindricalSurface
from compas.geometry import SphericalSurface
from compas.geometry import ToroidalSurface
from compas.plugins import plugin

from compas_brep.brep import Brep
from compas_brep.curves import NurbsCurve
from compas_brep.scene import BrepGeometryObject
from compas_brep.scene import helper_type
from compas_brep.surfaces import NurbsSurface

from .brepobject import BrepObject
from .curveobject import NurbsCurveObject
from .surfaceobject import AnalyticSurfaceObject
from .surfaceobject import NurbsSurfaceObject

HELPER_TYPES = {
    Brep: BrepObject,
    NurbsCurve: NurbsCurveObject,
    NurbsSurface: NurbsSurfaceObject,
}


def draw(scene, sceneobject, runtime):
    """Prepare the transient Viewer render state of a scene object."""
    from compas_viewer.scene import ViewerScene

    viewer_scene = getattr(runtime, "scene", runtime)
    if not isinstance(viewer_scene, ViewerScene):
        raise TypeError("Viewer draw operations require a Viewer or ViewerScene runtime.")
    render_type = helper_type(HELPER_TYPES, sceneobject.item)
    viewer_scene.render_objects[sceneobject.guid] = render_type(sceneobject=sceneobject, runtime=runtime)
    return []


def register_scene_operations() -> None:
    """Register the draw and clear operations of `BrepGeometryObject` for the Viewer."""
    from compas.scene import register_scene_operation
    from compas_viewer.scene.runtime import clear

    register_scene_operation("Viewer", BrepGeometryObject, "draw", draw)
    register_scene_operation("Viewer", BrepGeometryObject, "clear", clear)


@plugin(category="factories", requires=["compas_viewer"])
def register_scene_objects():
    """Register the helpers as `"Viewer"` scene objects on COMPAS 2, which loads this module through `__all_plugins__`."""
    from compas.scene import register

    for item_type, sceneobject_type in HELPER_TYPES.items():
        register(item_type, sceneobject_type, context="Viewer")
    # The COMPAS 2 Viewer does not display analytic surfaces itself; the COMPAS 3 one does.
    for item_type in (CylindricalSurface, SphericalSurface, ToroidalSurface, ConicalSurface):
        register(item_type, AnalyticSurfaceObject, context="Viewer")
