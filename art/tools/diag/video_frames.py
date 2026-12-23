# Video-Infos + Einzelbilder + Kontaktbogen über den Sequencer (kein ffmpeg im System).
# blender -b --factory-startup -P scripts/diag/video_frames.py -- <video> <out_dir> [anzahl=12 | f=23,30] [scale=50]
import bpy, sys, os
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
video, out_dir = argv[0], argv[1]
sel = argv[2] if len(argv) > 2 else "12"
scale = int(argv[3]) if len(argv) > 3 else 50
os.makedirs(out_dir, exist_ok=True)

clip = bpy.data.movieclips.load(video)
w, h = clip.size
fps = clip.fps
dur = clip.frame_duration
print(f"VID|size={w}x{h} fps={fps:.3f} frames={dur} sekunden={dur / fps:.2f}")

sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = w, h
sc.render.resolution_percentage = scale
sc.view_settings.view_transform = "Standard"   # Videofarben unverändert (Default AgX verfälscht)
sc.view_settings.look = "None"
sc.render.fps = round(fps)
sc.render.image_settings.media_type = "IMAGE"
sc.render.image_settings.file_format = "PNG"
ed = sc.sequence_editor_create()
strips = ed.strips if hasattr(ed, "strips") else ed.sequences
strip = strips.new_movie("v", video, 1, 1)
sc.frame_start, sc.frame_end = 1, strip.frame_final_duration
print(f"VID|strip_frames={strip.frame_final_duration}")

if sel.startswith("f="):
    frames = [int(x) for x in sel[2:].split(",")]
else:
    n = int(sel)
    frames = [1 + round(i * (strip.frame_final_duration - 1) / (n - 1)) for i in range(n)]
paths = []
for f in frames:
    sc.frame_set(f)
    p = os.path.join(out_dir, f"f{f:04d}.png")
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    paths.append(p)

# Kontaktbogen 4 Spalten
imgs = []
for p in paths:
    im = bpy.data.images.load(p)
    a = np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], im.size[0], 4)
    imgs.append(a)
th, tw = imgs[0].shape[:2]
cols = 4
rows = (len(imgs) + cols - 1) // cols
sheet = np.zeros((rows * th, cols * tw, 4), np.float32)
sheet[..., 3] = 1
for i, a in enumerate(imgs):
    r, c = divmod(i, cols)
    y = (rows - 1 - r) * th
    sheet[y:y + th, c * tw:c * tw + tw] = a
out = bpy.data.images.new("sheet", cols * tw, rows * th)
out.pixels = sheet.ravel()
out.filepath_raw = os.path.join(out_dir, "kontakt.png")
out.file_format = "PNG"
out.save()
print("VID|frames=" + ",".join(map(str, frames)))
