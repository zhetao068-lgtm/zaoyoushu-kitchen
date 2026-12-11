"""Measure recovery from byte-identical public HTML files in synthetic Edge profiles."""
import argparse
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

FIXTURES = [(321, 7), (654, 11), (987, 13)]
FOLDER = Path(__file__).resolve().parent
VIEWPORT = {'width': 390, 'height': 844}


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument('--html', type=Path, default=FOLDER.parents[1] / 'index.html')
    parser.add_argument('--output', type=Path, default=FOLDER / 'offline-file-storage-results.json')
    parser.add_argument('--channel')
    return parser.parse_args()


def launch(playwright, profile, channel):
    return playwright.chromium.launch_persistent_context(
        str(profile), channel=channel, headless=True, offline=True,
        viewport=VIEWPORT, is_mobile=True, has_touch=True,
        locale='zh-CN', timezone_id='Asia/Shanghai',
    )


def open_public_page(context, url, health):
    page = context.new_page()
    page.set_default_timeout(8000)
    page.on('request', lambda request: health['httpRequests'].append(request.url)
            if request.url.startswith(('http://', 'https://')) else None)
    page.on('pageerror', lambda error: health['pageErrors'].append(str(error)))
    page.on('console', lambda message: health['consoleIssues'].append(message.text)
            if message.type in ('warning', 'error') else None)
    page.goto(url, wait_until='load')
    assert page.title() == '灶有数 · 手机菜谱', page.title()
    assert page.url == url, page.url
    route = '#view-pantry' if url.endswith('#pantry') else '#view-library'
    expect(page.locator(route)).to_be_visible()
    return page


def read_pantry(page):
    return page.evaluate("""() => {
        const app = MealModel.snapshot();
        const serialized = localStorage.getItem(MealModel.key);
        function amounts(stock) {
            return {tomatoGrams: stock.tomato?.quantity ?? null, eggs: stock.egg?.quantity ?? null};
        }
        return {
            origin: location.origin,
            mode: app.mode,
            rawKeyPresent: serialized !== null,
            rawAmounts: serialized === null ? null : amounts(JSON.parse(serialized).books.home.stock),
            modelAmounts: amounts(app.books.home.stock),
        };
    }""")


def seed(page, grams, eggs):
    page.locator(".primary-nav a[href='#pantry']").tap()
    expect(page.locator('#view-pantry')).to_be_visible()
    page.locator('#stock-capture-input').fill(f'番茄{grams}克 鸡蛋{eggs}个')
    page.locator('#stock-capture button[type=submit]').tap()
    expect(page.locator('#view-library')).to_be_visible()
    saved = read_pantry(page)
    expected = {'tomatoGrams': grams, 'eggs': eggs}
    assert saved['mode'] == 'home' and saved['rawAmounts'] == expected, saved
    assert saved['modelAmounts'] == expected, saved
    return expected


def observe(label, page, expected):
    view = read_pantry(page)
    if view['rawKeyPresent']:
        assert view['rawAmounts'] == view['modelAmounts'], view
    else:
        assert view['modelAmounts'] == {'tomatoGrams': None, 'eggs': None}, view
    return {'scenario': label, 'recoveredSeed': view['modelAmounts'] == expected, **view}


def run_trial(playwright, directory, html, channel, trial, grams, eggs):
    files = {
        'original': directory / 'first' / 'index.html',
        'sibling-name': directory / 'first' / 'copy.html',
        'other-folder': directory / 'second' / 'index.html',
        'unicode-path': directory / '离线副本' / '灶有数.html',
    }
    for path in files.values():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(html)
        assert path.read_bytes() == html
    base = files['original'].as_uri()
    initial_url = base + '#library'
    saved_profile = directory / 'saved-browser-profile'
    health = {'httpRequests': [], 'pageErrors': [], 'consoleIssues': []}
    observations = []
    context = launch(playwright, saved_profile, channel)
    try:
        writer = open_public_page(context, initial_url, health)
        cdp = context.new_cdp_session(writer)
        browser_build = cdp.send('Browser.getVersion')['product']
        cdp.detach()
        expected = seed(writer, grams, eggs)
        assert writer.url == initial_url
        writer.reload(wait_until='load')
        expect(writer.locator('#view-library')).to_be_visible()
        observations.append(observe('same-tab-reload', writer, expected))

        addresses = [
            ('same-url-new-tab', initial_url),
            ('different-fragment', base + '#pantry'),
            ('query-parameter', base + '?study=copy#library'),
        ]
        addresses.extend((label, path.as_uri() + '#library')
                         for label, path in files.items() if label != 'original')
        for label, url in addresses:
            page = open_public_page(context, url, health)
            observations.append(observe(label, page, expected))
            page.close()
    finally:
        context.close()

    for label, profile in [('reopen-saved-profile', saved_profile),
                           ('fresh-profile', directory / 'new-browser-profile')]:
        context = launch(playwright, profile, channel)
        try:
            page = open_public_page(context, initial_url, health)
            observations.append(observe(label, page, expected))
        finally:
            context.close()

    assert observations[0]['recoveredSeed'], observations[0]
    assert not observations[-1]['recoveredSeed'], observations[-1]
    assert not any(health.values()), health
    assert all(path.read_bytes() == html for path in files.values())
    return {'trial': trial, 'seed': expected, 'observations': observations,
            'health': health, 'browserProduct': browser_build}


def main():
    args = parse_args()
    html = args.html.read_bytes()
    with TemporaryDirectory(prefix='zaoyoushu-file-storage-') as scratch, sync_playwright() as playwright:
        trials = [
            run_trial(playwright, Path(scratch) / f'trial-{trial}', html, args.channel, trial, grams, eggs)
            for trial, (grams, eggs) in enumerate(FIXTURES, 1)
        ]
    summary = {}
    for trial in trials:
        for item in trial['observations']:
            counter = summary.setdefault(item['scenario'], {'trials': 0, 'recovered': 0, 'rawKeyPresent': 0})
            counter['trials'] += 1
            counter['recovered'] += int(item['recoveredSeed'])
            counter['rawKeyPresent'] += int(item['rawKeyPresent'])
    data = {
        'dateBeijing': '2026-12-11',
        'artifact': {'bytes': len(html), 'sha256': sha256(html).hexdigest()},
        'environment': {'python': sys.version.split()[0], 'playwright': version('playwright'),
                        'channel': args.channel or 'chromium', 'system': platform.system(),
                        'release': platform.release(), 'machine': platform.machine(),
                        'viewportCssPx': VIEWPORT, 'offline': True, 'locale': 'zh-CN', 'timezone': 'Asia/Shanghai'},
        'summary': summary,
        'trials': trials,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f"{sum(x['trials'] for x in summary.values())} observations written to {args.output.name}")


if __name__ == '__main__':
    main()
