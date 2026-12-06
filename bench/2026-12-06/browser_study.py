"""Browser benchmark helpers for the December 6 studies."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '2026-12-01'))
from browser_common import environment, identity, launch_context, navigate, snapshot


def arguments(stem):
    folder = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser()
    parser.add_argument('--html', type=Path, default=folder.parents[1] / 'index.html')
    parser.add_argument('--output', type=Path, default=folder / (stem + '-results.json'))
    parser.add_argument('--channel')
    return parser.parse_args()


def write_result(args, browser, cases):
    raw = args.html.read_bytes()
    runtime = environment(browser)
    runtime.pop('browserPlugin', None)
    result = {
        'dateBeijing': '2026-12-06',
        'artifact': {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()},
        'environment': runtime,
        'channel': args.channel or 'chromium',
        'cases': cases,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'{len(cases)} cases written to {args.output.name}')
