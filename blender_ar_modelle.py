"""
AR-Testmodelle für MindAR: Stern, Herz, Blitz
=============================================
Anleitung:
  1. Blender öffnen → Workspace „Scripting“ → „Neu“ → dieses Skript einfügen
     (oder „Öffnen“ und Datei wählen).
  2. Optional: OUTPUT_DIR unten anpassen.
  3. „Skript ausführen“ (Play-Button oder Alt+P).

Ergebnis: stern.glb, herz.glb, blitz.glb im Ausgabeordner.
Die Modelle sind ca. 1 Einheit groß (= 1 Markerbreite in MindAR) und
stehen aufrecht in der Frontansicht (X/Z-Ebene), damit sie in A-Frame
parallel zum Marker liegen.
"""

import bpy
import bmesh
import math
import os

# ---------------------------------------------------------------------------
# Einstellungen
# ---------------------------------------------------------------------------
# Leer lassen = Ordner der .blend-Datei (falls gespeichert), sonst ~/ar_test_modelle
OUTPUT_DIR = ""

DICKE = 0.14          # Extrusionstiefe
FASE = 0.018          # Kantenabrundung (Bevel)

# ---------------------------------------------------------------------------
# Umrisse (2D-Polygone, ca. 1 Einheit groß, um den Ursprung zentriert)
# ---------------------------------------------------------------------------

def umriss_stern(zacken=5, aussen=0.5, innen=0.21):
    pts = []
    for i in range(zacken * 2):
        r = aussen if i % 2 == 0 else innen
        a = math.pi / 2 + i * math.pi / zacken   # Spitze zeigt nach oben
        pts.append((r * math.cos(a), r * math.sin(a)))
    return pts


def umriss_herz(n=72):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((x, y))
    return normalisieren(pts)


def umriss_blitz():
    pts = [(0.10, 0.50), (-0.22, -0.02), (0.02, -0.02), (-0.12, -0.50),
           (0.24, 0.08), (0.00, 0.08), (0.20, 0.50)]
    return normalisieren(pts)


def normalisieren(pts, groesse=1.0):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    cx = (max(xs) + min(xs)) / 2
    cy = (max(ys) + min(ys)) / 2
    s = groesse / max(max(xs) - min(xs), max(ys) - min(ys))
    return [((x - cx) * s, (y - cy) * s) for x, y in pts]


# ---------------------------------------------------------------------------
# Hilfsfunktionen
# ---------------------------------------------------------------------------

def material(name, farbe, metall=0.0, rauheit=0.4, leuchten=0.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*farbe, 1.0)
    bsdf.inputs["Metallic"].default_value = metall
    bsdf.inputs["Roughness"].default_value = rauheit
    if leuchten > 0:
        bsdf.inputs["Emission Color"].default_value = (*farbe, 1.0)
        bsdf.inputs["Emission Strength"].default_value = leuchten
    return mat


def extrudiertes_objekt(name, umriss, mat):
    # Altes Objekt gleichen Namens entfernen (Skript mehrfach ausführbar)
    alt = bpy.data.objects.get(name)
    if alt:
        bpy.data.objects.remove(alt, do_unlink=True)

    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    # Umriss in der X/Z-Ebene (Frontansicht), Vorderseite bei -Y
    verts = [bm.verts.new((x, -DICKE / 2, y)) for x, y in umriss]
    bm.faces.new(verts)
    res = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    neue = [g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, DICKE, 0), verts=neue)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()

    mesh.materials.append(mat)

    bev = obj.modifiers.new("Fase", "BEVEL")
    bev.width = FASE
    bev.segments = 3
    bev.limit_method = "ANGLE"

    # Flach schattieren, aber Rundungen weich (Herz)
    for p in mesh.polygons:
        p.use_smooth = False
    return obj


def ausgabeordner():
    if OUTPUT_DIR:
        pfad = bpy.path.abspath(OUTPUT_DIR)
    elif bpy.data.filepath:
        pfad = bpy.path.abspath("//ar_modelle")
    else:
        pfad = os.path.join(os.path.expanduser("~"), "ar_test_modelle")
    os.makedirs(pfad, exist_ok=True)
    return pfad


def als_glb(obj, pfad):
    # Zum Export kurz in den Ursprung setzen
    pos = obj.location.copy()
    obj.location = (0, 0, 0)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=pfad,
        export_format="GLB",
        use_selection=True,
        export_apply=True,       # Bevel-Modifier anwenden
        export_yup=True,
    )
    obj.location = pos


# ---------------------------------------------------------------------------
# Los geht's
# ---------------------------------------------------------------------------

modelle = [
    ("stern", umriss_stern(), material("AR_Gold", (1.0, 0.72, 0.12), metall=0.6, rauheit=0.3)),
    ("herz",  umriss_herz(),  material("AR_Rot",  (0.92, 0.12, 0.28), rauheit=0.35)),
    ("blitz", umriss_blitz(), material("AR_Blau", (0.15, 0.55, 1.0), rauheit=0.3, leuchten=0.4)),
]

ziel = ausgabeordner()
for i, (name, umriss, mat) in enumerate(modelle):
    obj = extrudiertes_objekt("AR_" + name, umriss, mat)
    obj.location = ((i - 1) * 1.4, 0, 0)     # nebeneinander im Viewport
    als_glb(obj, os.path.join(ziel, name + ".glb"))

print("Fertig! GLB-Dateien liegen in:", ziel)
