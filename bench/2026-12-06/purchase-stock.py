"""Probe synthetic purchases through the public shopping-list interface."""
from copy import deepcopy

from playwright.sync_api import expect, sync_playwright

from browser_study import arguments, identity, launch_context, navigate, snapshot, write_result

FOODS = {
    'tomato': {'name': '番茄', 'unit': '克', 'need': 280, 'extra': 10},
    'egg': {'name': '鸡蛋', 'unit': '个', 'need': 4, 'extra': 1},
}


def stock_record(quantity, priority=False, estimated=False):
    return {'quantity': quantity, 'priority': priority, 'estimated': estimated}


FIXTURES = [
    ('tomato', 'unrecorded', None),
    ('tomato', 'zero', stock_record(0)),
    ('tomato', 'known-partial', stock_record(100, priority=True)),
    ('tomato', 'estimated-partial', stock_record(150, priority=True, estimated=True)),
    ('egg', 'unrecorded', None),
    ('egg', 'zero', stock_record(0)),
    ('egg', 'known-partial', stock_record(2, priority=True)),
]


def shop_row(page, name):
    return page.locator('#shopping-list .shopping-row').filter(
        has=page.get_by_text(name, exact=True))


def require_stock_state(page, target, record):
    food = FOODS[target]
    row = shop_row(page, food['name'])
    gap = food['need'] if record is None else max(food['need'] - record['quantity'], 0)
    approximate = bool(record and record['estimated'])
    if record is None:
        expected = '库存待核对'
    elif gap:
        expected = f"还差{'约' if approximate else ''} {gap:,} {food['unit']}"
    else:
        expected = '估计够用' if approximate else '家里够用'
    expect(row.locator('.shop-status')).to_have_text(expected)
    finish = expect(page.locator('#finish-meal'))
    if gap:
        finish.to_be_disabled()
    else:
        finish.to_be_enabled()
    return {'shortfall': gap, 'status': expected, 'finishEnabled': not gap}


def seed(page, target, record):
    stock = {food: stock_record(item['need']) for food, item in FOODS.items()}
    stock['rice'] = stock_record(500)
    if record is None:
        del stock[target]
    else:
        stock[target] = record
    updated = page.evaluate("""stock => MealModel.update(state => {
        state.mode = 'home';
        state.books.home = {servings: 2, plan: ['tomato-eggs'], stock};
        state.notes = [];
    })""", stock)
    assert updated['saved'] is True, updated
    page.reload(wait_until='load')
    assert snapshot(page)['books']['home']['stock'] == stock


def confirm_empty_stock(page, target):
    name = FOODS[target]['name']
    expect(page.get_by_role('button', name=f'登记买回：{name}', exact=True)).to_have_count(0)
    page.get_by_role('button', name=f'核对库存：{name}', exact=True).tap()
    expect(page.locator('#stock-edit-dialog')).to_be_visible()
    expect(page.locator('#stock-input')).to_have_value('')
    page.locator('#stock-input').fill('0')
    page.locator('#pantry-form button[type=submit]').tap()
    expect(page.locator('#stock-edit-dialog')).to_be_hidden()
    assert snapshot(page)['books']['home']['stock'][target] == stock_record(0)
    navigate(page, 'shop')


def close_gap_in_peer(context, page, entry, target):
    actor = context.new_page()
    actor.goto(entry, wait_until='load')
    payload = {'food': target, 'need': FOODS[target]['need']}
    updated = actor.evaluate("""({food,need}) => MealModel.update(state => {
        state.books.home.stock[food].quantity = need;
    })""", payload)
    assert updated['saved'] is True, updated
    page.wait_for_function("""({food,need}) =>
        MealModel.snapshot().books.home.stock[food].quantity === need
    """, arg=payload)


def run_case(browser, entry, target, fixture_label, initial, scenario):
    food = FOODS[target]
    context, health = launch_context(browser)
    try:
        page = context.new_page()
        page.goto(entry, wait_until='load')
        identity(page, entry)
        seed(page, target, initial)
        navigate(page, 'shop')
        initial_display = require_stock_state(page, target, initial)
        if initial is None:
            confirm_empty_stock(page, target)

        earlier = snapshot(page)
        earlier_record = earlier['books']['home']['stock'][target]
        prefill = require_stock_state(page, target, earlier_record)['shortfall']
        page.get_by_role('button', name=f"登记买回：{food['name']}", exact=True).tap()
        dialog = page.locator('#purchase-dialog')
        expect(dialog).to_be_visible()
        quantity_field = page.locator('#purchase-quantity')
        expect(quantity_field).to_have_value(str(prefill))
        expect(page.locator('#purchase-unit')).to_have_text(food['unit'])
        original_prompt = page.locator('#purchase-context').inner_text()

        entered = {
            'fewer': prefill // 2, 'default': prefill,
            'extra': prefill + food['extra'], 'peer-filled-gap': prefill,
            'zero-input': 0, 'overflow-sum': 100000,
        }[scenario]
        if scenario == 'peer-filled-gap':
            close_gap_in_peer(context, page, entry, target)
            peer_record = snapshot(page)['books']['home']['stock'][target]
            assert peer_record == {**earlier_record, 'quantity': food['need']}
            require_stock_state(page, target, peer_record)
            expect(dialog).to_be_visible()
            expect(quantity_field).to_have_value(str(prefill))
            expect(page.locator('#purchase-context')).to_have_text(original_prompt)
        elif scenario != 'default':
            quantity_field.fill(str(entered))

        before_submit = snapshot(page)
        base = before_submit['books']['home']['stock'][target]
        before_validity = quantity_field.evaluate("""el => ({
            valid: el.validity.valid,
            rangeUnderflow: el.validity.rangeUnderflow,
        })""")
        page.locator('#purchase-form button[type=submit]').tap()

        expected_state = deepcopy(before_submit)
        expected_record = expected_state['books']['home']['stock'][target]
        rejected = scenario in ('zero-input', 'overflow-sum')
        reason = ''
        if scenario == 'zero-input':
            assert before_validity == {'valid': False, 'rangeUnderflow': True}
            expect(dialog).to_be_visible()
            reason = 'number-min'
        elif scenario == 'overflow-sum':
            assert before_validity['valid']
            page.wait_for_function("() => document.querySelector('#purchase-quantity').validity.customError")
            expect(dialog).to_be_visible()
            assert '合计库存超过' in quantity_field.evaluate("el => el.validationMessage")
            reason = 'combined-limit'
        else:
            assert before_validity['valid']
            expect(dialog).to_be_hidden()
            expected_record['quantity'] += entered

        assert snapshot(page) == expected_state
        assert page.evaluate("MealModel.snapshot()") == expected_state
        display = require_stock_state(page, target, expected_record)
        page.reload(wait_until='load')
        expect(page.locator('#view-shop')).to_be_visible()
        assert page.evaluate("MealModel.snapshot()") == expected_state
        assert require_stock_state(page, target, expected_record) == display
        assert not any(health.values()), health
        return {
            'viewportCssPx': [390, 844], 'recipe': 'tomato-eggs', 'servings': 2,
            'food': target, 'unit': food['unit'], 'needed': food['need'],
            'fixture': fixture_label, 'scenario': scenario,
            'initialStock': initial, 'initialList': initial_display, 'prefilledAtOpen': prefill,
            'promptAtOpen': original_prompt, 'requestedPurchase': entered,
            'stockBeforeSubmit': base, 'accepted': not rejected, 'deniedBy': reason,
            'stockAfterReload': expected_record, 'shoppingAfterReload': display,
            'health': health,
        }
    finally:
        context.close()


def main():
    args = arguments('purchase-stock')
    entry = args.html.resolve().as_uri()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=args.channel)
        try:
            cases = [run_case(browser, entry, target, label, initial, scenario)
                     for target, label, initial in FIXTURES
                     for scenario in ('fewer', 'default', 'extra')]
            cases.extend(run_case(browser, entry, target, label, initial, 'peer-filled-gap')
                         for target, label, initial in FIXTURES
                         if label in ('known-partial', 'estimated-partial'))
            cases.extend(run_case(browser, entry, 'tomato', 'known-partial',
                                  stock_record(100, priority=True), scenario)
                         for scenario in ('zero-input', 'overflow-sum'))
            write_result(args, browser, cases)
        finally:
            browser.close()


if __name__ == '__main__':
    main()
