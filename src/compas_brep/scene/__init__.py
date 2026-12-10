"""Scene support for the geometry types of compas_brep.

COMPAS core draws scene objects through operations that visualisation
contexts register for stable scene-object types. The geometry types of
compas_brep use the stable `BrepGeometryObject`, and the subpackages
`rhino`, `ghpython`, and `viewer` register its operations for the
`"Rhino"`, `"Grasshopper"`, and `"Viewer"` contexts.

COMPAS 2 has no scene operations. There, each subpackage registers its
helpers as scene objects for their context through `__all_plugins__`,
which COMPAS 3 ignores.
"""

import compas
from compas.scene import GeometryObject

from compas_brep.brep import Brep
from compas_brep.curves import NurbsCurve
from compas_brep.surfaces import NurbsSurface

__all__ = ["BrepGeometryObject", "register_scene_objects"]

# On COMPAS 2 the helpers are scene objects themselves and take their geometry handling from GeometryObject.
GeometryObjectCompat = object if compas.__version__.startswith("3.") else GeometryObject


class BrepGeometryObject(GeometryObject):
    """Stable scene object for a compas_brep `Brep`, `NurbsCurve`, or `NurbsSurface`."""


def register_scene_objects() -> None:
    """Register `BrepGeometryObject` for the geometry types of compas_brep."""
    from compas.scene import register_sceneobject_type

    for item_type in (Brep, NurbsCurve, NurbsSurface):
        register_sceneobject_type(item_type, BrepGeometryObject)


def helper_type(helper_types: dict, item: object) -> type:
    """Return the helper type registered for the type of an item or its nearest base."""
    for item_type in type(item).__mro__:
        if item_type in helper_types:
            return helper_types[item_type]
    raise TypeError(f"No helper draws items of type {type(item).__name__}.")
