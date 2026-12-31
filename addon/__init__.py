"""Carve valleys and gullies into a landscape with simulated rain. The rain itself is a library written in Blood."""
import ctypes
import math
import os
import sys

import bpy
import numpy as np

DONE, TOO_SMALL, BAD_MESH = 0, 1, 2
LIBRARIES = {"darwin": "raincarve.dylib", "win32": "raincarve.dll"}
# Fewer points across than this and the valleys come out rough.
FINE_ENOUGH = 100

_library = None


class Problem(Exception):
    """Something the user can fix, in words to show them."""


def library():
    """The Blood library, loaded the first time it's needed."""
    global _library
    if _library is None:
        try:
            lib = ctypes.CDLL(os.path.join(os.path.dirname(__file__), LIBRARIES[sys.platform]))
        except (KeyError, OSError) as error:
            raise Problem(
                "Raincarve couldn't start on this computer. "
                "It needs a Mac with Apple silicon and macOS 15 or later, or a 64-bit Windows PC"
            ) from error
        lib.raincarve_carve.restype = ctypes.c_int32
        lib.raincarve_carve.argtypes = [
            ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t,
            ctypes.c_uint64, ctypes.c_uint64, ctypes.c_float, ctypes.c_float, ctypes.c_uint64,
        ]
        lib.blood_cdylib_last_trap.restype = ctypes.c_int32
        _library = lib
    return _library


def points_across(points):
    """About how many points the mesh has along its longest side."""
    long, short = sorted(np.ptp(points[:, :2], axis=0), reverse=True)
    return math.ceil(math.sqrt(len(points) * long / short) - 0.001) if short > 0 else 0


def carve(obj, rain, strength, detail):
    """Let rain fall on `obj`. Returns how many points it has across, and raises Problem if it can't be carved."""
    me = obj.data
    if not me.is_editable:
        raise Problem("This landscape comes from another file, so it can't be changed here")
    if me.shape_keys:
        raise Problem("This landscape has shape keys, which rain can't carve. Remove or apply them first")
    if not me.polygons:
        raise Problem("This mesh has no faces for the rain to fall on")

    points = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", points)
    points = points.reshape(-1, 3)
    me.calc_loop_triangles()
    corners = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
    me.loop_triangles.foreach_get("vertices", corners)
    corners = corners.astype(np.uint32)

    # Rain falls straight down in the scene, so carve the landscape the way it's turned and scaled there.
    turn = np.array(obj.matrix_world.to_3x3(), dtype=np.float64)
    if abs(np.linalg.det(turn)) < 1e-12:
        raise Problem("This landscape is scaled to nothing in one direction")
    placed = np.ascontiguousarray(points @ turn.T, dtype=np.float32)
    across = points_across(placed)
    start = placed[:, 2].copy()

    lib = library()
    code = lib.raincarve_carve(
        placed.ctypes.data, placed.size, corners.ctypes.data, corners.size, across, detail, rain, strength, 1
    )
    if lib.blood_cdylib_last_trap():
        raise Problem("Raincarve hit a bug, so nothing was changed")
    if code == BAD_MESH:
        raise Problem("This mesh is damaged. Try Mesh > Clean Up in Edit Mode")
    made_by_modifiers = len(obj.modifiers) > 0 and across < FINE_ENOUGH
    change = placed[:, 2] - start
    if code == TOO_SMALL or not change.any():
        if made_by_modifiers:
            raise Problem("This landscape's shape comes from its modifiers. Use Object > Convert > Mesh first")
        if code == TOO_SMALL:
            raise Problem("There's nothing to rain on: this mesh is standing on its edge, or is a very thin strip")
        raise Problem("Nothing changed. Rain needs slopes to run down, and this landscape is flat")

    points += np.outer(change, np.linalg.inv(turn)[:, 2]).astype(np.float32)
    me.vertices.foreach_set("co", points.ravel())
    me.update()
    return across


SLIDERS = {
    "rain": bpy.props.FloatProperty(
        name="Rain", description="How much rain falls. More rain carves deeper, longer valleys",
        default=3.0, min=0.1, max=5.0,
    ),
    "strength": bpy.props.FloatProperty(
        name="Strength", description="How much ground each raindrop can carry away",
        default=0.6, min=0.01, max=1.0, subtype="FACTOR",
    ),
    "detail": bpy.props.IntProperty(
        name="Detail", description="How fine the valleys are. Lower makes them broad and smooth. It can't go finer than the mesh",
        default=512, min=64, max=4096, soft_max=2048,
    ),
}


class RaincarveSettings(bpy.types.PropertyGroup):
    __annotations__ = dict(SLIDERS)


class RAINCARVE_OT_rain(bpy.types.Operator):
    """Carve valleys and gullies into the selected landscape"""
    bl_idname = "object.raincarve"
    bl_label = "Make It Rain"
    bl_options = {"REGISTER", "UNDO"}
    __annotations__ = dict(SLIDERS)

    @classmethod
    def poll(cls, context):
        obj = context.active_object
        return obj is not None and obj.type == "MESH" and obj.mode == "OBJECT"

    def execute(self, context):
        try:
            across = carve(context.active_object, self.rain, self.strength, self.detail)
        except Problem as problem:
            self.report({"ERROR"}, str(problem))
            return {"CANCELLED"}
        if across < FINE_ENOUGH:
            self.report({"WARNING"}, f"This landscape is only about {across} points across. Subdivide it for finer valleys")
        return {"FINISHED"}


class RAINCARVE_PT_panel(bpy.types.Panel):
    bl_label = "Raincarve"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Raincarve"

    def draw(self, context):
        layout = self.layout
        settings = context.scene.raincarve
        column = layout.column()
        for name in SLIDERS:
            column.prop(settings, name)
        row = layout.row()
        row.scale_y = 1.5
        button = row.operator(RAINCARVE_OT_rain.bl_idname, icon="MOD_FLUIDSIM")
        for name in SLIDERS:
            setattr(button, name, getattr(settings, name))
        if not RAINCARVE_OT_rain.poll(context):
            layout.label(text="Select a landscape in Object Mode", icon="INFO")


CLASSES = (RaincarveSettings, RAINCARVE_OT_rain, RAINCARVE_PT_panel)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.raincarve = bpy.props.PointerProperty(type=RaincarveSettings)


def unregister():
    del bpy.types.Scene.raincarve
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
