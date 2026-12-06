"""Observe recipe-list updates at controlled text-composition boundaries."""
from playwright.sync_api import expect, sync_playwright

from browser_study import arguments, identity, launch_context, write_result

VIEWPORTS = [(320, 568), (390, 844)]
# The draft input values and event sequences are synthetic.
QUERIES = [
    ('番茄', 'jidan', '鸡蛋', '素菜和蛋豆'),
    ('鸡蛋', 'tudou', '土豆', '汤粥'),
    ('豆腐', '豆', '番茄', '素菜和蛋豆'),
]
SCHEDULES = ['ordinary', 'end-and-input', 'unrelated-key', 'book-key', 'restore-original']
NEUTRAL_KEY = 'search-composition-study:control'


def read_view(page):
    return page.evaluate("""() => {
        const state = window.studyComposition;
        const list = document.querySelector('#library-list');
        return {
            field: document.querySelector('#library-search').value,
            status: document.querySelector('#library-total').textContent,
            scope: document.querySelector('[data-library-scope][aria-pressed=true]').dataset.libraryScope,
            category: document.querySelector('#library-category').value,
            titles: Array.from(list.querySelectorAll('h2'), h => h.textContent),
            listMutations: state.mutations,
            storageKeys: state.keys.slice(),
        };
    }""")


def result_view(trace):
    return [trace[key] for key in ('status', 'scope', 'category', 'titles')]


def composing(field, draft):
    field.evaluate("""(el, draft) => {
        el.dispatchEvent(new CompositionEvent('compositionstart', {bubbles:true}));
        el.value = draft;
        el.dispatchEvent(new CompositionEvent('compositionupdate', {bubbles:true, data:draft}));
        el.dispatchEvent(new InputEvent('input', {
            bubbles:true, data:draft, inputType:'insertCompositionText', isComposing:true,
        }));
    }""", draft)


def end_composition(field, text, cancelled=False):
    field.evaluate("""(el, {text, cancelled}) => {
        el.value = text;
        el.dispatchEvent(new CompositionEvent('compositionend', {
            bubbles:true, data:cancelled ? '' : text,
        }));
    }""", {'text': text, 'cancelled': cancelled})


def ordinary_input(field, text):
    field.evaluate("""(el, text) => {
        el.value = text;
        el.dispatchEvent(new InputEvent('input', {bubbles:true, data:text, inputType:'insertText'}));
    }""", text)


def peer_write(context, page, entry, schedule):
    peer = context.new_page()
    peer.goto(entry, wait_until='load')
    if schedule == 'book-key':
        result = peer.evaluate("""async () => {
            const updated = await MealModel.update(state => {
                // Change only the inactive demo book, so home rankings have the same stock.
                state.books.demo.stock.rice.quantity = 501;
            });
            return {key: MealModel.key, saved: updated.saved};
        }""")
        assert result['saved'] is True, result
        key = result['key']
    else:
        key = NEUTRAL_KEY
        peer.evaluate("(key) => localStorage.setItem(key, '1')", key)
    page.wait_for_function("key => window.studyComposition.keys.includes(key)", arg=key)
    if schedule == 'book-key':
        assert page.evaluate("MealModel.snapshot().books.demo.stock.rice.quantity") == 501
    return key


def run_case(browser, entry, width, height, query, schedule):
    before, draft, final, category = query
    context, health = launch_context(browser, width, height)
    try:
        page = context.new_page()
        page.goto(entry, wait_until='load')
        identity(page, entry)
        field = page.locator('#library-search')
        field.fill(before)
        page.locator('[data-library-scope=quick]').tap()
        page.locator('#library-category').select_option(category)
        expect(page.locator('#library-list h2').first).to_be_visible()
        field.focus()
        page.evaluate("""() => {
            const state = window.studyComposition = {mutations: 0, keys: []};
            const observer = new MutationObserver(records => state.mutations += records.length);
            observer.observe(document.querySelector('#library-list'), {childList: true});
            window.addEventListener('storage', event => state.keys.push(event.key));
        }""")

        assert page.evaluate("MealModel.snapshot().mode") == 'home'
        assert page.evaluate("innerWidth") == width
        trace = {'start': read_view(page)}
        start = trace['start']
        assert start['field'] == before and start['scope'] == 'quick' and start['category'] == category
        if schedule == 'ordinary':
            ordinary_input(field, final)
        else:
            composing(field, draft)
            pending = trace['composingInput'] = read_view(page)
            assert pending['field'] == draft
            assert result_view(pending) == result_view(start) and pending['listMutations'] == 0

            if schedule in ('unrelated-key', 'book-key'):
                key = peer_write(context, page, entry, schedule)
                after_peer = trace['afterPeerWrite'] = read_view(page)
                assert after_peer['storageKeys'] == [key]
                assert after_peer['field'] == draft and after_peer['scope'] == 'quick'
                assert after_peer['category'] == category
                if schedule == 'book-key':
                    assert after_peer['listMutations'] == 1
                    assert result_view(after_peer) != result_view(start)
                else:
                    assert after_peer['listMutations'] == 0
                    assert result_view(after_peer) == result_view(start)

            restored = schedule == 'restore-original'
            end_composition(field, before if restored else final, cancelled=restored)

        settled = trace['settled'] = read_view(page)
        assert settled['listMutations'] == (2 if schedule == 'book-key' else 1)
        if schedule == 'restore-original':
            assert settled['field'] == before and result_view(settled) == result_view(start)
        else:
            assert settled['field'] == final and settled['scope'] == 'all' and settled['category'] == ''
        if schedule == 'end-and-input':
            ordinary_input(field, final)
            following = trace['afterSameValueInput'] = read_view(page)
            assert following['listMutations'] == 2 and result_view(following) == result_view(settled)

        assert not any(health.values()), health
        return {
            'viewportCssPx': [width, height], 'schedule': schedule,
            'initialQuery': before, 'syntheticDraft': draft, 'targetQuery': final,
            'trace': trace, 'health': health,
        }
    finally:
        context.close()


def main():
    args = arguments('search-composition')
    entry = args.html.resolve().as_uri()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=args.channel)
        try:
            cases = [run_case(browser, entry, width, height, query, schedule)
                     for width, height in VIEWPORTS
                     for query in QUERIES
                     for schedule in SCHEDULES]
            baselines = {
                (tuple(case['viewportCssPx']), case['initialQuery']): result_view(case['trace']['settled'])
                for case in cases if case['schedule'] == 'ordinary'
            }
            for case in cases:
                if case['schedule'] != 'restore-original':
                    key = (tuple(case['viewportCssPx']), case['initialQuery'])
                    assert result_view(case['trace']['settled']) == baselines[key]
            write_result(args, browser, cases)
        finally:
            browser.close()


if __name__ == '__main__':
    main()
