"""Download CC0 Poly Haven models (.blend + textures) and PBR texture sets for the interior.

Run on the host (not inside Blender). Files land in assets/polyhaven/{models,textures}.
Existing files with matching MD5 are skipped, so the script is safe to re-run.
"""
import hashlib
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(ROOT, 'assets', 'polyhaven')
RES = '2k'

MODELS = """
Chandelier_01 Chandelier_02 Chandelier_03 chinese_chandelier lantern_chandelier_01 modern_ceiling_lamp_01
ArmChair_01 Sofa_01 sofa_02 sofa_03 GreenChair_01 Ottoman_01 mid_century_lounge_chair modern_arm_chair_01
ClassicConsole_01 ClassicNightstand_01 CoffeeTable_01 coffee_table_round_01 modern_coffee_table_01
side_table_01 side_table_tall_01 bar_chair_round_01 dining_chair_02 gallinera_table gallinera_chair
vintage_cabinet_01 GothicCommode_01 wooden_display_shelves_01
marble_bust_01 horse_statue_01 ornate_mirror_01 vintage_grandfather_clock_01 mantel_clock_01 chess_set
brass_vase_01 brass_vase_02 brass_candleholders brass_goblets antique_ceramic_vase_01 ceramic_vase_02
wine_bottles_01 tea_set_01 potted_plant_01 potted_plant_02 pachira_aquatica_01 calathea_orbifolia_01
anthurium_botany_01 throw_pillows_01 decorative_book_set_01 book_encyclopedia_set_01
strawberry_chocolate_cake food_pomegranate_01 lemon croissant gaming_console gamepad
standing_picture_frame_01 fancy_picture_frame_01 fancy_picture_frame_02
""".split()

TEXTURES = """
marble_01 herringbone_parquet rectangular_parquet diagonal_parquet black_walnut_veneer_01 smoked_walnut_veneer
velour_velvet wool_boucle crepe_satin floral_jacquard quatrefoil_jacquard_fabric brown_leather leather_white
plastered_wall_04 white_stucco marble_mosaic_tiles terrazzo_tiles rosewood_veneer1 lacquered_cherry_wood
fabric_leather_02
""".split()

TEXTURE_MAPS = ('Diffuse', 'Rough', 'nor_gl', 'Metal', 'AO')


def api(path):
    req = urllib.request.Request('https://api.polyhaven.com/' + path, headers={'User-Agent': 'OpenAirShips-asset-fetch'})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)


def md5(path):
    h = hashlib.md5()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def download(url, dest, checksum):
    if os.path.exists(dest) and (not checksum or md5(dest) == checksum):
        return 0
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    req = urllib.request.Request(url, headers={'User-Agent': 'OpenAirShips-asset-fetch'})
    tmp = dest + '.part'
    with urllib.request.urlopen(req, timeout=300) as resp, open(tmp, 'wb') as out:
        while chunk := resp.read(1 << 20):
            out.write(chunk)
    os.replace(tmp, dest)
    return os.path.getsize(dest)


def jobs():
    for mid in MODELS:
        files = api('files/' + mid)
        entry = files['blend'][RES]['blend']
        folder = os.path.join(BASE, 'models', mid)
        yield entry['url'], os.path.join(folder, os.path.basename(entry['url'])), entry.get('md5')
        for rel, inc in entry.get('include', {}).items():
            yield inc['url'], os.path.join(folder, rel), inc.get('md5')
    for tid in TEXTURES:
        files = api('files/' + tid)
        folder = os.path.join(BASE, 'textures', tid)
        for key in TEXTURE_MAPS:
            if key not in files or RES not in files[key]:
                continue
            formats = files[key][RES]
            fmt = 'png' if key == 'nor_gl' and 'png' in formats else ('jpg' if 'jpg' in formats else next(iter(formats)))
            entry = formats[fmt]
            yield entry['url'], os.path.join(folder, os.path.basename(entry['url'])), entry.get('md5')


if __name__ == '__main__':
    work = list(jobs())
    print(f'{len(work)} files queued', flush=True)
    failures = []

    def run(job):
        try:
            return download(*job)
        except Exception as exc:  # keep going; report at the end
            failures.append((job[0], repr(exc)))
            return 0

    with ThreadPoolExecutor(8) as pool:
        total = sum(pool.map(run, work))
    print(f'downloaded {total / 1e6:.1f} MB; failures: {len(failures)}')
    for f in failures:
        print('FAILED', *f)
    sys.exit(1 if failures else 0)
