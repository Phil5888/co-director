"""Style-free scene and render set-up (inside Blender only): cameras, engine, colour management, outputs.

Used by scripts/scenes/final/build.py and by style packs (the voxel kit re-exports the configure_* functions).
"""
import bpy
from mathutils import Vector


# ---------------------------------------------------------------------------- Scene
def reset_scene():
    """Empties the scene without resetting preferences (e.g. GPU)."""
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.armatures, bpy.data.materials,
                 bpy.data.lights, bpy.data.cameras, bpy.data.actions, bpy.data.worlds):
        for block in list(coll):
            coll.remove(block)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def add_camera(location, target, lens=35, name="Camera"):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_end = 300
    cam = bpy.data.objects.new(name, cd)
    cam.location = location
    bpy.context.scene.collection.objects.link(cam)
    look_at(cam, target)
    bpy.context.scene.camera = cam
    return cam


# ---------------------------------------------------------------------------- Engine and colour
def configure_cycles(samples=64, device="auto", verbose=True):
    """Sets up Cycles. device: auto | gpu | cpu | hybrid (GPU + CPU together).

    On Apple Silicon the GPU alone (Metal) is usually fastest; adding the CPU tends to slow it down.
    Returns a short description of the device used.
    """
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    cyc = scene.cycles
    cyc.samples = samples
    cyc.use_adaptive_sampling = True
    cyc.adaptive_threshold = 0.02
    cyc.use_denoising = True
    for attr, val in (("denoiser", "OPENIMAGEDENOISE"), ("denoising_use_gpu", True),
                      ("max_bounces", 6), ("diffuse_bounces", 3), ("glossy_bounces", 3),
                      ("transmission_bounces", 4), ("transparent_max_bounces", 4)):
        try:
            setattr(cyc, attr, val)
        except (AttributeError, TypeError):
            pass

    desc = "CPU"
    if device != "cpu":
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            chosen = None
            for dev_type in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
                try:
                    prefs.compute_device_type = dev_type
                except TypeError:
                    continue
                prefs.get_devices()
                if any(d.type == dev_type for d in prefs.devices):
                    chosen = dev_type
                    break
            if chosen:
                names = []
                for d in prefs.devices:
                    d.use = (d.type == chosen) or (device == "hybrid" and d.type == "CPU")
                    if d.use:
                        names.append(d.name)
                cyc.device = "GPU"
                desc = f"GPU ({chosen}): " + ", ".join(names)
            else:
                print("WARNING: no GPU found for Cycles, rendering on the CPU")
        except Exception as e:  # noqa: BLE001
            print("WARNING: GPU set-up failed, rendering on the CPU:", repr(e))
    if desc == "CPU":
        cyc.device = "CPU"
    if verbose:
        print(f"Cycles: {desc}, {samples} samples (adaptive)")
    return desc


def configure_eevee():
    scene = bpy.context.scene
    for name in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            scene.render.engine = name
            return name
        except TypeError:
            continue


def configure_color(look_candidates=("AgX - Punchy", "Punchy")):
    """AgX with a stronger look: more saturated than standard AgX, without hard clipping edges."""
    vs = bpy.context.scene.view_settings
    for vt in ("AgX", "Filmic"):
        try:
            vs.view_transform = vt
            break
        except TypeError:
            continue
    for look in look_candidates:
        try:
            vs.look = look
            return look
        except TypeError:
            continue
    return None


# ---------------------------------------------------------------------------- Render
def setup_render(engine, samples, device="auto", fps=24):
    scene = bpy.context.scene
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    if engine == "cycles":
        configure_cycles(samples, device)
    else:
        configure_eevee()
        scene.eevee.taa_render_samples = samples        # a kit or a scene may set its own value in build()
    look = configure_color()
    print("Colour management:", scene.view_settings.view_transform, "/", look)


def set_still_output(path):
    img = bpy.context.scene.render.image_settings
    if hasattr(img, "media_type"):
        img.media_type = "IMAGE"
    img.file_format = "PNG"
    bpy.context.scene.render.filepath = path


def set_video_output(path):
    """MP4 (H.264) as output. Falls back to single PNG frames if that is not possible."""
    scene = bpy.context.scene
    img = scene.render.image_settings
    try:
        if hasattr(img, "media_type"):  # Blender 5: video is its own media type
            img.media_type = "VIDEO"
        img.file_format = "FFMPEG"
        ff = scene.render.ffmpeg
        ff.format = "MPEG4"
        ff.codec = "H264"
        ff.constant_rate_factor = "HIGH"
        ff.audio_codec = "NONE"
        scene.render.filepath = path + ".mp4"
        return True
    except (TypeError, AttributeError) as e:
        print("Video output not possible, writing single PNG frames:", e)
        set_still_output(path + "_")
        return False
