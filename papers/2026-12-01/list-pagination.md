# 菜谱分批加载的菜名顺序与筛选重置边界

*Ordered title coverage and filter resets in incremental recipe lists*

灶有数工程论文 · 北京时间 2026 年 12 月 1 日

## 摘要

“显示更多”既要保留已有结果顺序，也要在查询或筛选变化时正确重新开始。本实验运行未修改的公开 HTML，在三种手机视口、六种查询条件下完整展开列表，共执行 18 组流程、507 次有序菜名前缀比较。所有显示序列均等于实际搜索函数返回序列的对应前缀，最终列表也逐项一致。另有 24 次状态切换检查：查询、分类、范围和清除操作重置初始上限，首尾空白等价查询及离开再返回保留已展开上限，刷新重置。合成输入法事件在组合输入期间保持旧列表、结束后更新。结论限于菜名序列和指定事件路径，不证明同名记录编号、真实手机输入法或触控命中率。 [实验脚本](../../bench/2026-12-01/list-pagination.py) · [完整结果](../../bench/2026-12-01/list-pagination-results.json)

## English abstract

We exercised the unchanged public offline HTML at three mobile viewport sizes and under six query/filter conditions. Across 18 complete-list runs, 507 rendered title-prefix comparisons matched the ordered names returned by the actual Cookbook.search function; every final list also matched in full. Another 24 transition checks found that changed queries, categories, scopes, and clearing the query reset the initial limit. Trim-equivalent queries and leaving and returning to the library retained the expanded limit; reloading reset it. Synthetic composing-input events kept the previous list until compositionend committed a new query. The fixture used all 47 known ingredients at 100,000 native units each, with two servings and no selected meal. No HTTP requests, page errors or console issues were recorded. Assertions compare ordered raw titles, not hidden record identifiers. Programmatic load-more clicks and synthetic composition events do not establish physical-phone, pointer-hit-area, or installed-IME correctness. [Script](../../bench/2026-12-01/list-pagination.py) · [Results](../../bench/2026-12-01/list-pagination-results.json) · [Shared harness](../../bench/2026-12-01/browser_common.py)

## 问题与方法

此前的完整菜名研究检查搜索数组中的目标名次，本次研究数组如何显示到界面。应用初始取前 12 条，每次点“显示更多”将上限增加 12，再重建整个已展开前缀。它不是每点击一次才下载下一批菜谱。 [完整菜名回查](../2026-11-28/title-retrieval.md) · [固定版列表渲染](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/79e92c5a65e4485072992cabb381e0f53bb882df/index.html#L4198) · [展开处理函数](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/79e92c5a65e4485072992cabb381e0f53bb882df/index.html#L4400)

每个视口使用独立浏览器上下文，通过 file URL 打开同一公开文件。视口为 320×568、390×844、430×932 CSS 像素，启用触摸、手机参数、离线模式、简体中文和上海时区。自己的库存含全部 47 种食材，各设为 100,000 个字典原生单位；单位分别为克或个。这个明显非现实的上限夹具用于使全部 187 道定量菜具备充足主料，不代表实际家庭库存。人数为 2，菜单与做菜记录为空。

六种条件分别是全库、查询“鸡蛋”、家里能做、20 分钟内、无肉主料定量分类，以及合成不存在菜名。每组从刷新后的初始上限开始。脚本读取实际筛选和查询值，调用发布版 Cookbook.search 得到期望菜名序列；逐批读取页面中 article.library-row 的 h2 文本，严格比较长度、顺序和每个名称。同时检查剩余条数、展开按钮是否应显示，以及没有横向页面溢出。结果中的序列摘要是对 Python 紧凑 UTF-8 JSON 数组计算的 SHA-256，并非源文件哈希。

展开动作调用真实按钮的 HTMLElement.click()，保留原事件处理函数；范围切换、清除和导航等关键操作使用触摸模拟。前者适合重复执行大量前缀检查，但不测试按钮的物理命中区域。本实验没有替换搜索、渲染、存储或事件处理代码。

## 完整展开的结果

下表每行在三种视口中均获得相同结果。“展开次数”不包含初始显示；无结果组仍执行一次空列表比较。

| 查询条件 | 最终条数 | 不同原始菜名数 | 每个视口的展开次数 | 每个视口的前缀比较 |
| --- | ---: | ---: | ---: | ---: |
| 全库 | 1,349 | 1,340 | 112 | 113 |
| 查询鸡蛋 | 243 | 241 | 20 | 21 |
| 家里能做 | 187 | 187 | 15 | 16 |
| 20 分钟内 | 102 | 102 | 8 | 9 |
| 无肉主料定量分类 | 103 | 103 | 8 | 9 |
| 合成无结果查询 | 0 | 0 | 0 | 1 |
| 合计 | — | — | 163 | 169 |

每个视口 169 次，三个视口共 507 次比较全部通过。每组的最终完整菜名数组也通过严格相等检查。全部流程保持应用存储内容不变，没有记录到页面错误、控制台警告或错误、HTTP/HTTPS 请求。此处“无肉主料”是应用分类名称，并不是新增的饮食或过敏安全保证。 [筛选字段覆盖研究](../2026-11-20/filter-coverage.md)

全库有 9 个重复名称带来的额外记录，鸡蛋查询也包含同名结果。因此，测试保留重复菜名的出现次数，不对结果先去重。但 DOM 行没有暴露编号：名称相同的记录互换，仍可能得到相同文本序列。不能把这组结果描述成“全部编号无重复、无遗漏”的证明。

## 展开状态何时保留

每个视口执行以下八项切换，共 24 项。结果中的 limit 是界面内部上限对应的预期值；列表条数取它与实际结果数的较小者。

| 操作 | 检查到的行为 |
| --- | --- |
| 展开后切换范围 | 回到 12 条上限 |
| 展开后切换分类 | 回到 12 条上限 |
| 分类及范围选中后输入新查询 | 回到 12 条，范围变全部，分类清空 |
| 鸡蛋查询前后增加空格 | 保留 24 条上限 |
| 合成组合输入后提交番茄查询 | 组合期间保留旧序列，结束后回到 12 条 |
| 清除查询 | 回到全库 12 条上限 |
| 展开后进入库存再返回菜谱 | 保留 24 条上限 |
| 刷新页面 | 回到 12 条上限 |

查询是否变化用去除首尾空白后的字符串比较；变化后调用 resetLibrarySelection。组合输入中的 input 事件仅在 isComposing 为假时刷新，compositionend 再调用刷新函数。这解释了样本中的空白等价与合成输入行为；它不是对任意真实输入法事件顺序的推断。 [查询更新实现](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/79e92c5a65e4485072992cabb381e0f53bb882df/index.html#L4356) · [筛选重置](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/79e92c5a65e4485072992cabb381e0f53bb882df/index.html#L4285) · [W3C UI Events 组合输入事件草案](https://w3c.github.io/uievents/#event-type-compositionend)

## 环境、局限与复现

实测环境为 Windows 10 AMD64、Python 3.11.3、Playwright 1.62.0、Edge 158.0.4370.45。HTML 为 2,263,560 字节，SHA-256 为 `f428a0c2d2f8de7af2f3ac7435635af5c054d77110c5c6dd49300cdc1b2839d4`。没有可用的 Browser 插件，本次使用常规 Playwright 与新建临时上下文，未读取已登录浏览器的资料。

样本只覆盖这六种条件和指定切换顺序，没有测量耗时、滚动流畅度、读屏体验、按键焦点、真实安卓或 iOS、微信内浏览器，以及同名同类型条目的编号身份。搜索函数本身作为显示层的参照，不构成独立的相关性标注；它不会证明搜索语义正确。手机参数模拟的范围按 Playwright 文档理解。 [设备模拟](https://playwright.dev/python/docs/emulation)

在仓库根目录运行。默认使用 Playwright 的 Chromium；本次用本机已安装的 Edge。结果文件由成功运行后的断言生成，失败以非零状态退出。`--html` 支持指定固定版，`--screenshots` 可把现场截图写到本机目录。

```sh
python -m pip install playwright==1.62.0
python -m playwright install chromium
python bench/2026-12-01/list-pagination.py
python bench/2026-12-01/list-pagination.py --channel msedge --output list-pagination-rerun.json
```

脚本与相邻 browser_common.py 一起使用。新增结果仅含公开代码的统计、摘要与合成条件，不使用真实库存、搜索历史或投稿。原菜谱署名和许可按原项目说明保留。 [固定版 HTML](https://raw.githubusercontent.com/zhetao068-lgtm/zaoyoushu-kitchen/79e92c5a65e4485072992cabb381e0f53bb882df/index.html) · [来源与许可](../../DATA-SOURCES.md)
