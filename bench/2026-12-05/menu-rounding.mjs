import assert from 'node:assert/strict';
import { writeFile } from 'node:fs/promises';
import { parseArgs } from 'node:util';
import { openRelease } from '../2026-11-19/release.mjs';

const { values: options } = parseArgs({ options: {
  html: { type: 'string' },
  output: { type: 'string' },
} });
const { artifact, catalog, cookbook, createModel, environment } = await openRelease(options.html);
let storageWrites = 0;
const model = createModel({
  getItem() { return null; },
  setItem() {
    storageWrites++;
    throw new Error('The study uses only in-memory books');
  },
});
const recipes = cookbook.exact;
assert.equal(new Set(recipes.map(recipe => recipe.id)).size, recipes.length);
const ingredients = catalog.ingredients;

function roundHalf(numerator) {
  assert.ok(Number.isSafeInteger(numerator) && numerator >= 0);
  return (numerator + numerator % 2) / 2;
}

function checkFinished(book) {
  assert.equal(model.finish(book), '');
  assert.equal(book.plan.length, 0);
  assert.ok(Object.values(book.stock).every(item => item.quantity === 0));
}

function counts() {
  return {
    menuPairs: 0,
    menuPairsWithSharedIngredient: 0,
    comparedShoppingItems: 0,
    sharedIngredientItems: 0,
    affectedMenus: 0,
    affectedMenusByUnit: { '克': 0, '个': 0 },
    extraUnitsByUnit: { '克': 0, '个': 0 },
    adjustedItemCountHistogram: {},
    pooledStockFinishAccepted: 0,
    pooledStockFinishRejected: 0,
    exactAppStockFinishAcceptedAfterTopUp: 0,
  };
}

const totals = counts();
const byServing = [];
const byIngredient = new Map();
const examples = { '克': null, '个': null, mostChangedItems: null };

for (let servings = 1; servings <= 8; servings++) {
  const summary = counts();
  for (let left = 0; left < recipes.length; left++) {
    const first = recipes[left];
    for (const second of recipes.slice(left + 1)) {
      const plan = [first.id, second.id];
      const reference = new Map();
      const stock = {};
      const changed = [];
      let shared = 0;
      for (const food of new Set([...Object.keys(first.needs), ...Object.keys(second.needs)])) {
        const a = first.needs[food] ?? 0;
        const b = second.needs[food] ?? 0;
        const split = roundHalf(a * servings) + roundHalf(b * servings);
        const pooled = roundHalf((a + b) * servings);
        assert.ok(split > 0 && split <= model.maxQuantity);
        const extra = split - pooled;
        assert.equal(extra, Number(a % 2 === 1 && b % 2 === 1 && servings % 2 === 1));
        const unit = ingredients[food].unit;
        assert.ok(unit === '克' || unit === '个');
        reference.set(food, { split, pooled, extra });
        stock[food] = { quantity: pooled };
        if (a > 0 && b > 0) shared++;
        if (extra) {
          changed.push({ food, name: ingredients[food].name, unit, baseAmounts: [a, b],
            perDishRounded: [roundHalf(a * servings), roundHalf(b * servings)], split, pooled, extra });
          byIngredient.set(food, (byIngredient.get(food) ?? 0) + 1);
        }
      }

      const book = { servings, plan: [...plan], stock };
      const listed = model.shopping(book);
      assert.equal(listed.length, reference.size);
      assert.equal(new Set(Array.from(listed, item => item.id)).size, reference.size);
      for (const item of listed) {
        const expected = reference.get(item.id);
        assert.ok(expected, 'Unexpected ingredient in the actual shopping list');
        assert.equal(item.needed, expected.split);
        assert.equal(item.available, expected.pooled);
        assert.equal(item.shortfall, expected.extra);
      }

      const changedUnits = new Set(changed.map(item => item.unit));
      for (const aggregate of [summary, totals]) {
        aggregate.menuPairs++;
        aggregate.menuPairsWithSharedIngredient += Number(shared > 0);
        aggregate.comparedShoppingItems += listed.length;
        aggregate.sharedIngredientItems += shared;
        aggregate.affectedMenus += Number(changed.length > 0);
        for (const unit of changedUnits) aggregate.affectedMenusByUnit[unit]++;
        for (const item of changed) aggregate.extraUnitsByUnit[item.unit] += item.extra;
        const histogram = aggregate.adjustedItemCountHistogram;
        histogram[changed.length] = (histogram[changed.length] ?? 0) + 1;
      }

      if (changed.length === 0) {
        checkFinished(book);
        summary.pooledStockFinishAccepted++;
        totals.pooledStockFinishAccepted++;
        continue;
      }

      const beforeFinish = JSON.stringify(book);
      assert.equal(model.finish(book), '还有食材需要补齐或核对。');
      assert.equal(JSON.stringify(book), beforeFinish);
      summary.pooledStockFinishRejected++;
      totals.pooledStockFinishRejected++;

      const example = {
        servings,
        recipes: [{ id: first.id, name: first.name }, { id: second.id, name: second.name }],
        changed,
      };
      for (const unit of changedUnits) examples[unit] ??= example;
      if (!examples.mostChangedItems || changed.length > examples.mostChangedItems.changed.length) {
        examples.mostChangedItems = example;
      }

      for (const item of changed) book.stock[item.food].quantity += item.extra;
      checkFinished(book);
      summary.exactAppStockFinishAcceptedAfterTopUp++;
      totals.exactAppStockFinishAcceptedAfterTopUp++;
    }
  }
  byServing.push({ servings, ...summary });
}

assert.equal(storageWrites, 0);
const result = {
  dateBeijing: '2026-12-05',
  study: 'per-recipe versus pooled rounding for two-dish shopping',
  artifact,
  environment,
  recipeCount: recipes.length,
  distinctUnorderedMenuPairs: recipes.length * (recipes.length - 1) / 2,
  fixture: 'All distinct unordered recipe pairs, 1 through 8 servings, no saved adjustments. Synthetic stock exactly matches ceil of the pooled scaled quantity for each food.',
  units: { '克': 'gram', '个': 'piece' },
  totals,
  byServing,
  byIngredient: [...byIngredient].map(([id, changedItems]) => ({
    id, name: ingredients[id].name, unit: ingredients[id].unit, changedItems,
  })).sort((a, b) => b.changedItems - a.changedItems || a.id.localeCompare(b.id, 'en')),
  examples,
  storageWrites,
};
await writeFile(options.output ?? new URL('./menu-rounding-results.json', import.meta.url),
  JSON.stringify(result, null, 2) + '\n', 'utf8');
console.log(JSON.stringify({ ...totals, examples }));
