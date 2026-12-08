import bpy


WORKING_FILE = "/media/rhy/data/OpenAirShipsBlender/AirShip - Recovered Clean.blend"
CHARACTER_COLLECTION = "04 - Characters"
SCALE_COLLECTION = "04 - Scale Reference"
ARCHIVE_COLLECTION = "Archived Character References (Hidden)"
KEEP_NAME = "Character - Aya (Sun Deck)"
NEW_KEEP_NAME = "Scale Reference - Aya (Seated, Sun Deck)"


def link_child_once(parent, child):
    if child.name not in {item.name for item in parent.children}:
        parent.children.link(child)


characters = bpy.data.collections.get(CHARACTER_COLLECTION) or bpy.data.collections.get(SCALE_COLLECTION)
if characters is None:
    raise RuntimeError("Character collection was not found")
characters.name = SCALE_COLLECTION
characters.color_tag = "COLOR_04"

archive = bpy.data.collections.get(ARCHIVE_COLLECTION)
if archive is None:
    archive = bpy.data.collections.new(ARCHIVE_COLLECTION)
link_child_once(characters, archive)
archive.color_tag = "COLOR_01"
archive.hide_viewport = True
archive.hide_render = True

keep = bpy.data.objects.get(KEEP_NAME) or bpy.data.objects.get(NEW_KEEP_NAME)
if keep is None:
    raise RuntimeError("Aya sun-deck reference was not found")
keep.name = NEW_KEEP_NAME
keep["role"] = "Human scale reference only"
keep["scale_note"] = "Seated pose; compare with the adjacent 0.70 m deck chair"
keep.hide_viewport = False
keep.hide_render = False

# Keep the one visible reference directly in the scale-reference collection.
if characters not in list(keep.users_collection):
    characters.objects.link(keep)
for collection in list(keep.users_collection):
    if collection != characters:
        collection.objects.unlink(keep)

archived = []
for name in (
    "Character - Mei (Statue)",
    "Character - Sophia (Bedroom)",
    "Character - Sophia (Sun Deck)",
    "Character - Aya (Bedroom)",
    "Character - Nathan (On Bed)",
):
    obj = bpy.data.objects.get(name)
    if obj is None:
        continue
    if archive not in list(obj.users_collection):
        archive.objects.link(obj)
    for collection in list(obj.users_collection):
        if collection != archive:
            collection.objects.unlink(obj)
    obj["role"] = "Archived scale-reference alternative"
    archived.append(obj.name)

bpy.context.scene["scale_basis"] = (
    "Metric 1:1. One visible seated human reference; furniture and stair dimensions "
    "confirm the existing world scale."
)
bpy.context.scene["airship_overall_dimensions_m"] = "99.028 x 43.292 x 99.028"

bpy.ops.wm.save_as_mainfile(filepath=WORKING_FILE)
print("SCALE_REFERENCE kept", keep.name)
print("SCALE_REFERENCE archived", archived)
print("SCALE_REFERENCE archive_hidden", archive.hide_viewport, archive.hide_render)
