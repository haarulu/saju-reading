"""stdin MVP JSON -> stdout draft reading JSON. Never logs or writes inputs."""
import json
import sys
from reading import assemble, validate


def main():
    try:
        payload = json.load(sys.stdin)
        result = assemble(payload)
        checks = validate(payload, result)
    except (KeyError, IndexError, TypeError, ValueError, OSError):
        print(json.dumps({'status': 'unavailable', 'reason': 'invalid_input_or_changed_materials'}))
        return 2
    print(json.dumps({'reading': result, 'validation': checks}, ensure_ascii=False, indent=2))
    return 0 if checks['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
