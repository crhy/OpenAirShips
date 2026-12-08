"""Gate for the oas-* fix tasks. READ-ONLY.

Usage:
    python3 blender/audit/check_fixed.py --gone <id1>,<id2>,... [--no-new-severity major]

The --gone list is comma-separated; an id that itself contains a comma (object names
may, e.g. "Wedding arbor - Trained grape vines, lobed leaves and hanging fruit") must be
double-quoted inside the list, so it is not split in two.

Reads the fresh audit runs:
    blender/audit/out/audit.json        (Blender-side findings)
    blender/unreal/out/ue_audit.json    (Unreal-side findings)
and compares against the previous snapshot in blender/audit/out/prev/
(audit.json, ue_audit.json).

Exits 1 if any --gone id is still present in either fresh audit, or if any NEW id
with severity >= the --no-new-severity level appeared vs the previous snapshot.
Exits 0 otherwise. A missing prev/ snapshot skips the new-severity comparison
(with a warning); --gone is always checked.
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER_AUDIT = os.path.join(HERE, 'out', 'audit.json')
UE_AUDIT = os.path.join(HERE, '..', 'unreal', 'out', 'ue_audit.json')
PREV_DIR = os.path.join(HERE, 'out', 'prev')
SEV_RANK = {'minor': 0, 'major': 1, 'critical': 2}


def load(path):
    with open(path) as f:
        return json.load(f)


def ids_by_severity(findings):
    out = {}
    for f in findings:
        out[f['id']] = f.get('severity', 'critical')
    return out


def main(argv):
    gone = []
    level = None
    i = 1
    while i < len(argv):
        a = argv[i]
        if a == '--gone' and i + 1 < len(argv):
            # CSV-aware split: an id containing a comma must be double-quoted inside the
            # list (e.g. --gone 'a,"b,c",d'); unquoted lists parse exactly as before.
            gone = [x.strip() for x in next(csv.reader([argv[i + 1]])) if x.strip()]
            i += 2
        elif a == '--no-new-severity' and i + 1 < len(argv):
            level = argv[i + 1]
            i += 2
        else:
            print('unknown argument: %s' % a, file=sys.stderr)
            return 2
    if not gone and level is None:
        print('nothing to check: give --gone and/or --no-new-severity', file=sys.stderr)
        return 2
    if level is not None and level not in SEV_RANK:
        print('bad severity level: %s (minor|major|critical)' % level, file=sys.stderr)
        return 2

    try:
        blender_now = ids_by_severity(load(BLENDER_AUDIT))
        ue_now = ids_by_severity(load(UE_AUDIT))
    except (OSError, ValueError, KeyError) as e:
        print('FAIL: cannot read fresh audits (%s): %s' % (e, e), file=sys.stderr)
        return 1

    failures = []

    for gid in gone:
        if gid in blender_now:
            failures.append('gone id still present (blender audit): %s [%s]' % (gid, blender_now[gid]))
        if gid in ue_now:
            failures.append('gone id still present (unreal audit): %s [%s]' % (gid, ue_now[gid]))

    if level is not None:
        threshold = SEV_RANK[level]
        for name, now, prev_rel in (('blender', blender_now, 'audit.json'),
                                    ('unreal', ue_now, 'ue_audit.json')):
            prev_path = os.path.join(PREV_DIR, prev_rel)
            if not os.path.exists(prev_path):
                print('WARN: no previous snapshot %s - new-severity comparison skipped for %s' % (prev_path, name),
                      file=sys.stderr)
                continue
            try:
                prev = ids_by_severity(load(prev_path))
            except (OSError, ValueError, KeyError) as e:
                print('FAIL: cannot read previous snapshot %s: %s' % (prev_path, e), file=sys.stderr)
                return 1
            for nid, sev in now.items():
                if nid in prev:
                    continue
                rank = SEV_RANK.get(sev, SEV_RANK['critical'])
                if rank >= threshold:
                    failures.append('new %s-audit finding at severity %s: %s' % (name, sev, nid))

    if failures:
        for f in failures:
            print('FAIL: %s' % f)
        print('%d failure(s); %d gone ids checked, threshold %s' % (len(failures), len(gone), level))
        return 1
    print('OK: %d gone ids cleared, no new findings at severity >= %s' % (len(gone), level or '-'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))