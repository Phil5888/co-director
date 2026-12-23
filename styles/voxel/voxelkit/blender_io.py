"""Turns VoxelModel data into Blender objects: meshes, material, rig (inside Blender only)."""

from __future__ import annotations

import math

import bpy
from mathutils import Vector

from .mesher import build_part_mesh
# render set-up is style-free and lives in scripts/renderkit.py; re-exported here
from ..renderkit import configure_color, configure_cycles, configure_eevee  # noqa: F401


# ---------------------------------------------------------------------------- Helpers
def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def set_input(node, names, value):
    """Sets the first existing socket (names change between Blender versions)."""
    for n in names:
        if n in node.inputs:
            node.inputs[n].default_value = value
            return True
    return False


def get_collection(name: str, parent=None):
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    parent = parent or bpy.context.scene.collection
    if col.name not in parent.children:
        parent.children.link(col)
    return col


def ensure_node_tree(idblock):
    """Makes sure there is a node tree. From Blender 5 nodes are always on, use_nodes is deprecated."""
    if getattr(idblock, "node_tree", None) is None:
        idblock.use_nodes = True
    return idblock.node_tree


def new_principled_material(name):
    """New material with Principled BSDF on the output (independent of the Blender version)."""
    mat = bpy.data.materials.new(name)
    nt = ensure_node_tree(mat)
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if out is None:
            out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, bsdf


def new_world(name, color, strength):
    world = bpy.data.worlds.new(name)
    nt = ensure_node_tree(world)
    bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    if bg is None:
        bg = nt.nodes.new("ShaderNodeBackground")
        out = next((n for n in nt.nodes if n.type == "OUTPUT_WORLD"), None)
        if out is None:
            out = nt.nodes.new("ShaderNodeOutputWorld")
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    bg.inputs["Color"].default_value = (*color, 1.0)
    bg.inputs["Strength"].default_value = strength
    return world


# ---------------------------------------------------------------------------- Material
def voxel_material(name="VoxelPlastic", roughness=0.62, coat=0.06, specular=0.35):
    """Material that reads the voxel colour from the colour attribute 'Col'.

    Default: satin plastic for characters.
    For nature: voxel_material("VoxelMatte", 1.0, 0.0, 0.05), practically no shine, otherwise
    large flat areas shimmer in backlight.
    """
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat, bsdf = new_principled_material(name)
    nt = mat.node_tree
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    attr.location = (-400, 200)
    nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    set_input(bsdf, ["Roughness"], roughness)
    set_input(bsdf, ["Coat Weight", "Clearcoat"], coat)
    set_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.4)
    set_input(bsdf, ["Specular IOR Level", "Specular"], specular)
    return mat


# ---------------------------------------------------------------------------- Meshes
def mesh_object(name, verts, polys, colors, material, collection):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], polys)
    me.update()

    # Corners are in the same order as the polygons: line the colours up directly
    # (fast even with millions of faces, without looping over me.polygons)
    from array import array
    lut = {}
    flat = array("f")
    for poly, (r, g, b) in zip(polys, colors):
        lin = lut.get((r, g, b))
        if lin is None:
            lin = lut[(r, g, b)] = array("f", (srgb_to_linear(r), srgb_to_linear(g),
                                               srgb_to_linear(b), 1.0))
        flat.extend(lin * len(poly))
    attr = me.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER")
    if len(flat) == len(me.loops) * 4:
        attr.data.foreach_set("color", flat)
    else:
        print(f"WARNING {name}: corner count does not match ({len(flat) // 4} vs {len(me.loops)})")
    if hasattr(me.color_attributes, "active_color"):
        me.color_attributes.active_color = attr

    if material:
        me.materials.append(material)
    obj = bpy.data.objects.new(name, me)
    collection.objects.link(obj)
    return obj


def build_static(model, collection_name, material, materials=None, bevel_parts=(),
                 skip_bottom=True, skip_parts=()):
    """Static voxel objects (environment). Flat without bevels, except parts in bevel_parts; skip_parts are not built."""
    from .mesher import build_flat_mesh
    col = get_collection(collection_name)
    objs = {}
    skip = {(0, 0, -1)} if skip_bottom else set()
    for name, part in model.parts.items():
        if name in skip_parts:
            continue
        if name in bevel_parts:
            verts, polys, colors = build_part_mesh(model, part)
        else:
            verts, polys, colors = build_flat_mesh(model, part, skip_normals=skip)
        mat = (materials or {}).get(name, material)
        objs[name] = mesh_object(f"{model.name}_{name}", verts, polys, colors, mat, col)
        print(f"  {model.name}_{name}: {len(polys)} faces")
    return objs


def build_pivot_object(model, name, pivot, material, collection, parent=None, parent_pivot=None):
    """Movable voxel part: object origin = pivot (world metres), bevelled mesh relative to it.

    With parent the object hangs on another pivot object; its position is set relative to parent_pivot
    (the parent is unrotated in the rest pose, so no matrix_parent_inverse is needed).
    """
    px, py, pz = pivot
    verts, polys, colors = build_part_mesh(model, model.parts[name])
    verts = [(x - px, y - py, z - pz) for (x, y, z) in verts]
    obj = mesh_object(f"{model.name}_{name}", verts, polys, colors, material, collection)
    if parent is None:
        obj.location = (px, py, pz)
    else:
        obj.parent = parent
        obj.location = (px - parent_pivot[0], py - parent_pivot[1], pz - parent_pivot[2])
    obj.rotation_mode = "XYZ"
    print(f"  {model.name}_{name}: {len(polys)} faces (pivot {tuple(round(c, 3) for c in pivot)})")
    return obj


def build_movable(model, name, collection_name, material, pivot="bottom"):
    """One part as its own movable object (lid, door, ball). Call build_static(..., skip_parts=(name,)) first.

    The pivot is in the middle of the part, at the bottom ("bottom") or half way up ("middle"). obj.location is this point
    in world metres: put the part there when moving it (e.g. with scene_helpers.hop or path_keys).
    """
    (x0, x1), (y0, y1), (z0, z1) = model.parts[name].bounds()
    z = z0 if pivot == "bottom" else (z0 + z1 + 1) / 2
    point = model.to_world(((x0 + x1 + 1) / 2, (y0 + y1 + 1) / 2, z))
    return build_pivot_object(model, name, point, material, get_collection(collection_name))


# ---------------------------------------------------------------------------- Special materials

# ---------------------------------------------------------------------------- Spezialmaterialien
def _clear_nodes(mat):
    nt = ensure_node_tree(mat)
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    return nt


def emission_voxel_material(name="VoxelGlow", strength=8.0):
    """Glows in the voxel colour (moon, fireflies)."""
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    nt = _clear_nodes(mat)
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(attr.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def membrane_material(name="VoxelMembrane", translucency=0.35, roughness=0.7, glow=1.8):
    """Wing membrane: voxel colour, matte, slightly translucent in backlight.

    Mixes the normal surface with a Translucent BSDF (colour brightened by `glow`).
    translucency 0 = opaque like VoxelPlastic, 0.35 = default.
    """
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    nt = _clear_nodes(mat)
    L = nt.links
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    L.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    set_input(bsdf, ["Roughness"], roughness)
    set_input(bsdf, ["Specular IOR Level", "Specular"], 0.3)
    bright = nt.nodes.new("ShaderNodeVectorMath")
    bright.operation = "SCALE"
    bright.inputs[3].default_value = glow
    L.new(attr.outputs["Color"], bright.inputs[0])
    tr = nt.nodes.new("ShaderNodeBsdfTranslucent")
    L.new(bright.outputs[0], tr.inputs["Color"])
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = translucency
    L.new(bsdf.outputs[0], mix.inputs[1])
    L.new(tr.outputs[0], mix.inputs[2])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    L.new(mix.outputs[0], out.inputs["Surface"])
    return mat


# Material names a VoxelPart can carry in `material`
MATERIAL_FACTORIES = {"membrane": membrane_material}


def material_for(part, default, materials=None):
    """Material of a part: its own (part.material) or the default material of the character."""
    key = getattr(part, "material", None)
    if not key:
        return default
    if materials and key in materials:
        return materials[key]
    factory = MATERIAL_FACTORIES.get(key)
    return factory() if factory else default


def add_frame_time(nt, fps=24):
    """Value node that delivers the time in seconds through a driver."""
    t = nt.nodes.new("ShaderNodeValue")
    t.label = "Time (s)"
    fc = t.outputs[0].driver_add("default_value")
    fc.driver.type = "SCRIPTED"
    fc.driver.expression = f"frame / {fps}"
    return t


def water_material(voxel_size, name="VoxelWater", flow_speed=0.5, flow_dir=(0.0, -1.0),
                   fps=24):
    """Flowing voxel water: noise pattern snapped to the grid, moving downstream.

    Single cubes flash (moon glitter), the movement jumps from cube to cube.
    flow_speed in m/s, flow_dir as (x, y) in world coordinates.
    """
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat, bsdf = new_principled_material(name)
    nt = mat.node_tree
    L = nt.links

    geo = nt.nodes.new("ShaderNodeNewGeometry")
    tnode = add_frame_time(nt, fps)

    # position in voxel units + flow offset, then floor -> pattern jumps in the grid
    to_vox = nt.nodes.new("ShaderNodeVectorMath")
    to_vox.operation = "SCALE"
    to_vox.inputs[3].default_value = 1.0 / voxel_size
    L.new(geo.outputs["Position"], to_vox.inputs[0])

    speed_vox = flow_speed / voxel_size
    dir_vec = nt.nodes.new("ShaderNodeVectorMath")      # direction * time * speed
    dir_vec.operation = "SCALE"
    dir_vec.inputs[0].default_value = (-flow_dir[0] * speed_vox, -flow_dir[1] * speed_vox, 0.0)
    L.new(tnode.outputs[0], dir_vec.inputs[3])

    shifted = nt.nodes.new("ShaderNodeVectorMath")
    shifted.operation = "ADD"
    L.new(to_vox.outputs[0], shifted.inputs[0])
    L.new(dir_vec.outputs[0], shifted.inputs[1])

    snap = nt.nodes.new("ShaderNodeVectorMath")
    snap.operation = "FLOOR"
    L.new(shifted.outputs[0], snap.inputs[0])

    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.noise_dimensions = "4D"
    tex.inputs["Scale"].default_value = 0.22
    tex.inputs["Detail"].default_value = 1.5
    L.new(snap.outputs[0], tex.inputs["Vector"])
    w = nt.nodes.new("ShaderNodeMath")
    w.operation = "MULTIPLY"
    w.inputs[1].default_value = 0.35
    L.new(tnode.outputs[0], w.inputs[0])
    L.new(w.outputs[0], tex.inputs["W"])

    # base colour: dark blue-green with variation per cube
    base = nt.nodes.new("ShaderNodeValToRGB")
    base.color_ramp.elements[0].position = 0.3
    base.color_ramp.elements[0].color = (0.008, 0.035, 0.05, 1)
    base.color_ramp.elements[1].position = 0.7
    base.color_ramp.elements[1].color = (0.03, 0.10, 0.14, 1)
    L.new(tex.outputs["Fac"], base.inputs["Fac"])
    L.new(base.outputs["Color"], bsdf.inputs["Base Color"])

    # glitter: only the brightest cubes light up
    spark = nt.nodes.new("ShaderNodeValToRGB")
    spark.color_ramp.elements[0].position = 0.64
    spark.color_ramp.elements[0].color = (0, 0, 0, 1)
    spark.color_ramp.elements[1].position = 0.70
    spark.color_ramp.elements[1].color = (1, 1, 1, 1)
    L.new(tex.outputs["Fac"], spark.inputs["Fac"])
    strength = nt.nodes.new("ShaderNodeMath")
    strength.operation = "MULTIPLY"
    strength.inputs[1].default_value = 1.2
    L.new(spark.outputs["Color"], strength.inputs[0])

    set_input(bsdf, ["Emission Color", "Emission"], (0.65, 0.8, 1.0, 1.0))
    for nm in ("Emission Strength",):
        if nm in bsdf.inputs:
            L.new(strength.outputs[0], bsdf.inputs[nm])
    set_input(bsdf, ["Roughness"], 0.06)
    set_input(bsdf, ["IOR"], 1.33)
    set_input(bsdf, ["Specular IOR Level", "Specular"], 0.6)
    return mat


# ---------------------------------------------------------------------------- Rig
def build_armature(model, name, collection, bone_roll_up=None):
    """One bone per body part (head = pivot, tip = tail) plus 'root'."""
    arm = bpy.data.armatures.new(name)
    arm.display_type = "STICK"
    obj = bpy.data.objects.new(name, arm)
    collection.objects.link(obj)
    obj.show_in_front = True

    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    s = model.voxel_size

    root = arm.edit_bones.new("root")
    root.head = (0, 0, 0)
    root.tail = (0, 4 * s, 0)
    root.align_roll(Vector((0, 0, 1)))

    # create parents before children
    pending = dict(model.parts)
    created = {"root": root}
    while pending:
        progressed = False
        for pname, part in list(pending.items()):
            parent = part.parent or "root"
            if parent not in created:
                continue
            eb = arm.edit_bones.new(pname)
            eb.head = Vector(model.to_world(part.pivot))
            if part.tail:
                eb.tail = Vector(model.to_world(part.tail))
            else:
                eb.tail = eb.head + Vector((0, 0, 4 * s))
            eb.parent = created[parent]
            eb.use_connect = False
            up = (bone_roll_up or {}).get(pname, (0, 0, 1))
            if abs(Vector(up).normalized().dot((eb.tail - eb.head).normalized())) > 0.99:
                up = (0, -1, 0)
            eb.align_roll(Vector(up))
            created[pname] = eb
            del pending[pname]
            progressed = True
        if not progressed:
            raise ValueError(f"Unknown parent bones: {[p.parent for p in pending.values()]}")

    bpy.ops.object.mode_set(mode="OBJECT")
    return obj


def rig_rigid(objects_with_bones, arm_obj):
    """Every part hangs rigidly (weight 1.0) on its bone, no deformation.

    objects_with_bones: list of (mesh_obj, bone_name)
    """
    for obj, bone_name in objects_with_bones:
        vg = obj.vertex_groups.get(bone_name) or obj.vertex_groups.new(name=bone_name)
        vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        obj.parent = arm_obj


def add_expression_control(arm_obj, group, variant_objs, names):
    """Control `group` (integer) on the rig object; shows exactly the variant with this index.

    Visibility goes through a mask modifier with a driver. Drivers on hide_viewport
    do not work reliably (hidden objects are no longer evaluated).
    """
    if group not in arm_obj.keys():          # several groups can share one control
        arm_obj[group] = 0
    ui = arm_obj.id_properties_ui(group)
    ui.update(min=0, max=len(names) - 1, soft_min=0, soft_max=len(names) - 1,
              description=", ".join(f"{i}={n}" for i, n in enumerate(names)))
    arm_obj[f"{group}_names"] = ",".join(names)   # lookup table for scripts

    for idx, obj in enumerate(variant_objs):
        vg_name = obj.vertex_groups[0].name
        mask = obj.modifiers.new("Expression", "MASK")
        mask.mode = "VERTEX_GROUP"
        mask.vertex_group = vg_name
        fc = mask.driver_add("invert_vertex_group")
        drv = fc.driver
        drv.type = "SCRIPTED"
        var = drv.variables.new()
        var.name = "v"
        var.type = "SINGLE_PROP"
        var.targets[0].id_type = "OBJECT"
        var.targets[0].id = arm_obj
        var.targets[0].data_path = f'["{group}"]'
        drv.expression = f"v != {idx}"


# ---------------------------------------------------------------------------- Complete
def build_character(model, collection_name=None, bone_roll_up=None, materials=None, **mesh_kw):
    """Builds all parts, variants (expressions, wings) and the rig. Returns (armature_obj, {part: mesh_obj}).

    materials: optional {name: material} for parts with their own `material` (e.g. "membrane");
    otherwise the material is created through MATERIAL_FACTORIES.
    """
    col = get_collection(collection_name or model.name)
    face_col = get_collection(f"{model.name}_Variants", col)
    mat = voxel_material()
    objs = {}
    pairs = []
    for pname, part in model.parts.items():
        if not part.vox:
            continue                       # bone only (e.g. wings, visible as variant)
        verts, polys, colors = build_part_mesh(model, part, **mesh_kw)
        objs[pname] = mesh_object(f"{model.name}_{pname}", verts, polys, colors,
                                  material_for(part, mat, materials), col)
        pairs.append((objs[pname], part.bone))

    variant_objs = {}
    for group, variants in model.variant_groups.items():
        variant_objs[group] = []
        for v in variants:
            verts, polys, colors = build_part_mesh(model, v, **mesh_kw)
            o = mesh_object(f"{model.name}_{v.name}", verts, polys, colors,
                            material_for(v, mat, materials), face_col)
            variant_objs[group].append(o)
            pairs.append((o, v.bone))

    arm = build_armature(model, f"{model.name}_Rig", col, bone_roll_up)
    rig_rigid(pairs, arm)
    for group, olist in variant_objs.items():
        names = [v.name.split("_", 1)[1] for v in model.variant_groups[group]]
        add_expression_control(arm, model.control_of.get(group, group), olist, names)
    return arm, objs


def key_expression(arm_obj, group, name, frame):
    """Expression keyframe: e.g. key_expression(rig, "eyes", "closed", 12). Switches hard."""
    names = arm_obj[f"{group}_names"].split(",")
    arm_obj[group] = names.index(name)
    arm_obj.keyframe_insert(data_path=f'["{group}"]', frame=frame)


def iter_fcurves(id_block):
    """All F-curves of an object's action (Blender 4 and 5 with layered actions)."""
    ad = id_block.animation_data
    action = ad.action if ad else None
    if action is None:
        return []
    if hasattr(action, "fcurves"):
        return list(action.fcurves)
    out = []
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


def finalize_interpolation(id_block):
    """Movement soft (Bezier), expression controls hard (Constant)."""
    for fc in iter_fcurves(id_block):
        constant = fc.data_path.startswith('["')
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT" if constant else "BEZIER"
            if not constant:
                kp.easing = "AUTO"


def key_bone(arm_obj, bone, frame, rot=None, loc=None):
    """Keyframe for a pose bone. rot in degrees (Euler XYZ, local), loc in metres (local)."""
    pb = arm_obj.pose.bones[bone]
    pb.rotation_mode = "XYZ"
    if rot is not None:
        pb.rotation_euler = [math.radians(a) for a in rot]
        pb.keyframe_insert("rotation_euler", frame=frame)
    if loc is not None:
        pb.location = loc
        pb.keyframe_insert("location", frame=frame)


