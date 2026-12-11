import assert from "node:assert/strict";
import { writeFile } from "node:fs/promises";
import { parseArgs } from "node:util";
import { openRelease } from "../2026-11-19/release.mjs";

const { values: options } = parseArgs({
  options: { html: { type: "string" }, output: { type: "string" } },
});
const release = await openRelease(options.html);
const recipes = release.cookbook.exact;
const ingredients = release.catalog.ingredients;
const servings = 2;
let writes = 0;
const model = release.createModel({
  getItem: () => null,
  setItem: () => { writes++; },
});

function stockFor(first, next, combine) {
  const all = new Set([...Object.keys(first.needs), ...Object.keys(next.needs)]);
  return Object.fromEntries([...all].map((id) => [
    id, { quantity: combine(first.needs[id] ?? 0, next.needs[id] ?? 0) },
  ]));
}

function expectedGaps(chosen, candidate, stock) {
  const gaps = [];
  for (const [id, needed] of Object.entries(candidate.needs)) {
    const reserved = chosen.needs[id] ?? 0;
    const available = Math.max(stock[id].quantity - reserved, 0);
    if (available < needed) gaps.push({ id, needed, reserved, available, shortfall: needed - available });
  }
  return gaps;
}

function checkGaps(actual, expected, pair) {
  assert.equal(actual.gaps.length, expected.length, pair);
  for (let index = 0; index < expected.length; index++) {
    const row = actual.gaps[index];
    for (const [field, value] of Object.entries(expected[index])) {
      assert.equal(row[field], value, pair + " " + field);
    }
    assert.equal(row.estimated, false, pair);
  }
  const withinTwentyPercent = expected.length > 0 &&
    expected.every(({ needed, shortfall }) => shortfall * 5 <= needed);
  assert.equal(actual.small, withinTwentyPercent, pair);
}

const totals = {
  orderedPairs: 0,
  candidateFitsWithoutPlan: 0,
  selectedRecipeStillFits: 0,
  maxQuantityStock: {
    bothCanBePlanned: 0, withinTwentyPercent: 0, beyondTwentyPercent: 0,
    adjustedAndCovered: 0, gapRows: 0,
  },
  summedStock: { bothCanBePlanned: 0 },
};
const examples = {};
const adjustableCases = [];
const shortages = new Map();

for (const chosen of recipes) {
  for (const candidate of recipes) {
    if (chosen.id === candidate.id) continue;
    totals.orderedPairs++;
    const ids = [chosen.id, candidate.id];
    const pair = ids.join(" -> ");
    const maximum = stockFor(chosen, candidate, Math.max);
    const maxBook = { servings, stock: maximum, plan: [] };
    assert.equal(model.assess(maxBook, candidate.id).gaps.length, 0, pair);
    totals.candidateFitsWithoutPlan++;

    maxBook.plan.push(chosen.id);
    assert.equal(model.assess(maxBook, chosen.id).gaps.length, 0, pair);
    totals.selectedRecipeStillFits++;

    const assessment = model.assess(maxBook, candidate.id);
    const expected = expectedGaps(chosen, candidate, maximum);
    checkGaps(assessment, expected, pair);
    const fitStatus = model.planRecipe(maxBook, candidate.id, "fit", assessment.signature);
    if (!expected.length) {
      assert.equal(fitStatus, "", pair);
      assert.deepEqual(maxBook.plan, ids, pair);
      totals.maxQuantityStock.bothCanBePlanned++;
    } else {
      assert.ok(fitStatus, pair);
      assert.deepEqual(maxBook.plan, [chosen.id], pair);
      const bucket = assessment.small ? "withinTwentyPercent" : "beyondTwentyPercent";
      totals.maxQuantityStock[bucket]++;
      totals.maxQuantityStock.gapRows += expected.length;
      for (const gap of expected) {
        shortages.set(gap.id, (shortages.get(gap.id) ?? 0) + 1);
      }
      const example = {
        chosen: { id: chosen.id, name: chosen.name },
        candidate: { id: candidate.id, name: candidate.name },
        gaps: expected.map((row) => ({ ...row, name: ingredients[row.id].name,
          unit: ingredients[row.id].unit, stocked: maximum[row.id].quantity })),
      };
      if (!examples[bucket]) examples[bucket] = example;
      if (chosen.id === "tomato-eggs" && candidate.id === "tomato-egg-soup") examples.tomatoEgg = example;
      if (assessment.small) {
        assert.equal(model.planRecipe(maxBook, candidate.id, "adjust", assessment.signature), "", pair);
        assert.deepEqual(maxBook.plan, ids, pair);
        const adjusted = model.recipeNeeds(maxBook, candidate.id);
        for (const [food, needed] of Object.entries(candidate.needs)) {
          const gap = expected.find(({ id }) => id === food);
          assert.equal(adjusted[food], gap?.available ?? needed, pair);
        }
        assert.ok(model.shopping(maxBook).every(({ shortfall }) => shortfall === 0), pair);
        totals.maxQuantityStock.adjustedAndCovered++;
        adjustableCases.push(example);
      }
    }

    const sumBook = { servings, stock: stockFor(chosen, candidate, (a, b) => a + b), plan: [chosen.id] };
    const summed = model.assess(sumBook, candidate.id);
    assert.equal(summed.gaps.length, 0, pair);
    assert.equal(model.planRecipe(sumBook, candidate.id, "fit", summed.signature), "", pair);
    assert.deepEqual(sumBook.plan, ids, pair);
    assert.ok(model.shopping(sumBook).every(({ shortfall }) => shortfall === 0), pair);
    totals.summedStock.bothCanBePlanned++;
  }
}

assert.equal(writes, 0);
const shortageByIngredient = [...shortages.entries()]
  .map(([id, rows]) => ({ id, name: ingredients[id].name, unit: ingredients[id].unit, rows }))
  .sort((a, b) => b.rows - a.rows || a.id.localeCompare(b.id, "en"));
const result = {
  dateBeijing: "2026-12-11",
  artifact: release.artifact,
  environment: release.environment,
  measuredRecipes: recipes.length,
  servings,
  totals,
  shortageByIngredient,
  examples,
  adjustableCases,
  storageWrites: writes,
};
const output = options.output ?? new URL("./meal-reservations-results.json", import.meta.url);
await writeFile(output, JSON.stringify(result, null, 2) + "\n");
console.log(JSON.stringify(totals));
