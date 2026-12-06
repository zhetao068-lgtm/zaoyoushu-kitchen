# 买回登记中的缺量预填与库存累加

*Shortfall prefills and pantry increments when recording purchases*

灶有数工程论文 · 北京时间 2026 年 12 月 6 日

## 摘要

买菜清单会预填还差的用量，用户可按实际买回的量登记。本实验以两人份番茄炒蛋为样本，验证 26 组流程。常规登记 21 组全部保存，买回量低于、等于、高于缺量的各 7 组，都在现有库存上累加对应数量。初始缺记录的 6 组先核实为零，再进入登记。另页补足缺量的 3 组中，已开窗口保留原预填值，确认后将这个值加到最新库存。番茄从 100 克经另页改为 280 克后，确认仍填 180 克的窗口，合计为 460 克。零值与合计超上限的两个样本均被拒绝，刷新后库存与提交前一致。 [实验脚本](../../bench/2026-12-06/purchase-stock.py) · [逐组结果](../../bench/2026-12-06/purchase-stock-results.json)

## English abstract

The shopping list prefills a deficit when recording a purchase. We tested 26 flows for a two-serving tomato-and-egg dish with synthetic stock. All 21 routine submissions saved, with seven each for purchases below, equal to, and above the deficit. Six initially unrecorded cases first used the stock-check action to record zero. In three two-tab schedules, a peer tab raised the stock to the required quantity while the purchase dialog was open. The dialog kept the opening prefill and added that amount to the latest stored quantity on confirmation. For example, a tomato prefill of 180 g opened at 100 g stock, persisted after the peer changed stock to 280 g, and produced 460 g on confirmation. All four cases starting from an approximate tomato count retained the estimate flag. Two invalid submissions, zero and a total beyond the pantry limit, left stock unchanged. Counts and storage results were verified after reload. [Script](../../bench/2026-12-06/purchase-stock.py) · [Results](../../bench/2026-12-06/purchase-stock-results.json)

## 问题与方法

此前的库存研究比较了缺记录与填零的模型差异，也检查了旧库存编辑框的冲突判断。本次从买菜清单打开登记窗口，观察三个量的关系，即打开时的缺量、提交时的库存和实际填写的买回量。记录每次保存后的库存、估算标记、清单缺量及「做完这顿」按钮状态。 [未记录与零库存研究](../2026-12-04/unknown-zero.md) · [旧编辑窗口研究](../2026-12-01/stock-editor-conflicts.md) · [清单行与按钮](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/3f6fa62bf265b1b696f99bfd237ba0fa954d1000/index.html#L4023)

固定菜单只有两人份番茄炒蛋，番茄需 280 克，鸡蛋需 4 个。一组只测一种食材，另一种已达到所需数量。番茄设置未记录、零、已称量 100 克及估算 150 克四种起始值，鸡蛋设置未记录、零及 2 个三种。估算 150 克对应公开版的一个番茄换算值。实验同时放入 500 克大米，用来对照未参与采购的记录。 [定量菜单](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/3f6fa62bf265b1b696f99bfd237ba0fa954d1000/index.html#L1063) · [按个估算常量](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/3f6fa62bf265b1b696f99bfd237ba0fa954d1000/index.html#L1266)

每个起始状态以低于缺量、采用预填值、高于缺量三种买法提交。低于缺量取一半后向下取整，高于缺量在番茄加 10 克、在鸡蛋加 1 个。另取三种正数库存做先开窗口、另页补齐、原窗提交的有序流程。零值与合计超上限各测一次。每组在新的 390×844 CSS 像素离线上下文中运行，通过真实页面控件登记，按独立预期比较完整本机账本与刷新后的界面。

## 常规登记与数量校验

| 操作 | 组数 | 提交结果 | 刷新后的清单状态 |
| --- | ---: | --- | --- |
| 买回量低于缺量 | 7 | 7 组累加已填数量 | 7 组仍有缺量，完成按钮禁用 |
| 保留预填缺量 | 7 | 7 组累加预填数量 | 7 组刚够用，完成按钮启用 |
| 买回量高于缺量 | 7 | 7 组累加已填数量 | 7 组有余量，完成按钮启用 |
| 输入 0 克 | 1 | 数字输入最小值校验拦截 | 番茄保持 100 克，仍差 180 克 |
| 库存 100 克时填买回 100,000 克 | 1 | 合计超过库存上限，应用拒绝 | 番茄保持 100 克，仍差 180 克 |

6 个未记录样本初始显示「库存待核对」。点「核对库存」，将现有量确认为零后，清单提供「登记买回」，预填所需的全部数量。已有零记录的 6 组可直接进入这一登记窗口。两项无效输入都保留原账本，登记窗口仍可编辑。单次输入 100,000 克满足表单范围，提交时与现有的 100 克相加，触发合计上限。 [数字输入状态定义](https://html.spec.whatwg.org/multipage/input.html#number-state-(type=number)) · [公开版提交校验](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/3f6fa62bf265b1b696f99bfd237ba0fa954d1000/index.html#L4480)

估算番茄样本从 150 克开始，买回 65、130、140 克分别得到 215、280、290 克。三组继续显示估算库存，分别显示「还差约 65 克」和两次「估计够用」。另页补齐的估算样本也保留这一标记。应用累计数量时保留原记录的估算和优先标记。 [估算样本结果](../../bench/2026-12-06/purchase-stock-results.json)

## 窗口打开后另页补齐

| 食材 | 打开时库存 | 窗口预填 | 另页保存后库存 | 确认并刷新后库存 |
| --- | ---: | ---: | ---: | ---: |
| 番茄，已称量 | 100 克 | 180 克 | 280 克 | 460 克 |
| 番茄，估算 | 150 克 | 130 克 | 280 克 | 410 克 |
| 鸡蛋 | 2 个 | 2 个 | 4 个 | 6 个 |

3 组均等到原页接收存储同步且清单缺量归零，再确认窗口中的原预填值。清单按最新库存更新，已打开的窗口保留最初的缺量说明和输入。提交从当前账本读取数量并加上该值。因此打开时的缺量只决定初始填入值，登记体现确认时填写的买回量。脚本用程序在第二个页面写合成数量，两个动作按固定顺序发生。 [打开窗口的预填代码](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/3f6fa62bf265b1b696f99bfd237ba0fa954d1000/index.html#L4327) · [写入前读取最新账本](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/3f6fa62bf265b1b696f99bfd237ba0fa954d1000/index.html#L3631)

## 环境、局限与复现

实测为 Windows 10 AMD64、Python 3.11.3、Playwright 1.62.0 和 Edge 158.0.4370.61。公开 HTML 为 2,263,560 字节，SHA-256 为 `f428a0c2d2f8de7af2f3ac7435635af5c054d77110c5c6dd49300cdc1b2839d4`。26 组的页面错误、控制台警告与错误、HTTP/HTTPS 请求均为零。结论限于这两种食材、两人份菜单和指定顺序。按钮状态是可观测的完成入口，本实验在买回登记与刷新后结束。其他浏览器的校验表现、同时提交和实际扣库需要独立测量。 [固定版 HTML](https://raw.githubusercontent.com/zhetao068-lgtm/zaoyoushu-kitchen/3f6fa62bf265b1b696f99bfd237ba0fa954d1000/index.html) · [菜谱来源与许可](../../DATA-SOURCES.md)

在仓库根目录运行。默认使用 Playwright Chromium，最后一条命令指定本机 Edge 复核，结果写到单独的 JSON 文件。可用 `--html` 指定固定版 HTML。

```sh
python -m pip install playwright==1.62.0
python -m playwright install chromium
python -B bench/2026-12-06/purchase-stock.py
python -B bench/2026-12-06/purchase-stock.py --channel msedge --output purchase-stock-rerun.json
```
