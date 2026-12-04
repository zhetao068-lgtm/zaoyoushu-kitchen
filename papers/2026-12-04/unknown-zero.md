# 未记录与填零库存的缺料语义及排序一致性

*Shortage semantics and ranking consistency for absent and zero pantry records*

灶有数工程论文 · 北京时间 2026 年 12 月 4 日

## 摘要

“没有记录这项食材”和“已确认数量为零”可以对应相同采购缺量，却表达不同的信息状态。本实验运行公开离线版的实际模型与检索函数，将 47 种单项食材及全项对照分别置为未记录或显式零，覆盖 1 至 8 人，共 384 对账本。在 71,808 次成对菜谱行比较中，6,144 行受影响：unknown 转为 missing，二者之和不变。全部 384 对的 187 道定量菜排序、1,349 条全库空查询排序和配餐建议一致；20,048 次清单条目比较的所需量与数值缺量也一致。受影响行的 available 从 null 变为 0，缺料签名全部不同，两种状态都拒绝完成扣库。结论限于指定合成夹具，不把零库存与未知状态视为相同记录。 [实验脚本](../../bench/2026-12-04/unknown-zero.mjs) · [完整结果](../../bench/2026-12-04/unknown-zero-results.json)

## English abstract

We compared absent pantry records with explicit zero quantities using the released model and search functions. Forty-seven single-ingredient conditions plus an all-ingredient control, each at one through eight servings, produced 384 paired books and 71,808 paired exact-recipe row comparisons. In 6,144 affected rows, unknown counts became known-missing counts while their sum stayed constant. All 384 pairs retained identical orderings of the 187 exact recipes, identical empty-query orderings across the 1,349-entry cookbook, and identical meal suggestions. Across 20,048 shopping-item comparisons, required quantities and numeric shortfalls matched. Affected availability fields nevertheless changed from null to zero, all 6,144 assessment signatures differed, and both states refused meal completion without changing their books. These are deterministic model-level results for synthetic ample-other-stock fixtures, not a user study, rendering test, or general equivalence proof for missing and zero records. [Script](../../bench/2026-12-04/unknown-zero.mjs) · [Results](../../bench/2026-12-04/unknown-zero-results.json) · [Public loader](../../bench/2026-11-19/release.mjs)

## 问题与方法

已有研究分别检查了库存读取校验、删除范围和旧编辑窗口冲突。本次固定数据合法且存储不写入，只改变“记录是否存在”：购物缺量相同，是否意味着排序与信息状态都相同。 [读取与写入边界](../2026-11-19/storage-recovery.md) · [删除范围](../2026-11-22/deletion-scope.md) · [编辑窗口冲突](../2026-12-01/stock-editor-conflicts.md)

实验复用已发表的公开加载器，读取 HTML 内 MealCatalog、Cookbook、MealModel，实际搜索、用量和配餐函数体保持原样。模型在独立 Node.js 执行环境运行；供其初始化的合成存储接口不含用户记录，任何写入都会计数并抛出错误。全程写入次数为零。 [加载器](../../bench/2026-11-19/release.mjs) · [固定版模型入口](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/2ac672a32c7c9615916fda6b99ceba6fa09781f9/index.html#L3586)

单项条件依次选取字典中的全部 47 种食材。每对账本的一侧缺少目标记录，另一侧为该目标保存 quantity:0；其他食材各有 100,000 个字典原生单位，单位按食材分别为克或个。另有全项对照：完全空库存与 47 项显式零记录比较。每种条件都取 1 至 8 人份，菜单为空，没有优先、估算或已保存的用量调整。因此共为（47＋1）×8＝384 对。这种上限库存只用于隔离目标食材，不能当作真实家庭分布。

每对先对比全部 187 道定量菜的 fits、near、estimated、useFirst、matches、meatFree、missing、unknown 和编号顺序，再用相应可做集合执行全库空查询并比较 1,349 条编号顺序，最后比较自动配餐编号。排序结果的 SHA-256 是紧凑 UTF-8 JSON 编号数组的摘要，不是 HTML 文件校验值。

对含目标食材的菜谱，另建只选该菜的菜单，逐项比较 shopping 返回的 available、needed、estimated、shortfall。然后比较 assess 签名，并在各自副本上尝试 finish，确认返回相同拒绝理由且没有改变账本。全项对照的每道菜都进入这一步。数量只按各食材原生单位比较，没有把克与个相加成一个总量。

## 测量结果

| 测量单位 | 次数 | 结果 |
| --- | ---: | --- |
| 成对账本 | 384 | 全部完成比较 |
| 成对定量菜行 | 71,808 | 384×187 |
| 受影响的成对菜谱行 | 6,144 | unknown 减少、missing 等量增加 |
| 定量菜有序编号数组 | 384 对 | 每对一致 |
| 全库空查询有序编号数组 | 384 对 | 每对一致 |
| 自动配餐结果 | 384 对 | 每对一致 |
| 成对购物清单条目 | 20,048 | 所需量、数值缺量逐项一致 |
| 受影响行的缺料评估签名 | 6,144 对 | 每对不同 |
| 受影响单菜菜单的完成尝试 | 6,144 对 | 两侧均拒绝，账本未变 |

187 道菜共有 581 个“菜谱—所需食材”关联。单项条件受影响行数是 581×8＝4,648；全项对照再提供 187×8＝1,496 行，合计 6,144。20,048 是这些受影响菜谱的全部清单条目比较次数，不是不同食材数，也不是只数发生变化的条目。

以一人份番茄炒蛋为例，模型要求番茄 140 克，鸡蛋及其他字典食材均使用充足夹具。番茄未记录时，missing＝0、unknown＝1、available＝null、shortfall＝140 克；填零后，missing＝1、unknown＝0、available＝0、shortfall 仍为 140 克。两侧均不符合可做或少量缺料条件。这个例子说明数值采购缺量相同，可以同时保留不同的信息状态。

## 排序相同与记录不同的原因

供给函数用缺省值 null 保留未记录状态，再在计算数值缺量时把未知量按 0 参与减法。定量搜索另行统计 unknown 与已知缺料 missing；其比较器使用 missing＋unknown，而不是分别赋予不同权重。在本夹具中，其他排序条件也没有变化，因此得到相同顺序。 [供给计算](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/2ac672a32c7c9615916fda6b99ceba6fa09781f9/index.html#L3669) · [定量搜索及比较器](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/2ac672a32c7c9615916fda6b99ceba6fa09781f9/index.html#L3734)

全部显式零与完全空库存的八对对照均给出空配餐结果。单项条件可以推荐不需要该目标的其他菜，但成对建议仍相同。全库搜索的正库存覆盖条件也未因“缺项换成零”而增加覆盖；这与本次空查询排序一致相符。这里不能推导出新增优先标记、估算字段或其他查询条件也必然等价。

另一方面，assess 把缺料对象放进签名，其中 available 的 null 与 0 并未合并，所以所有受影响签名不同。本研究测量的是签名本身，未把这一结果表述成已经执行过手机弹窗的全部确认流程。两侧尝试完成本顿均返回“还有食材需要补齐或核对。”，没有扣减库存或清空菜单。 [评估签名](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/2ac672a32c7c9615916fda6b99ceba6fa09781f9/index.html#L3708) · [完成校验](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/2ac672a32c7c9615916fda6b99ceba6fa09781f9/index.html#L3782)

## 环境、局限与复现

环境为 Windows x64、Node.js 24.22.3、Unicode 17.0、ICU 78.3。公开 HTML 为 2,263,560 字节，SHA-256 为 `f428a0c2d2f8de7af2f3ac7435635af5c054d77110c5c6dd49300cdc1b2839d4`。本研究不测耗时、显示文字、手机交互、持久化或并发写入，不使用真实家庭库存和搜索历史。

样本只有精确数量、无旗标、无用量调整的指定夹具；没有已选其他菜的竞争占用。结果不证明“未知就是零”，也不证明任意库存变更都不影响排序。保持信息状态，仍有助于后续把“待核对”与“确认没有”分别处理；实际界面行为需另做浏览器检查。

在仓库根目录使用 Node.js 24 运行，无需新增依赖。脚本依赖已发表的 release.mjs，断言失败时以非零状态退出。`--html` 可指定固定文件，`--output` 可另存复现实验。

```sh
node bench/2026-12-04/unknown-zero.mjs
node bench/2026-12-04/unknown-zero.mjs --html index.html --output unknown-zero-rerun.json
```

结果含逐对条件、受影响条数、排序摘要、配餐编号和一条对应示例。原菜谱署名与许可沿用项目分项说明。 [固定版 HTML](https://raw.githubusercontent.com/zhetao068-lgtm/zaoyoushu-kitchen/2ac672a32c7c9615916fda6b99ceba6fa09781f9/index.html) · [来源与许可](../../DATA-SOURCES.md)
