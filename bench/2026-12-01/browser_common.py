"""Shared harness for the two public, synthetic December 1 browser probes."""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import sys

from playwright.sync_api import expect


def arguments(stem):
    parser = argparse.ArgumentParser()
    parser.add_argument('--html', type=Path, default=Path(__file__).resolve().parents[2] / 'index.html')
    parser.add_argument('--output', type=Path, default=Path(__file__).with_name(stem + '-results.json'))
    parser.add_argument('--channel', default=None)
    parser.add_argument('--screenshots', type=Path)
    return parser.parse_args()


def environment(browser):
    return {'python': sys.version.split()[0], 'playwright': importlib.metadata.version('playwright'),
            'system': platform.system(), 'release': platform.release(), 'machine': platform.machine(),
            'browser': browser.version, 'browserPlugin': 'Browser plugin not available; regular Playwright used'}


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def launch_context(browser, width=390, height=844):
    context = browser.new_context(viewport={'width': width, 'height': height}, is_mobile=True,
                                  has_touch=True, offline=True, locale='zh-CN', timezone_id='Asia/Shanghai')
    health = {'pageErrors': [], 'consoleIssues': [], 'httpRequests': []}
    context.on('request', lambda req: health['httpRequests'].append(req.url)
               if req.url.startswith(('http:', 'https:')) else None)

    def watch(page):
        page.set_default_timeout(12_000)
        page.on('pageerror', lambda error: health['pageErrors'].append(str(error)))
        page.on('console', lambda msg: health['consoleIssues'].append(msg.text)
                if msg.type in {'error', 'warning'} else None)
    context.on('page', watch)
    return context, health


def identity(page, entry):
    assert page.url.startswith(entry)
    assert page.title() == '灶有数 · 手机菜谱'
    expect(page.locator('#view-library')).to_be_visible()
    assert page.locator('nextjs-portal, vite-error-overlay, #webpack-dev-server-client-overlay').count() == 0


def navigate(page, route):
    page.locator(".primary-nav a[href='#" + route + "']").tap()
    expect(page.locator('#view-' + route)).to_be_visible()


def snapshot(page):
    return page.evaluate("JSON.parse(localStorage.getItem('zhedun:v2'))")


def write_result(args, browser, **data):
    raw = args.html.read_bytes()
    result = {'dateBeijing': '2026-12-01', 'environment': environment(browser),
              'channel': args.channel or 'chromium',
              'artifact': {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}, **data}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return result


def screenshot(page, args, name):
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(args.screenshots / (name + '.png')))
