# 输入法组字期间的菜谱搜索与跨页刷新

*Recipe-search rendering during text composition and cross-tab updates*

灶有数工程论文 · 北京时间 2026 年 12 月 6 日

## 摘要

在输入法组字期间，用户可能同时打开了另一页修改库存。本实验在两个手机视口用三组查询测试五种事件序列，共 30 组。24 组合成组字事件发出后，输入框已显示中间文本，菜谱列表均维持原结果。另页写入无关存储键的 6 组维持原结果。另页写入库存键的 6 组立即用中间文本重查，仍套用原范围和分类。两种拼音样本显示零道菜，单字「豆」使结果数从 12 增至 15。各组确认新查询后均与普通输入对照相同。组字结束后若再收到一次相同值的普通输入，6 组均额外重建列表一次。 [实验脚本](../../bench/2026-12-06/search-composition.py) · [逐阶段记录](../../bench/2026-12-06/search-composition-results.json)

## English abstract

We tested five controlled event sequences for three recipe queries in two mobile viewport configurations, yielding 30 cases. In all 24 composition cases, a synthetic composing input left the visible result list intact while the field contained draft text. Six writes to an unrelated storage key also left the list intact. In six cases, a second tab wrote the application storage key while changing only the inactive demo inventory. The search then rendered the draft text before composition ended, under the existing scope and category. Two Latin drafts produced zero matches, and the single-character draft 豆 changed the match count from 12 to 15. After a new query was committed, the visible output matched its ordinary-input control. In six paired-event cases, an ordinary input with the same value after compositionend produced one additional list rebuild. These measurements describe the released event handlers under scripted sequences, using an offline desktop-browser engine. [Script](../../bench/2026-12-06/search-composition.py) · [Event traces](../../bench/2026-12-06/search-composition-results.json)

## 问题与方法

前次分批列表研究验证过单个组字输入事件和组字结束事件。本次考察同步刷新能否在两者之间用到中间文本，以及结束后收到相同值的普通输入是否会再绘制一次。W3C UI Events 草案定义了组字开始、更新、结束以及输入事件的 isComposing 属性。实验显式设置输入框的值，再发出相应 DOM 事件，单独记录每个阶段。 [此前的列表研究](../2026-12-01/list-pagination.md) · [W3C UI Events 组字事件](https://www.w3.org/TR/uievents/#events-compositionevents)

三个查询样本各在 320×568 和 390×844 CSS 像素视口运行五种序列。每组使用新建的离线浏览器上下文，当前账本为自己的空库存。输入起始查询后选「20 分钟内」和指定类别。脚本记录实际输入值、结果总数、筛选状态和可见菜名。对列表的直接子节点设置 MutationObserver，按浏览器送达的 childList 变动记录计数。该计数反映列表 DOM 重建，单位为次。 [DOM Standard 的 MutationObserver](https://dom.spec.whatwg.org/#mutationobserver) · [可复用的实验环境代码](../../bench/2026-12-06/browser_study.py)

| 事件序列 | 组数 | 组字输入后列表变动 | 结束或提交后的列表变动 |
| --- | ---: | --- | --- |
| 普通输入作为对照 | 6 | 普通输入直接提交 | 1 次，新查询 |
| 结束后再发同值输入 | 6 | 0 次 | 结束 1 次，同值输入另 1 次 |
| 组字期间另页写入无关键 | 6 | 0 次，另页写入后仍为 0 次 | 1 次，新查询 |
| 组字期间另页写入库存键 | 6 | 0 次，库存同步额外重建 1 次 | 1 次，新查询 |
| 组字结束时恢复起始文本 | 6 | 0 次 | 1 次，起始查询及其筛选 |

库存键对照通过第二个页面调用公开版的 MealModel.update，将未启用的示例库存中的大米从 500 克改为 501 克。自己的账本仍为空，排除了当前库存量变化对检索排序的影响。无关键对照由第二页写入独立的实验键。两种写入均等待首页收到对应的 storage 事件后再记录结果。 [公开版存储事件处理](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/3f6fa62bf265b1b696f99bfd237ba0fa954d1000/index.html#L4520) · [WHATWG Web Storage](https://html.spec.whatwg.org/multipage/webstorage.html#the-storageevent-interface)

## 库存同步时的结果

| 起始查询与类别 | 组字中间文本 | 组字输入后结果数 | 库存键更新后结果数 | 最终查询与全库匹配数 |
| --- | --- | ---: | ---: | --- |
| 番茄，素菜和蛋豆 | jidan | 3 | 0 | 鸡蛋，243 道 |
| 鸡蛋，汤粥 | tudou | 6 | 0 | 土豆，79 道 |
| 豆腐，素菜和蛋豆 | 豆 | 12 | 15 | 番茄，100 道 |

表中每行在两个视口各出现一次。库存键更新后，列表用中间文本计算，新一轮结果仍使用原范围「20 分钟内」和原分类。组字结束时，已提交查询变化，范围重置为「全部」，分类清空。18 个提交新查询的组字流程与 6 个普通输入对照逐一比对，结果总数、筛选及可见菜名顺序一致。恢复起始文本的 6 组得到起始结果和筛选。 [逐组记录](../../bench/2026-12-06/search-composition-results.json)

搜索框的 input 回调只在 isComposing 为假时调用搜索更新函数，compositionend 也调用该函数。库存键的 storage 回调走通用页面渲染。该渲染直接读取输入框中的当前值，因此会在组字结束前检索中间文本。相同值的普通 input 不触发筛选重置，但仍调用列表渲染，导致对照中的第二次重建。 [查询事件处理](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/3f6fa62bf265b1b696f99bfd237ba0fa954d1000/index.html#L4356) · [列表读取输入值](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/3f6fa62bf265b1b696f99bfd237ba0fa954d1000/index.html#L4198)

## 环境、局限与复现

实测为 Windows 10 AMD64、Python 3.11.3、Playwright 1.62.0 和 Edge 158.0.4370.61。两个视口均启用触摸和手机参数，采用简体中文与上海时区。公开 HTML 为 2,263,560 字节，SHA-256 为 `f428a0c2d2f8de7af2f3ac7435635af5c054d77110c5c6dd49300cdc1b2839d4`。30 组的页面错误、控制台警告与错误、HTTP/HTTPS 请求均为零。事件由实验脚本构造。真实输入法候选框、系统事件次序、读屏播报及渲染耗时需要独立测量。 [固定版 HTML](https://raw.githubusercontent.com/zhetao068-lgtm/zaoyoushu-kitchen/3f6fa62bf265b1b696f99bfd237ba0fa954d1000/index.html) · [菜谱来源与许可](../../DATA-SOURCES.md)

在仓库根目录运行。默认使用 Playwright Chromium，最后一条命令指定本机 Edge 复核，结果写入单独的 JSON 文件。可以通过 `--html` 指定上面的固定版 HTML。

```sh
python -m pip install playwright==1.62.0
python -m playwright install chromium
python -B bench/2026-12-06/search-composition.py
python -B bench/2026-12-06/search-composition.py --channel msedge --output search-composition-rerun.json
```
