"""Entry point registering the scene support of compas_brep."""

from compas.plugins import plugin


@plugin(category="factories", pluggable_name="register_scene_objects")
def register_scene_objects() -> None:
    """Register the stable scene-object type of the compas_brep geometry."""
    from compas_brep.scene import register_scene_objects as register

    register()


@plugin(category="factories", pluggable_name="register_scene_operations", requires=["Rhino", "compas_rhino"])
def register_rhino_operations() -> None:
    """Register the Rhino operations when Rhino and compas_rhino are available."""
    from compas_brep.scene.rhino import register_scene_operations as register

    register()


@plugin(category="factories", pluggable_name="register_scene_operations", requires=["Rhino", "compas_ghpython"])
def register_grasshopper_operations() -> None:
    """Register the Grasshopper operations when Rhino and compas_ghpython are available."""
    from compas_brep.scene.ghpython import register_scene_operations as register

    register()


@plugin(category="factories", pluggable_name="register_scene_operations", requires=["compas_viewer"])
def register_viewer_operations() -> None:
    """Register the Viewer operations when compas_viewer is available."""
    from compas_brep.scene.viewer import register_scene_operations as register

    register()
