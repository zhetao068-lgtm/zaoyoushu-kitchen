"""Observe the unchanged release's keyboard focus on six dialog routes."""

import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import re
import sys

from playwright.sync_api import expect, sync_playwright


ROUTES = {
    'exact-detail': ('番茄炒蛋', 'tomato-eggs'),
    'reference-detail': ('中式馅饼', 'htc-ceb4b4a04f909'),
    'bundled-detail': ('三杯杏鲍菇', 'wiki-24476'),
    'cook-with-enough-stock': ('番茄炒蛋', 'tomato-eggs'),
    'cook-after-adjustment': ('番茄炒蛋', 'tomato-eggs'),
    'dismiss-shortage': ('番茄炒蛋', 'tomato-eggs'),
}
VIEWPORTS = [(320, 568, True), (390, 844, True), (1280, 900, False)]


def focus_state(page):
    return page.evaluate("""() => {
      const el = document.activeElement;
      const host = el?.closest('dialog[open]');
      return {
        tag: el?.tagName.toLowerCase() ?? null,
        id: el?.id || null,
        label: el?.getAttribute('aria-label') ||
          (el?.matches('a, button, summary') ? el.textContent.trim() : null),
        dialog: host?.id ?? null,
        documentHasFocus: document.hasFocus(),
      };
    }""")


def press_until_focused(page, target, key='Tab', limit=24):
    handle = target.element_handle()
    assert handle is not None
    for _ in range(limit):
        if handle.evaluate('el => el === document.activeElement'):
            return
        page.keyboard.press(key)
    assert handle.evaluate('el => el === document.activeElement'), focus_state(page)


def sweep(page, dialog_id):
    visits = []
    for key in ['Tab'] * 8 + ['Shift+Tab'] * 8:
        page.keyboard.press(key)
        focus = focus_state(page)
        if focus['dialog'] == dialog_id:
            classification = 'dialog'
        elif focus['tag'] in {'body', 'html', None}:
            classification = 'no-application-control'
        else:
            classification = 'background-application-control'
        visits.append({'key': key, 'target': focus, 'classification': classification})
    return visits


def book_state(page):
    return page.evaluate('JSON.parse(localStorage.getItem(MealModel.key)).books.home')


def run_case(browser, entry, route, viewport, close_method, screenshots):
    width, height, mobile = viewport
    context = browser.new_context(
        viewport={'width': width, 'height': height}, is_mobile=mobile, has_touch=mobile,
        offline=True, locale='zh-CN', timezone_id='Asia/Shanghai',
    )
    errors, issues, requests = [], [], []
    page = context.new_page()
    page.set_default_timeout(12_000)
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('console', lambda msg: issues.append(msg.text) if msg.type in {'warning', 'error'} else None)
    context.on('request', lambda req: requests.append(req.url)
               if req.url.startswith(('http:', 'https:')) else None)
    name, recipe_id = ROUTES[route]
    is_cooking = route.startswith('cook-')
    opens_shortage = route in {'cook-after-adjustment', 'dismiss-shortage'}
    is_dismissal = route == 'dismiss-shortage'
    try:
        page.goto(entry, wait_until='load')
        assert page.title() == '灶有数 · 手机菜谱' and page.url.startswith(entry)
        assert page.locator('nextjs-portal, vite-error-overlay, #webpack-dev-server-client-overlay').count() == 0
        expect(page.locator('#view-library')).to_be_visible()
        stock = {} if is_dismissal else {'tomato': {'quantity': 224 if opens_shortage else 280},
                                          'egg': {'quantity': 4}}
        assert page.evaluate("""async stock => {
          const result = await MealModel.update(state => {
            state.mode = 'home';
            state.notes = [];
            state.books.home = { servings: 2, plan: [], stock };
          });
          return result.saved;
        }""", stock) is True
        page.reload(wait_until='load')
        initial_book = book_state(page)
        page.locator('#library-search').fill(name)
        heading = page.locator('h2').filter(has_text=re.compile('^' + re.escape(name) + '$'))
        row = page.locator('#library-list .library-row').filter(has=heading)
        expect(row).to_have_count(1)
        label = ('做这道：' if is_cooking or is_dismissal else '看做法：') + name
        launcher = row.get_by_role('button', name=label, exact=True)
        launcher.focus()
        handle = launcher.element_handle()
        assert handle is not None and handle.evaluate('el => el === document.activeElement')
        page.keyboard.press('Enter')
        shortage_focus = None
        if opens_shortage:
            expect(page.locator('#shortage-dialog')).to_be_visible()
            shortage_focus = focus_state(page)
            assert shortage_focus['dialog'] == 'shortage-dialog'
            if not is_dismissal:
                expect(page.locator('#shortage-continue')).to_be_visible()
                press_until_focused(page, page.locator('#shortage-continue'))
                page.keyboard.press('Enter')
                expect(page.locator('#shortage-dialog')).to_be_hidden()

        dialog_id = 'shortage-dialog' if is_dismissal else 'recipe-dialog'
        dialog = page.locator('#' + dialog_id)
        expect(dialog).to_be_visible()
        if not is_dismissal:
            expect(page.get_by_role('dialog', name=name, exact=True)).to_be_visible()
        initial_focus = focus_state(page)
        close = dialog.locator('[data-close]')
        initial_is_close = close.evaluate('el => el === document.activeElement')
        close_aria_label = close.get_attribute('aria-label')
        assert close_aria_label
        proof = width == 390 and close_method == 'escape' and route in {'exact-detail', 'cook-with-enough-stock'}
        if screenshots and proof:
            screenshots.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(screenshots / (route + '-open.png')))

        tab_visits = sweep(page, dialog_id)
        steps = None
        if not is_dismissal:
            progress = page.locator('#recipe-progress')
            next_step = page.locator('#next-cook-step')
            prev_step = page.locator('#prev-cook-step')
            step_count = page.locator('#recipe-steps > li').count()
            assert step_count >= 2
            if is_cooking:
                expect(progress).to_have_text(f'第 1 / {step_count} 步')
            else:
                expect(progress).to_be_hidden()
                press_until_focused(page, next_step)
                page.keyboard.press('Enter')
                expect(progress).to_have_text(f'第 1 / {step_count} 步')
            press_until_focused(page, next_step)
            page.keyboard.press('Enter')
            expect(progress).to_have_text(f'第 2 / {step_count} 步')
            after_next = focus_state(page)
            press_until_focused(page, prev_step, key='Shift+Tab')
            page.keyboard.press('Enter')
            expect(progress).to_have_text(f'第 1 / {step_count} 步')
            expect(prev_step).to_be_hidden()
            # Give focus management a frame to react to the now-hidden button.
            page.evaluate('() => new Promise(resolve => requestAnimationFrame(() => resolve()))')
            after_previous = focus_state(page)
            page.keyboard.press('Tab')
            next_tab = focus_state(page)
            steps = {'count': step_count, 'afterNextToStepTwo': after_next,
                     'afterPreviousToStepOne': after_previous, 'tabAfterPrevious': next_tab}

        if close_method == 'escape':
            page.keyboard.press('Escape')
        else:
            press_until_focused(page, close)
            page.keyboard.press('Enter')
        expect(dialog).to_be_hidden()
        after_close = focus_state(page)
        original_launcher = handle.evaluate('el => ({connected: el.isConnected, focused: el === document.activeElement})')
        close_tabs = []
        for _ in range(3):
            page.keyboard.press('Tab')
            close_tabs.append(focus_state(page))
            if close_tabs[-1]['tag'] not in {'body', 'html', None}:
                break
        expect(page.locator('#view-library')).to_be_visible()
        if screenshots and proof:
            page.screenshot(path=str(screenshots / (route + '-closed-next-tab.png')))

        expected = deepcopy(initial_book)
        if is_cooking:
            expected['plan'] = [recipe_id]
        if route == 'cook-after-adjustment':
            expected['adjustments'] = {recipe_id: {'servings': 2, 'needs': {'tomato': 224}}}
        assert book_state(page) == expected
        assert not errors and not issues and not requests, (errors, issues, requests)
        return {'route': route, 'recipe': recipe_id, 'name': name,
                'viewport': {'width': width, 'height': height, 'mobileParameters': mobile},
                'closeMethod': close_method, 'dialog': dialog_id,
                'shortageInitialFocus': shortage_focus, 'initialFocus': initial_focus,
                'initialFocusIsCloseButton': initial_is_close, 'closeButtonLabel': close_aria_label,
                'tabSweep': tab_visits, 'steps': steps,
                'afterClose': after_close, 'originalLauncher': original_launcher,
                'tabAfterClose': close_tabs, 'finalBook': expected}
    finally:
        context.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--html', type=Path, default=Path(__file__).resolve().parents[2] / 'index.html')
    parser.add_argument('--output', type=Path, default=Path(__file__).with_name('dialog-keyboard-results.json'))
    parser.add_argument('--channel')
    parser.add_argument('--screenshots', type=Path)
    settings = parser.parse_args()
    raw = settings.html.read_bytes()
    entry = settings.html.resolve().as_uri()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(**({'channel': settings.channel} if settings.channel else {}))
        try:
            cases = []
            for route in ROUTES:
                for viewport in VIEWPORTS:
                    for close in ['escape', 'close-button']:
                        cases.append(run_case(browser, entry, route, viewport, close, settings.screenshots))
            steps = [case['steps'] for case in cases if case['steps'] is not None]
            summary = {
                'caseCount': len(cases),
                'initialFocusIsCloseButton': sum(case['initialFocusIsCloseButton'] for case in cases),
                'focusAfterCloseByTag': dict(Counter(case['afterClose']['tag'] for case in cases)),
                'originalLauncherRecovered': sum(case['originalLauncher']['focused'] for case in cases),
                'originalLauncherDetached': sum(not case['originalLauncher']['connected'] for case in cases),
                'tabVisitsByClassification': dict(Counter(
                    visit['classification'] for case in cases for visit in case['tabSweep']
                )),
                'firstControlAfterCloseByTabCount': dict(Counter(
                    len(case['tabAfterClose']) if case['tabAfterClose'][-1]['tag'] not in {'body', 'html', None}
                    else 'none-in-three' for case in cases
                )),
                'firstControlAfterCloseByElement': dict(Counter(
                    target['id'] or target['label'] or target['tag']
                    for target in (case['tabAfterClose'][-1] for case in cases)
                )),
                'stepFlows': len(steps),
                'nextMaintainedFocus': sum(step['afterNextToStepTwo']['id'] == 'next-cook-step' for step in steps),
                'previousFocusByTag': dict(Counter(step['afterPreviousToStepOne']['tag'] for step in steps)),
                'tabAfterPreviousByElement': dict(Counter(
                    step['tabAfterPrevious']['id'] or step['tabAfterPrevious']['label'] or step['tabAfterPrevious']['tag']
                    for step in steps
                )),
            }
            result = {
                'dateBeijing': '2026-12-05',
                'study': 'keyboard focus on recipe-dialog and shortage-dialog routes',
                'environment': {'python': sys.version.split()[0], 'playwright': importlib.metadata.version('playwright'),
                                'system': platform.system(), 'release': platform.release(), 'machine': platform.machine(),
                                'browser': browser.version, 'channel': settings.channel or 'chromium',
                                'browserPlugin': 'Browser plugin not available; regular Playwright used'},
                'artifact': {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()},
                'fixture': 'Real released DOM and key input. Synthetic empty or two-serving stock; no private profiles.',
                'summary': summary,
                'sessionHealth': {'pageErrors': 0, 'consoleIssues': 0, 'httpRequests': 0},
                'cases': cases,
            }
            settings.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            print(json.dumps(summary, ensure_ascii=False))
        finally:
            browser.close()


if __name__ == '__main__':
    main()
