#!/usr/bin/env python3
"""The workflow's own tests, quick unless more is asked for.

  python tools/tests.py                    the quick set: a few seconds, nothing heavy on the computer
  python tools/tests.py checker            the quick set and the checker's tests (about twenty seconds)
  python tools/tests.py checker film       ... and the long-film tests (about a minute)
  python tools/tests.py stand              the quick set and the painted shots: stand.py and cut.py (about ten seconds)
  python tools/tests.py --full             everything, also the real figures drawn in Blender (minutes, and it uses the graphics card)

Run the group of what you changed, and --full once before a push. The groups are below. A test file that no group
names runs with the quick set, so a new one is never forgotten: move it to a slower group if it takes more than a second.
"""
import sys, time, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
GROUPS = {
    "quick": ["test_jobs", "test_mend", "test_plates", "test_studio.Recipes", "test_studio.Walking", "test_studio.Body", "test_studio.Drawing"],
    "checker": ["test_batata"],                                      # batata.py, the templates and the release rules
    "film": ["test_film"],                                           # film.py: long films and their chapters
    "stand": ["test_stand", "test_cut"],                             # stand.py and cut.py: painted shots, their poses and the pictures between them
    "figures": ["test_studio.RealFigure"],                           # rig.py and ink.py on real bodies. Starts Blender
}


def chosen(names, full):
    """The names of the tests to run, and the groups they came from."""
    groups = list(GROUPS) if full else ["quick", *[n for n in names if n != "quick"]]
    grouped = {t.split(".")[0] for tests in GROUPS.values() for t in tests}
    loose = [p.stem for p in sorted(HERE.glob("test_*.py")) if p.stem not in grouped]
    return [t for g in groups for t in GROUPS[g]] + loose, groups

def main():
    args = sys.argv[1:]; names = [a for a in args if not a.startswith("--")]
    unknown = [n for n in names if n not in GROUPS] + [a for a in args if a.startswith("--") and a != "--full"]
    if unknown: print(f"Not a group of tests: {', '.join(unknown)}. There are: {', '.join(GROUPS)}, and --full for all of them"); return 2
    tests, groups = chosen(names, "--full" in args); sys.path.insert(0, str(HERE)); begun = time.time()
    result = unittest.TextTestRunner(stream=sys.stdout, verbosity=1).run(unittest.defaultTestLoader.loadTestsFromNames(tests))
    print(f"{' + '.join(groups)}: {result.testsRun} tests in {time.time() - begun:.0f} seconds, {'all passed' if result.wasSuccessful() else 'NOT all passed'}")
    return 0 if result.wasSuccessful() else 1

if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr): stream.reconfigure(encoding="utf-8")
    sys.exit(main())
