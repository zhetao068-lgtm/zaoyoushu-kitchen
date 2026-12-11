# 先选菜后的食材预留与候选菜缺量

*Pantry reservations and candidate shortages after selecting a recipe*

灶有数工程论文 · 北京时间 2026 年 12 月 11 日

## 摘要

两道菜单独都够做时，第一道先加入菜单，会占用第二道需要的食材。本实验对公开版 187 道定量菜取 34,782 个有序搭配，固定为两人份。库存逐食材取两道需求的较大值时，所有候选菜单独检查都够用。加入先选菜后，20,420 个候选仍可直接开做，14,362 个出现缺料。后者只有 2 个符合每项缺量不超过 20% 的条件，按现有量调整后两道菜的清单都够用。以两道菜需求之和准备库存时，所有搭配均可直接纳入菜单。 [实验脚本](../../bench/2026-12-11/meal-reservations.mjs) · [结果与逐食材统计](../../bench/2026-12-11/meal-reservations-results.json)

## English abstract

We evaluated every ordered pair of distinct recipes from the 187 measured dishes in the public release at two servings. For each of 34,782 pairs, synthetic stock was first set to the per-ingredient maximum of the two requirements. Every candidate was sufficient on its own. Once the first recipe was selected, 20,420 candidates still passed the normal fit check and 14,362 incurred shortages. Exactly two cases met the 20 percent per-ingredient adjustment limit. Both accepted the released adjustment path and yielded a complete shopping list. The selected dish itself remained sufficient in every maximum-stock case. With stock equal to the per-ingredient sum, all 34,782 pairs accepted both recipes and had no shopping shortfall. These are deterministic model checks on synthetic stock. [Script](../../bench/2026-12-11/meal-reservations.mjs) · [Results](../../bench/2026-12-11/meal-reservations-results.json)

## 问题与方法

前次研究关注两道菜合计时的取整。本次固定为两人份，比较菜单中已有一道菜时，应用怎样为它预留食材并计算另一道菜的可用量。对于尚未选中的菜，应用从现有量扣除已选菜的需求后再检查缺料。回看已选的这道菜时，预留量扣除它自己的需求，避免同一份用量被计算两次。 [此前的份量取整研究](../2026-12-05/menu-rounding.md) · [公开版预留计算](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/eced9c941db7d1492a663e85a6f57d317f1443c0/index.html#L3690)

取两道不同菜谱的每个先后顺序。对同一食材，先选菜需要 a，候选菜需要 b。第一组库存取 max(a, b)，对照组取 a＋b。缺失食材需求按零处理。先验证空菜单下候选菜可做，再把第一道放入菜单，检验两道菜各自的评估。候选菜的独立预期在两人份原量上计算，有效余量为 max(库存量−a, 0)，缺量为 max(b−有效余量, 0)。若用较大值准备库存，共用食材的缺量就等于 min(a, b)。 [用量和评估实现](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/eced9c941db7d1492a663e85a6f57d317f1443c0/index.html#L3651) · [实际加入菜单的校验](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/eced9c941db7d1492a663e85a6f57d317f1443c0/index.html#L3716)

脚本复用公开版加载器，直接运行 assess、planRecipe 和 shopping。它逐项比较编号、需求量、预留量、可用量和缺量。两种控制都从空或只选一道菜的合成账本开始，条目按各自原单位计量。候选有缺量时，用正常加入菜单的 fit 路径验证它会被拒绝。符合少量缺料条件的样本再走 adjust 路径，核对调整量与最终采购清单。 [公开加载器](../../bench/2026-11-19/release.mjs)

## 预留后的结果

| 观察条件 | 候选或菜单结果 | 组数 |
| --- | --- | ---: |
| 较大值库存，菜单为空 | 候选均够用 | 34,782 |
| 较大值库存，第一道已选 | 回看已选菜仍够用 | 34,782 |
| 较大值库存，第一道已选 | 候选可按原量直接加入 | 20,420 |
| 同上 | 候选有缺量，所有缺项均在 20% 以内或刚好等于 20% | 2 |
| 同上 | 候选有至少一项缺量超过 20% | 14,360 |
| 合计库存，第一道已选 | 候选可按原量直接加入，清单够用 | 34,782 |

14,362 个缺料条件占有序搭配的 41.29%，产生 16,838 条缺料记录。其中 15,846 条用克计量，992 条用个计量。这里统计记录条数，克和个的缺量保留在各自食材中。两份在阈值内的候选进入调整路径后，清单缺量均归零。 [各食材与两组调整案例](../../bench/2026-12-11/meal-reservations-results.json)

| 先选菜 → 候选菜 | 共用食材 | 起始库存 | 先预留 | 候选需要 | 缺量 |
| --- | --- | ---: | ---: | ---: | ---: |
| 番茄炒蛋 → 番茄鸡蛋汤 | 番茄 | 280 克 | 280 克 | 200 克 | 200 克 |
| 番茄炒蛋 → 番茄鸡蛋汤 | 鸡蛋 | 4 个 | 4 个 | 2 个 | 2 个 |
| 土豆煎虾饼 → 香菇面疙瘩 | 面粉 | 145 克 | 28 克 | 145 克 | 28 克 |
| 南瓜鸡蛋汤 → 姜葱煎牛肉片 | 葱 | 34 克 | 6 克 | 34 克 | 6 克 |

按较大值备料时，土豆煎虾饼预留面粉后剩 117 克，香菇面疙瘩缺 28 克，占 145 克的 19.31%。南瓜鸡蛋汤预留葱后剩 28 克，姜葱煎牛肉片缺 6 克，占 34 克的 17.65%。调整这项缺量后，两种搭配均通过合成清单校验。此处比例分母是候选菜对应食材的需求量。 [缺料条件与界面提示](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/eced9c941db7d1492a663e85a6f57d317f1443c0/index.html#L4067)

## 环境、局限与复现

实测为 Windows x64、Node.js 24.22.3、Unicode 17.0 和 ICU 78.3。公开 HTML 为 2,263,560 字节，SHA-256 为 `f428a0c2d2f8de7af2f3ac7435635af5c054d77110c5c6dd49300cdc1b2839d4`。所有样本为两道定量菜、两人份和构造的精确库存，程序写入存储次数为零。比例描述这些搭配在指定库存下的表现，实际库存分布、浏览器交互、三道以上菜单和试做效果需要单独验证。 [固定版 HTML](https://raw.githubusercontent.com/zhetao068-lgtm/zaoyoushu-kitchen/eced9c941db7d1492a663e85a6f57d317f1443c0/index.html) · [菜谱来源与许可](../../DATA-SOURCES.md)

在仓库根目录使用 Node.js 24 执行，无需新增依赖。可用 `--html` 和 `--output` 指定输入及另存结果。

```sh
node bench/2026-12-11/meal-reservations.mjs
node bench/2026-12-11/meal-reservations.mjs --html index.html --output meal-reservations-rerun.json
```
