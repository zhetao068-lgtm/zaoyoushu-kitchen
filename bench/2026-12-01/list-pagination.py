"""Observe real list handlers; titles, rather than hidden recipe IDs, are the DOM oracle."""
from playwright.sync_api import expect, sync_playwright
from browser_common import (arguments, digest, identity, launch_context, navigate,
                            screenshot, snapshot, write_result)


def oracle(page):
    return page.evaluate("""() => {
      const state=MealModel.snapshot(),book=state.books[state.mode];
      const ready=new Set(MealModel.searchRecipes(book,'','all').filter(x=>x.fits).map(x=>x.recipe.id));
      const scope=document.querySelector('[data-library-scope][aria-pressed=true]').dataset.libraryScope;
      return Cookbook.search(book.stock,ready,document.getElementById('library-search').value.trim(),
        document.getElementById('library-category').value,scope).map(x=>x.recipe.name);
    }""")


def names(page):
    return page.locator('#library-list article.library-row h2').all_text_contents()


def check(page, expected, limit):
    actual = names(page)
    assert actual == expected[:limit], (len(actual), len(expected), limit)
    more = page.locator('#library-more')
    assert more.is_visible() == (len(expected) > limit)
    if more.is_visible():
        assert more.inner_text() == f'显示更多菜谱（还有 {len(expected) - limit} 条）'
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    return {'count': len(actual), 'orderedTitlesSha256': digest(actual),
            'moreVisible': more.is_visible()}


def more(page):
    # Actual public click handler, programmatically invoked to avoid scrolling hundreds of times.
    page.locator('#library-more').evaluate('(button) => button.click()')


def reset(page):
    page.reload(wait_until='load')
    expect(page.locator('#view-library')).to_be_visible()


def main():
    args = arguments('list-pagination')
    entry = args.html.resolve().as_uri()
    cases, transitions, checks = [], [], 0
    viewports = [(320, 568), (390, 844), (430, 932)]
    with sync_playwright() as p:
        browser = p.chromium.launch(**({'channel': args.channel} if args.channel else {}))
        try:
            for width, height in viewports:
                context, health = launch_context(browser, width, height)
                try:
                    page = context.new_page()
                    page.goto(entry, wait_until='load')
                    identity(page, entry)
                    assert page.evaluate("""async()=>{
                      const r=await MealModel.update(s=>{s.mode='home';s.notes=[];
                        s.books.home={servings:2,plan:[],stock:Object.fromEntries(
                          Object.keys(MealCatalog.ingredients).map(k=>[k,{quantity:100000}]))};});
                      return r.saved;
                    }""") is True
                    reset(page)
                    baseline = snapshot(page)
                    for scenario in ['all', 'egg-query', 'ready', 'quick', 'meatless', 'no-match']:
                        reset(page)
                        if scenario == 'egg-query':
                            page.locator('#library-search').fill('鸡蛋')
                        elif scenario in {'ready', 'quick'}:
                            page.locator('[data-library-scope=' + scenario + ']').tap()
                        elif scenario == 'meatless':
                            page.locator('#library-category').select_option('meatless')
                        elif scenario == 'no-match':
                            page.locator('#library-search').fill('合成不存在菜名98765')
                        expected = oracle(page)
                        limit, batches = 12, []
                        while True:
                            batches.append(check(page, expected, limit))
                            checks += 1
                            if not page.locator('#library-more').is_visible():
                                break
                            more(page)
                            limit += 12
                        assert names(page) == expected
                        assert snapshot(page) == baseline
                        cases.append({'viewport': {'width': width, 'height': height}, 'scenario': scenario,
                                      'totalTitles': len(expected), 'distinctRawTitles': len(set(expected)),
                                      'orderedTitlesSha256': digest(expected), 'loadMoreClicks': len(batches)-1,
                                      'prefixChecks': batches, 'storageUnchanged': True})
                    # One transition sequence per viewport tests when the prefix limit is invalidated.
                    reset(page)
                    more(page)
                    check(page, oracle(page), 24)
                    page.locator('[data-library-scope=quick]').tap()
                    check(page, oracle(page), 12)
                    transitions.append({'width': width, 'action': 'scope-change', 'limit': 12})
                    more(page)
                    page.locator('#library-category').select_option('meatless')
                    check(page, oracle(page), 12)
                    transitions.append({'width': width, 'action': 'category-change', 'limit': 12})
                    page.locator('#library-search').fill('鸡蛋')
                    assert page.locator('#library-category').input_value() == ''
                    expect(page.locator('[data-library-scope=all]')).to_have_attribute('aria-pressed', 'true')
                    check(page, oracle(page), 12)
                    transitions.append({'width': width, 'action': 'new-query-clears-category-and-scope', 'limit': 12})
                    more(page)
                    check(page, oracle(page), 24)
                    page.locator('#library-search').fill(' 鸡蛋 ')
                    check(page, oracle(page), 24)
                    transitions.append({'width': width, 'action': 'trim-equivalent-query', 'limit': 24})
                    old_names = names(page)
                    page.locator('#library-search').evaluate("""el=>{
                      el.value='fanqie';el.dispatchEvent(new InputEvent('input',{bubbles:true,isComposing:true}));
                    }""")
                    assert names(page) == old_names
                    page.locator('#library-search').evaluate("""el=>{
                      el.value='番茄';el.dispatchEvent(new CompositionEvent('compositionend',{bubbles:true,data:'番茄'}));
                    }""")
                    check(page, oracle(page), 12)
                    transitions.append({'width': width, 'action': 'synthetic-composition-deferred-then-committed',
                                        'unchangedDuringComposition': True, 'committedLimit': 12})
                    page.locator('#clear-search').tap()
                    check(page, oracle(page), 12)
                    transitions.append({'width': width, 'action': 'clear-search', 'limit': 12})
                    more(page)
                    expanded = names(page)
                    navigate(page, 'pantry')
                    navigate(page, 'library')
                    assert names(page) == expanded
                    check(page, oracle(page), 24)
                    transitions.append({'width': width, 'action': 'leave-and-return', 'limit': 24})
                    if width == 390:
                        screenshot(page, args, 'pagination-24-titles')
                    reset(page)
                    check(page, oracle(page), 12)
                    transitions.append({'width': width, 'action': 'reload', 'limit': 12})
                    assert snapshot(page) == baseline
                    assert not any(health.values()), health
                finally:
                    context.close()
            result = write_result(args, browser, study='ordered-title-pagination', viewports=viewports,
                                  fixture='Home, two servings, empty plan, all 47 ingredients at 100000 native units.',
                                  cases=cases, transitions=transitions, completeListCases=len(cases),
                                  prefixChecks=checks, transitionChecks=len(transitions),
                                  health={'pageErrors': [], 'consoleIssues': [], 'httpRequests': []},
                                  oracle='Exact ordered raw-title sequences from the real Cookbook.search, not hidden IDs.',
                                  limitations=['Programmatic load-more clicks do not test pointer hit areas.',
                                               'Synthetic composition events do not test an installed phone IME.',
                                               'Same-name, same-type record identity is not visible in these DOM assertions.'])
            print({'completeListCases': len(cases), 'prefixChecks': checks,
                   'transitionChecks': len(transitions), 'browser': result['environment']['browser']})
        finally:
            browser.close()


if __name__ == '__main__':
    main()
