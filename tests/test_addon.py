"""Checks that run inside Blender, with the add-on installed. See test.sh."""
import sys, time, unittest
import bpy, numpy as np
from mathutils import Euler, Matrix


def heights(me):
    co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def landscape(side=96, size=10.0):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=side - 1, y_subdivisions=side - 1, size=size)
    obj = bpy.context.object
    co = heights(obj.data)
    x, y = co[:, 0] * 10 / size, co[:, 1] * 10 / size
    co[:, 2] = (np.sin(x * 0.9) * np.cos(y * 0.8) + 0.3 * np.sin(x * 2.3 + y * 1.7)) * size / 10
    obj.data.vertices.foreach_set("co", co.ravel())
    obj.data.update()
    return obj


def rain(**settings):
    return bpy.ops.object.raincarve(**settings)


class Rain(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.preferences.addon_enable(module="bl_ext.user_default.raincarve")

    def refused(self, words, **settings):
        with self.assertRaises(RuntimeError) as caught:
            rain(**settings)
        self.assertIn(words, str(caught.exception))

    def test_carves_downwards_and_not_sideways(self):
        obj = landscape()
        before = heights(obj.data)
        self.assertEqual(rain(), {"FINISHED"})
        after = heights(obj.data)
        self.assertTrue((before[:, :2] == after[:, :2]).all())
        self.assertGreater(np.abs(after[:, 2] - before[:, 2]).max(), 0.02)
        self.assertLessEqual(after[:, 2].max(), before[:, 2].max() + 0.001)
        self.assertGreaterEqual(after[:, 2].min(), before[:, 2].min() - 0.001)

    def test_same_settings_carve_the_same_shape(self):
        shapes = []
        for _ in range(2):
            obj = landscape()
            rain()
            shapes.append(heights(obj.data))
        self.assertTrue((shapes[0] == shapes[1]).all())

    # Rain is chaotic: a rounding error sends drops down other paths. Halves and doubles are exact, so they aren't affected.
    def test_a_scaled_landscape_carves_like_one_with_its_scale_applied(self):
        scaled = landscape()
        start = heights(scaled.data)
        scaled.location, scaled.scale = (300, -20, 5), (2.0, 2.0, 0.5)
        bpy.context.view_layer.update()
        rain()
        applied = landscape()
        applied.data.transform(Matrix.Diagonal((2.0, 2.0, 0.5, 1.0)))
        rain()
        self.assertFalse((heights(scaled.data) == start).all())
        self.assertLess(np.abs(heights(scaled.data) * (2.0, 2.0, 0.5) - heights(applied.data)).max(), 1e-5)

    def test_a_turned_landscape_only_moves_up_and_down_in_the_scene(self):
        obj = landscape()
        obj.rotation_euler, obj.scale = Euler((0.3, -0.2, 0.7)), (3.0, 3.0, 1.5)
        bpy.context.view_layer.update()
        turn = np.array(obj.matrix_world.to_3x3()).T
        before = heights(obj.data) @ turn
        rain()
        after = heights(obj.data) @ turn
        self.assertGreater(np.abs(after[:, 2] - before[:, 2]).max(), 0.1)
        self.assertLess(np.abs(after[:, :2] - before[:, :2]).max(), 1e-4)

    def test_keeps_the_base_of_a_solid_landscape(self):
        obj = landscape()
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.extrude_region_move(TRANSFORM_OT_translate={"value": (0, 0, -8)})
        bpy.ops.object.mode_set(mode="OBJECT")
        before = heights(obj.data)
        rain()
        after = heights(obj.data)
        base = before[:, 2] < -4
        self.assertGreater(base.sum(), 9000)
        self.assertTrue((before[base] == after[base]).all())
        self.assertFalse((before[~base] == after[~base]).all())

    def test_undo_brings_the_landscape_back(self):
        obj = landscape()
        name, before = obj.name, heights(obj.data)
        bpy.ops.ed.undo_push(message="before")
        rain()
        self.assertFalse((heights(bpy.data.objects[name].data) == before).all())
        bpy.ops.ed.undo_push(message="after")
        bpy.ops.ed.undo()
        self.assertTrue((heights(bpy.data.objects[name].data) == before).all())

    def test_more_strength_moves_more(self):
        moved = []
        for strength in (0.2, 1.0):
            obj = landscape()
            before = heights(obj.data)
            rain(strength=strength)
            moved.append(np.abs(heights(obj.data) - before).sum())
        self.assertGreater(moved[1], moved[0] * 1.5)

    def test_says_when_the_shape_comes_from_modifiers(self):
        bpy.ops.mesh.primitive_plane_add(size=10)
        bpy.context.object.modifiers.new("Subdivision", "SUBSURF")
        self.refused("modifiers")

    def test_says_when_there_are_shape_keys(self):
        obj = landscape(32)
        obj.shape_key_add(name="Basis")
        self.refused("shape keys")

    def test_says_when_the_landscape_is_flat(self):
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=40, y_subdivisions=40, size=10)
        self.refused("flat")

    def test_says_when_the_mesh_stands_on_its_edge(self):
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=40, y_subdivisions=40, size=10, rotation=(np.pi / 2, 0, 0))
        self.refused("on its edge")

    def test_says_when_the_mesh_is_empty(self):
        obj = bpy.data.objects.new("Empty mesh", bpy.data.meshes.new("Empty mesh"))
        bpy.context.scene.collection.objects.link(obj)
        bpy.context.view_layer.objects.active = obj
        self.refused("no faces")

    def test_only_offered_for_a_mesh_in_object_mode(self):
        landscape(16)
        self.assertTrue(bpy.ops.object.raincarve.poll())
        bpy.ops.object.mode_set(mode="EDIT")
        self.assertFalse(bpy.ops.object.raincarve.poll())
        bpy.ops.object.mode_set(mode="OBJECT")
        bpy.ops.object.light_add()
        self.assertFalse(bpy.ops.object.raincarve.poll())

    def test_has_a_panel_with_the_three_sliders(self):
        self.assertTrue(hasattr(bpy.types, "RAINCARVE_PT_panel"))
        for name in ("rain", "strength", "detail"):
            self.assertTrue(hasattr(bpy.context.scene.raincarve, name))

    # About 12 seconds on an Apple M-series Mac. The limit leaves room for GitHub's slower machines.
    def test_a_million_points_takes_under_a_minute(self):
        obj = landscape(1024)
        before = heights(obj.data)
        start = time.perf_counter()
        rain(detail=1024)
        took = time.perf_counter() - start
        print(f"\nTIME {len(obj.data.vertices):,} points in {took:.2f} seconds")
        self.assertFalse((heights(obj.data) == before).all())
        self.assertLess(took, 60)


result = unittest.main(argv=["raincarve"], exit=False, verbosity=2).result
sys.exit(0 if result.wasSuccessful() else 1)
