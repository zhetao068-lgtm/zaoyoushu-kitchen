import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {openRelease} from '../2026-11-19/release.mjs';

const options=process.argv.slice(2);
function arg(name,fallback){const i=options.indexOf(name);return i<0?fallback:options[i+1];}
const release=await openRelease(arg('--html',undefined));
let writes=0;
const model=release.createModel({getItem(){return null;},setItem(){writes++;throw Error('This pure-model study must not write storage');}});
const foods=Object.keys(release.catalog.ingredients);
const recipes=release.cookbook.exact;
const clone=x=>JSON.parse(JSON.stringify(x));
const ids=rows=>Array.from(rows,r=>r.recipe.id);
const hash=x=>createHash('sha256').update(JSON.stringify(x)).digest('hex');
const rows=[];
const totals={pairedBooks:0,recipeRowComparisons:0,affectedRecipeRows:0,shoppingItemComparisons:0,
  distinctAssessmentSignatures:0,blockedFinishPairs:0,modelOrderEqualPairs:0,cookbookOrderEqualPairs:0,suggestionEqualPairs:0};
for(const target of [...foods,null]){
  for(let servings=1;servings<=8;servings++){
    const ample=Object.fromEntries(foods.map(id=>[id,{quantity:100000}]));
    const absent={servings,plan:[],stock:target?clone(ample):{}};
    const zero=clone(absent);
    if(target){delete absent.stock[target];zero.stock[target]={quantity:0};}
    else zero.stock=Object.fromEntries(foods.map(id=>[id,{quantity:0}]));
    const a=Array.from(model.searchRecipes(absent,'','all'));
    const b=Array.from(model.searchRecipes(zero,'','all'));
    assert.equal(a.length,recipes.length);
    assert.equal(b.length,recipes.length);
    assert.equal(JSON.stringify(ids(a)),JSON.stringify(ids(b)));
    const byId=new Map(b.map(r=>[r.recipe.id,r]));
    let affected=0,itemsCompared=0;
    let example=null;
    for(const first of a){
      const second=byId.get(first.recipe.id);
      const needs=model.scaleRecipe(first.recipe,servings);
      const changed=Object.keys(needs).filter(id=>target===null||id===target);
      const count=changed.length;
      for(const field of ['fits','near','estimated','useFirst','matches','meatFree'])assert.equal(first[field],second[field]);
      assert.equal(first.missing+first.unknown,second.missing+second.unknown);
      assert.equal(first.unknown-second.unknown,count);
      assert.equal(second.missing-first.missing,count);
      totals.recipeRowComparisons++;
      if(!count)continue;
      affected++;
      assert.equal(first.fits,false);
      assert.equal(first.near,false);
      const planA={...absent,plan:[first.recipe.id]},planB={...zero,plan:[first.recipe.id]};
      const supplyA=clone(model.shopping(planA)),supplyB=clone(model.shopping(planB));
      assert.equal(supplyA.length,supplyB.length);
      for(let i=0;i<supplyA.length;i++){
        const x=supplyA[i],y=supplyB[i];
        assert.equal(x.id,y.id);assert.equal(x.needed,y.needed);assert.equal(x.shortfall,y.shortfall);
        assert.equal(x.estimated,y.estimated);
        if(changed.includes(x.id)){assert.equal(x.available,null);assert.equal(y.available,0);}
        else assert.equal(x.available,y.available);
        itemsCompared++;
      }
      const checkA=model.assess(planA,first.recipe.id),checkB=model.assess(planB,first.recipe.id);
      assert.equal(checkA.small,false);assert.equal(checkB.small,false);
      assert.notEqual(checkA.signature,checkB.signature);
      totals.distinctAssessmentSignatures++;
      const finishA=clone(planA),finishB=clone(planB);
      assert.equal(model.finish(finishA),'还有食材需要补齐或核对。');
      assert.equal(model.finish(finishB),'还有食材需要补齐或核对。');
      assert.equal(JSON.stringify(finishA),JSON.stringify(planA));
      assert.equal(JSON.stringify(finishB),JSON.stringify(planB));
      totals.blockedFinishPairs++;
      if(!example)example={recipeId:first.recipe.id,name:first.recipe.name,
        rowAbsent:{missing:first.missing,unknown:first.unknown},rowZero:{missing:second.missing,unknown:second.unknown},
        changedSupply:supplyA.filter(x=>changed.includes(x.id)).map(x=>({id:x.id,
          unit:release.catalog.ingredients[x.id].unit,needed:x.needed,shortfall:x.shortfall,
          absentAvailable:null,zeroAvailable:0}))};
    }
    const readyA=new Set(a.filter(r=>r.fits).map(r=>r.recipe.id));
    const readyB=new Set(b.filter(r=>r.fits).map(r=>r.recipe.id));
    const fullA=ids(release.cookbook.search(absent.stock,readyA,'','','all'));
    const fullB=ids(release.cookbook.search(zero.stock,readyB,'','','all'));
    assert.equal(JSON.stringify(fullA),JSON.stringify(fullB));
    const suggestionA=clone(model.suggestMeal(absent)),suggestionB=clone(model.suggestMeal(zero));
    assert.equal(JSON.stringify(suggestionA),JSON.stringify(suggestionB));
    rows.push({target:target??'all-ingredients',unit:target?release.catalog.ingredients[target].unit:null,
      servings,affectedRecipeRows:affected,shoppingItemComparisons:itemsCompared,
      modelOrderSha256:hash(ids(a)),cookbookOrderSha256:hash(fullA),suggestedRecipeIds:suggestionA,example});
    totals.pairedBooks++;totals.affectedRecipeRows+=affected;totals.shoppingItemComparisons+=itemsCompared;
    totals.modelOrderEqualPairs++;totals.cookbookOrderEqualPairs++;totals.suggestionEqualPairs++;
  }
}
assert.equal(writes,0);
const result={dateBeijing:'2026-12-04',study:'absent-versus-explicit-zero',artifact:release.artifact,
  environment:release.environment,ingredientCount:foods.length,exactRecipeCount:recipes.length,
  recipeIngredientIncidences:recipes.reduce((n,r)=>n+Object.keys(r.needs).length,0),
  totalIndexedRecipes:release.cookbook.entries.length+release.cookbook.sites.size+release.cookbook.shared.size,
  fixture:'For a single target, all other known foods contain 100000 native units; all-target controls contain no records versus explicit zero records. Empty plans; servings 1..8; no priority, estimate, or adjustment flags.',
  totals,storageWrites:writes,cases:rows,
  limitations:['Pure public model and search functions, not rendered labels or physical phones.',
    'Zero and absent availability share a numeric shortage here, not the same information state.',
    'No concurrent edits, estimates, saved adjustments, real household records, or subjective food-quality claims.']};
const output=arg('--output',fileURLToPath(new URL('./unknown-zero-results.json',import.meta.url)));
await writeFile(output,JSON.stringify(result,null,2)+'\n','utf8');
console.log(JSON.stringify({ingredients:foods.length,recipes:recipes.length,incidences:result.recipeIngredientIncidences,...totals,environment:release.environment}));
