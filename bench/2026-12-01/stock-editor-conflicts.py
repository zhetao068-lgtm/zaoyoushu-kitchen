"""Deterministic two-tab schedules for the public pantry editor; no real user records."""
from copy import deepcopy
from playwright.sync_api import expect, sync_playwright
from browser_common import (arguments, identity, launch_context, navigate,
                            screenshot, snapshot, write_result)

SCENARIOS = ['unchanged', 'other-food', 'quantity', 'priority', 'estimated',
             'property-order', 'omitted-false-flags', 'change-and-restore',
             'delete', 'servings', 'mode']
BLOCKED = {'quantity', 'priority', 'estimated', 'property-order', 'omitted-false-flags', 'delete'}


def open_editor(page, name):
    page.get_by_role('button', name='编辑：' + name, exact=True).tap()
    expect(page.locator('#stock-edit-dialog')).to_be_visible()


def save_editor(page, value):
    page.locator('#stock-input').fill(str(value))
    page.locator('#pantry-form button[type=submit]').tap()


def main():
    args = arguments('stock-editor-conflicts')
    entry = args.html.resolve().as_uri()
    rows = []
    foods = [('tomato', 200, 240), ('egg', 6, 8), ('firm-tofu', 300, 360)]
    with sync_playwright() as p:
        browser = p.chromium.launch(**({'channel': args.channel} if args.channel else {}))
        try:
            for food, initial, proposed in foods:
                for scenario in SCENARIOS:
                    context, health = launch_context(browser)
                    try:
                        editor = context.new_page()
                        editor.goto(entry, wait_until='load')
                        identity(editor, entry)
                        setup = editor.evaluate("""async ({food,initial,scenario})=>{
                          const r=await MealModel.update(s=>{s.mode='home';s.notes=[];
                            s.books.home={servings:2,plan:[],stock:{
                              [food]:scenario==='omitted-false-flags'?{quantity:initial}:
                                {quantity:initial,priority:false,estimated:false},
                              rice:{quantity:500,priority:false,estimated:false}}};});
                          return {saved:r.saved,name:MealCatalog.ingredients[food].name,unit:MealCatalog.ingredients[food].unit};
                        }""", {'food': food, 'initial': initial, 'scenario': scenario})
                        assert setup['saved'] is True
                        editor.reload(wait_until='load')
                        actor = context.new_page()
                        actor.goto(entry, wait_until='load')
                        navigate(editor, 'pantry')
                        open_editor(editor, setup['name'])
                        editor.locator('#stock-input').fill(str(proposed))
                        before = snapshot(editor)
                        actor_result = actor.evaluate("""async ({food,scenario,initial})=>{
                          const mutate=await MealModel.update(s=>{
                            const stock=s.books.home.stock,r=stock[food];
                            if(scenario==='other-food')stock.rice.quantity=700;
                            if(scenario==='quantity')r.quantity=initial+10;
                            if(scenario==='priority')r.priority=true;
                            if(scenario==='estimated')r.estimated=true;
                            if(scenario==='property-order')stock[food]={estimated:false,priority:false,quantity:initial};
                            if(scenario==='omitted-false-flags')stock[food]={quantity:initial,priority:false,estimated:false};
                            if(scenario==='change-and-restore')r.quantity=initial+10;
                            if(scenario==='delete')delete stock[food];
                            if(scenario==='servings')s.books.home.servings=3;
                            if(scenario==='mode')s.mode='demo';
                          });
                          if(scenario==='change-and-restore'){
                            const restored=await MealModel.update(s=>{s.books.home.stock[food].quantity=initial;});
                            if(!restored.saved)throw Error('Synthetic restore was not saved');
                          }
                          return {saved:mutate.saved,state:JSON.parse(localStorage.getItem(MealModel.key))};
                        }""", {'food': food, 'scenario': scenario, 'initial': initial})
                        assert actor_result['saved'] is True
                        peer = actor_result['state']
                        editor.wait_for_function('s=>JSON.stringify(MealModel.snapshot())===JSON.stringify(s)', arg=peer)
                        retry = None
                        if scenario == 'mode':
                            expect(editor.locator('#stock-edit-dialog')).not_to_be_visible()
                            expected, outcome = peer, 'auto-closed-on-mode-change'
                            observed_error = ''
                            retained = None
                        elif scenario in BLOCKED:
                            expect(editor.locator('#stock-edit-dialog')).to_be_visible()
                            assert editor.locator('#stock-input').input_value() == str(proposed)
                            editor.locator('#pantry-form button[type=submit]').tap()
                            expect(editor.locator('#stock-edit-error')).to_have_text('这项库存已变化，请关闭后重新打开。')
                            expected, outcome = peer, 'rejected-record-changed'
                            observed_error = editor.locator('#stock-edit-error').inner_text()
                            retained = editor.locator('#stock-input').input_value()
                            assert snapshot(editor) == expected
                            if scenario == 'quantity':
                                editor.locator('#stock-edit-dialog [data-close]').tap()
                                open_editor(editor, setup['name'])
                                assert editor.locator('#stock-input').input_value() == str(initial + 10)
                                save_editor(editor, proposed)
                                expect(editor.locator('#stock-edit-dialog')).not_to_be_visible()
                                expected = deepcopy(peer)
                                expected['books']['home']['stock'][food] = {'quantity': proposed, 'priority': False, 'estimated': False}
                                retry = {'reopenedQuantity': initial+10, 'savedQuantity': proposed, 'accepted': True}
                        else:
                            save_editor(editor, proposed)
                            expect(editor.locator('#stock-edit-dialog')).not_to_be_visible()
                            expected = deepcopy(peer)
                            expected['books']['home']['stock'][food] = {'quantity': proposed, 'priority': False, 'estimated': False}
                            outcome, observed_error, retained = 'accepted', '', None
                        assert snapshot(editor) == expected
                        actor.wait_for_function('s=>JSON.stringify(MealModel.snapshot())===JSON.stringify(s)', arg=expected)
                        assert snapshot(actor) == expected
                        if food == 'tomato' and scenario == 'property-order':
                            screenshot(editor, args, 'stock-property-order-rejection')
                        for page in [editor, actor]:
                            page.reload(wait_until='load')
                            assert snapshot(page) == expected
                            assert page.evaluate('JSON.parse(JSON.stringify(MealModel.snapshot()))') == expected
                        assert not any(health.values()), health
                        rows.append({'food': food, 'unit': setup['unit'], 'scenario': scenario,
                                     'initialQuantity': initial, 'proposedQuantity': proposed, 'outcome': outcome,
                                     'errorText': observed_error, 'oldInputRetained': retained, 'retry': retry,
                                     'before': before, 'peerBeforeSave': peer, 'final': expected,
                                     'bothTabsAndReloadMatched': True})
                    finally:
                        context.close()
            counts = {k: sum(r['outcome'] == k for r in rows) for k in
                      ['accepted', 'rejected-record-changed', 'auto-closed-on-mode-change']}
            result = write_result(args, browser, study='stock-editor-conflicts',
                                  viewport={'width': 390, 'height': 844}, cases=rows, caseCount=len(rows),
                                  outcomes=counts, successfulReopenRetries=sum(r['retry'] is not None for r in rows),
                                  health={'pageErrors': [], 'consoleIssues': [], 'httpRequests': []},
                                  limitation='Two-tab sequential schedules, available storage and installed browser; not arbitrary concurrency or physical-phone coverage.')
            print({'caseCount': len(rows), 'outcomes': counts, 'browser': result['environment']['browser']})
        finally:
            browser.close()


if __name__ == '__main__':
    main()
