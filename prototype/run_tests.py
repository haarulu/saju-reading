"""Full reading suite: engine path mandatory, any skipped test means failure."""
import os
from pathlib import Path
import sys
import unittest


def successful(result):
    return result.wasSuccessful() and not result.skipped


def main():
    root=Path(os.environ.get('SAJU_ENGINE_PATH',''))
    if not os.environ.get('SAJU_ENGINE_PATH') or not (root/'scripts/mvp_engine.py').is_file():
        print('FAIL: set SAJU_ENGINE_PATH to the trusted engine checkout before running all tests.')
        return 1
    suite=unittest.defaultTestLoader.discover(str(Path(__file__).parent),pattern='test_*.py')
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    if result.skipped: print('FAIL: the full suite must have zero skipped tests.')
    return 0 if successful(result) else 1


if __name__=='__main__': sys.exit(main())
