import bpy, os
sc = bpy.context.scene
sc.render.filepath = os.path.join(os.path.dirname(bpy.data.filepath), "cover_zeichnung.png")
bpy.ops.render.render(write_still=True)
