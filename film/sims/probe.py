import bpy, sys
for m in ("OpenImageIO", "PyOpenColorIO", "numpy", "scipy", "OpenEXR", "pyexr", "oslquery", "PIL"):
    try:
        k = __import__(m)
        print("HAVE", m, getattr(k, "__version__", ""))
    except Exception as e:
        print("no", m, e)
sc = bpy.context.scene
s = sc.render.image_settings
print([i.identifier for i in s.bl_rna.properties["file_format"].enum_items])
print("media_type" in s.bl_rna.properties and [i.identifier for i in s.bl_rna.properties["media_type"].enum_items])
print([l for l in dir(sc) if "comp" in l.lower()])
print([v.identifier for v in sc.view_settings.bl_rna.properties["view_transform"].enum_items][:20])
