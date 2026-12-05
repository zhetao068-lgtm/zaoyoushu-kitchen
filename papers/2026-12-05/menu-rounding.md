# 两道菜合并采购时的份量取整差异

*Per-recipe and pooled rounding in two-dish shopping lists*

灶有数工程论文 · 北京时间 2026 年 12 月 5 日

## 摘要

两道菜共用食材时，先按每道菜取整再相加，可能比先相加再取整多一个单位。本实验对公开版全部 187 道定量菜取 17,391 对不同菜谱，再覆盖 1 至 8 人份，得到 139,128 个菜单条件和 797,176 次清单条目比较。1、3、5、7 人份各有 280 对受影响。四个偶数人数条件的两种结果完全相同。共 1,120 个菜单条件在合并后取整的合成库存下被公开版拒绝完成，补上每条差额后全部完成。差额只发生在两份原量和人数均为奇数的共享食材，每条增加 1 克或 1 个。 [实验代码](../../bench/2026-12-05/menu-rounding.mjs) · [按人数与食材统计](../../bench/2026-12-05/menu-rounding-results.json)

## English abstract

For every unordered pair of distinct recipes in the public set of 187 measured recipes, we compared the released shopping list with a pooled calculation that rounds each ingredient only after summing the two scaled quantities. The 17,391 pairs at one through eight servings yielded 139,128 menu conditions and 797,176 shopping-item comparisons. Each odd serving count had 280 affected pairs, while all four even counts agreed exactly. In the 1,120 affected menu conditions, the released model rejected meal completion with synthetic stock matching the pooled calculation. All of those menus completed after topping up the exact differences. Each changed shared ingredient required one extra native unit, either a gram or a piece, only when both base quantities and the serving count were odd. The findings characterize software arithmetic and its completion gate under constructed stock, without measuring actual consumption or meal preference. [Script](../../bench/2026-12-05/menu-rounding.mjs) · [Results](../../bench/2026-12-05/menu-rounding-results.json)

## 问题与方法

人数变化研究检查了单道菜用量调整失效的条件。本次比较两道菜共用食材时的两种业务算法。公开版按菜谱换算并向上取整，再将用量按食材编号相加。作为对照，实验先合并同一食材的两人份用量，再按同一人数换算及取整。两者在偶数人数时应等价，差异集中在各菜原量的奇偶性。 [人数调整研究](../2026-11-28/servings-adjustments.md) · [公开版用量换算](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/fd080f3e0f61cd5fda40c7135bea60df46667eec/index.html#L3651) · [公开版清单合计](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/fd080f3e0f61cd5fda40c7135bea60df46667eec/index.html#L3676)

设同一食材两道菜的整数原量为 a、b，同一用餐人数为 s。逐道取整得到 ceil(a×s/2)＋ceil(b×s/2)，合并后取整得到 ceil((a＋b)×s/2)。实验用整数的奇偶余数计算二分取整，独立核对公开版 shopping 的每条用量。单道菜没有使用该食材时，对应一侧原量取 0。两种算法的相减结果只有 0 或 1。a、b 和 s 都为奇数时，两道菜各有半个单位，分别向上取整比合并取整多一个单位。 [ECMAScript 的 Math.ceil 定义](https://tc39.es/ecma262/multipage/numbers-and-dates.html#sec-math.ceil)

样本是 187 道定量菜中两个不同编号的无序组合，同一对只取发布顺序靠前的菜在先。每组菜单取 1 至 8 人份，无既存用量调整，不加入调味料或额外食材。合成库存的每项数量恰好等于合并后取整的值，可直接观察差额会否触发库存扣减前的缺料检查。复用已发布的加载器读取公开 HTML，调用实际模型函数，存储接口写入次数为零。 [公开加载器](../../bench/2026-11-19/release.mjs)

## 清单与完成结果

| 人数 | 每个人数的菜单对数 | 每个人数的差异菜单 | 每个人数的差异条目 | 合成库存下每个人数完成被拒绝 |
| --- | ---: | ---: | ---: | ---: |
| 1、3、5、7 中的任一人数 | 17,391 | 280 | 282 | 280 |
| 2、4、6、8 中的任一人数 | 17,391 | 0 | 0 | 0 |
| 八个人数条件合计 | 139,128 | 1,120 | 1,128 | 1,120 |

每个人数有 7,181 对菜单共享至少一种食材。奇数人数下，差异占全部两菜组合的 1.61%，占共享食材组合的 3.90%。1,128 条差异中，584 条各多 1 克，544 条各多 1 个鸡蛋。一个菜单最多有两项差异，八个菜单条件达到两项，其余受影响的 1,112 个各有一项。克、个分别统计，各菜单条件是独立样本。

用合并后取整的库存尝试完成时，138,008 个条件成功结算。其余 1,120 个返回缺料提示，并保留完整库存与菜单。补足公开版要求的差额后，这 1,120 个条件均参考各自清单完成扣减，扣完后选菜清空且样本库存均为零。该通过比例由边界夹具构造，无法据此估计真实用户遇到缺量的频率。 [公开版完成函数](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/fd080f3e0f61cd5fda40c7135bea60df46667eec/index.html#L3782)

## 一人份清单示例

| 两道菜 | 食材 | 两道菜各自的两人原量 | 一人份逐道取整合计 | 一人份合并后取整 |
| --- | --- | --- | ---: | ---: |
| 家常煎豆腐、肉末豆腐 | 葱 | 15 克、15 克 | 16 克 | 15 克 |
| 胡萝卜炒蛋、韭菜炒蛋 | 鸡蛋 | 3 个、3 个 | 4 个 | 3 个 |
| 蒜香茄子、西葫芦炒肉末 | 蒜 | 15 克、7 克 | 12 克 | 11 克 |
| 蒜香茄子、西葫芦炒肉末 | 葱 | 15 克、9 克 | 13 克 | 12 克 |

鸡蛋示例中，按菜谱各保留整数用量时，两道菜各需要 2 个。合并算法得到的 3 个只满足未分别取整的总量。清单与菜谱显示的整数用量能否对上，取决于在求和前还是求和后分配这些整数单位。本文测量的是程序现行规则下的清单和扣减，没把合并后的数学用量用于试做。

## 环境、局限与复现

实测环境为 Windows x64、Node.js 24.22.3、Unicode 17.0、ICU 78.3。输入为 2,263,560 字节的公开 HTML，SHA-256 为 `f428a0c2d2f8de7af2f3ac7435635af5c054d77110c5c6dd49300cdc1b2839d4`。结果按人数汇总，保留食材层面的差异次数及示例。

样本限于两道定量菜、同一用餐人数、整数克或个以及无用量调整的账本。三道以上、估算库存、称量误差、实际口味和多页面并发需要分别测量。样本采用公开菜谱与合成数量。 [固定版 HTML](https://raw.githubusercontent.com/zhetao068-lgtm/zaoyoushu-kitchen/fd080f3e0f61cd5fda40c7135bea60df46667eec/index.html) · [菜谱来源与许可](../../DATA-SOURCES.md)

在仓库根目录运行，使用 Node.js 24，依赖仓库中既有的 release.mjs。任一用量、缺量或结算断言失败时，脚本以非零状态退出。

```sh
node bench/2026-12-05/menu-rounding.mjs
node bench/2026-12-05/menu-rounding.mjs --html index.html --output menu-rounding-rerun.json
```
