# 库存旧编辑窗口的跨页面冲突校验边界

*Cross-tab conflict checks and representation boundaries in the pantry editor*

灶有数工程论文 · 北京时间 2026 年 12 月 1 日

## 摘要

同一份本机库存可以同时被两个页面修改，保存旧表单时需要判断它是否过期。本实验使用公开离线版，在三种食材、十一种有明确先后顺序的情景下执行 33 组双页面流程。首次处理有 12 组接受保存、18 组拒绝旧记录、3 组因模式切换关闭编辑窗口。数量冲突的 3 组在关闭重开后保存成功。校验以 JSON.stringify 后的记录内容为依据：字段顺序改变、缺省假值改为显式假值，各有 3 组被拒绝；改动数量再恢复原始表示的 3 组均被接受。结果说明这条路径比较序列化内容，并不等同于业务字段相等或修订版本检测。全部最终状态在两页及刷新后相符。 [实验脚本](../../bench/2026-12-01/stock-editor-conflicts.py) · [完整状态与结果](../../bench/2026-12-01/stock-editor-conflicts-results.json)

## English abstract

We ran 33 deterministic two-tab schedules against the unchanged public offline pantry editor: three ingredients crossed with eleven scenarios. Initial outcomes were 12 accepted saves, 18 stale-record rejections, and three automatic dialog closures after switching the stock mode. Three quantity-conflict cases succeeded after closing and reopening the editor. Each rejected submission kept the peer's saved state and the old input text. The guard compares JSON.stringify(currentRecord) with the captured original string. Reordering equal-valued properties and making omitted false flags explicit each caused three rejections. Changing a quantity and then restoring its original representation allowed all three old forms to save. These are content-comparison boundaries, not revision-history or arbitrary-concurrency guarantees. All final states matched in both tabs and after reload, with no recorded HTTP requests, page errors or console issues. Tests used synthetic records and a 390×844 CSS-pixel, touch-enabled desktop browser context with working storage; no real inventory or physical phone was involved. [Script](../../bench/2026-12-01/stock-editor-conflicts.py) · [Results](../../bench/2026-12-01/stock-editor-conflicts-results.json) · [Shared harness](../../bench/2026-12-01/browser_common.py)

## 问题与方法

此前的库存扣减研究关注整顿饭确认，删除研究关注数据范围。本次把对象缩小到“已经打开的一条库存编辑窗口”：另页改动后，旧窗口的值是否仍能保存；若不能，旧输入是否保留。 [扣减实验](../2026-11-21/finish-consistency.md) · [删除范围实验](../2026-11-22/deletion-scope.md)

应用打开编辑窗口时，保存食材编号、当时库存模式和该条记录的 JSON 字符串。提交前从当前账本取出同一食材，再比较字符串；不一致就返回提示。changeBook 还检查当前模式是否一致。storage 事件会同步模型并渲染页面，在模式改变时关闭已打开的对话框。 [捕获原记录](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/79e92c5a65e4485072992cabb381e0f53bb882df/index.html#L3929) · [保存校验](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/79e92c5a65e4485072992cabb381e0f53bb882df/index.html#L4458) · [跨页事件处理](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/79e92c5a65e4485072992cabb381e0f53bb882df/index.html#L4520)

每组使用新的浏览器上下文，含编辑页与修改页。通过 file URL 打开固定公开 HTML，启用离线、触摸、手机参数、简体中文与上海时区，视口为 390×844 CSS 像素。夹具设置自己的两人份账本、空菜单、空做菜记录，保留默认示例账本，另存大米 500 克作为无关食材。三种目标如下。

| 食材编号 | 原量 | 旧窗口拟保存量 | 数量单位 |
| --- | ---: | ---: | --- |
| tomato | 200 | 240 | 克 |
| egg | 6 | 8 | 个 |
| firm-tofu | 300 | 360 | 克 |

除专门测试缺省字段的情景外，目标记录含 quantity、priority:false、estimated:false。编辑页用实际按钮打开窗口并填入拟保存量；修改页通过公开 MealModel.update 执行指定改动，等待编辑页同步到修改后的状态，再用原窗口保存。三种食材分别跨十一种情景，共 33 组。这里有明确先后次序，没有同时发起随机写入。

脚本独立构造预期完整状态，检查应用 localStorage、两页模型，以及两页分别刷新后的状态。拒绝情景还检查错误文字、窗口仍打开和输入值保留。仅“数量变化”情景继续通过关闭、重开、填写和保存验证恢复路径。模式切换情景检查自动关闭，没有向已经关闭的窗口强行分发提交。

## 首次处理的结果

每行有三组，分别对应三种食材。下表的“接受”与“拒绝”指第一次保存，后续重试另计。

| 另页动作或对照 | 首次处理 | 检查到的状态 |
| --- | --- | --- |
| 记录保持原样 | 接受 3 组 | 目标更新到拟保存量 |
| 仅大米改为 700 克 | 接受 3 组 | 目标更新，大米 700 克保留 |
| 目标数量加 10 原生单位 | 拒绝 3 组 | 保留另页数量及旧窗口输入 |
| 目标 priority 改为 true | 拒绝 3 组 | 保留另页旗标及旧窗口输入 |
| 目标 estimated 改为 true | 拒绝 3 组 | 保留另页旗标及旧窗口输入 |
| 只交换目标字段插入顺序 | 拒绝 3 组 | 数量与两个假值不变 |
| 缺省假值改为显式 false | 拒绝 3 组 | 数量和旗标的界面含义不变 |
| 数量加 10，再恢复原表示 | 接受 3 组 | 旧窗口拟保存量覆盖恢复后的目标 |
| 删除目标记录 | 拒绝 3 组 | 不重新创建已删除目标 |
| 仅人数改为 3 | 接受 3 组 | 人数 3 保留，目标更新 |
| home 切换为 demo | 自动关闭 3 组 | home 库存不变，当前模式为 demo |
| 合计 | 接受 12、拒绝 18、关闭 3 | 共 33 组 |

18 组拒绝均显示“这项库存已变化，请关闭后重新打开。”，没有在这次拒绝中覆盖修改页状态，旧输入仍为 240、8 或 360。数量变化的 3 组随后重开窗口，分别读到 210 克、16 个、310 克，重新填写拟保存量后成功保存。因此最终结果 JSON 中，这三组保留了首次拒绝证据与重试后的最终状态，不能把最终成功反算成首次接受。

全部 33 组的最终完整状态在两页及两页刷新后均相符。观察期间没有记录到页面错误、控制台警告或错误、HTTP/HTTPS 请求。跨页面通知是同一浏览器上下文中的本机存储行为，不是设备间同步。 [HTML Web Storage](https://html.spec.whatwg.org/multipage/webstorage.html#the-localstorage-attribute)

## 字符串比较的两类边界

第一类是表示不同而界面含义相同。以番茄为例，原记录是 `{"quantity":200,"priority":false,"estimated":false}`，另页改为 `{"estimated":false,"priority":false,"quantity":200}`。三个值都相同，但输出字符串的键序不同，因此旧窗口被拒绝。缺省假值情景则由 `{"quantity":200}` 改为包含两个显式 false 的记录，也得到拒绝。

JSON.stringify 按对象的可枚举自身属性序列化；普通字符串键的顺序与对象属性顺序有关。它不是忽略键序的业务对象相等函数。实验中的六次拒绝符合这一实现，不应描述为另页已经改变实际数量。 [ECMAScript JSON.stringify](https://tc39.es/ecma262/multipage/structured-data.html#sec-json.stringify) · [普通对象键顺序](https://tc39.es/ecma262/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinaryownpropertykeys)

第二类是期间有改动、当前内容已恢复。修改页先改变目标数量，再把同一记录恢复到原量与原属性表示。编辑页随后保存，三组全部成功。结合代码可知，这条检查没有使用递增修订号：它能发现当前表示与原表示不同，不能据此推断“打开后从来没有被改过”。本次只验证这条确定的改后恢复路径，未据此宣称存在任意时序下的数据丢失。

如果后续产品要求按“任意修订发生过”判冲突，应另行设计修订标识；如果希望等价旗标表示不产生冲突，则需明确定义比较字段与缺省值规则。这两种目标并不自动相同，本次论文没有修改应用实现。写入路径在可用时会请求 Web Lock，但这不把单条记录的字符串检查变成版本检查。 [发布版更新函数](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/79e92c5a65e4485072992cabb381e0f53bb882df/index.html#L3631)

## 环境、局限与复现

实测为 Windows 10 AMD64、Python 3.11.3、Playwright 1.62.0、Edge 158.0.4370.45。HTML 为 2,263,560 字节，SHA-256 为 `f428a0c2d2f8de7af2f3ac7435635af5c054d77110c5c6dd49300cdc1b2839d4`。没有可用的 Browser 插件，采用常规 Playwright，测试仅使用合成食材记录，不读取个人身份信息或已登录浏览器数据。

这不是并发算法的形式证明。样本不覆盖任意多标签页时序、写入配额失败、锁不可用、程序崩溃、其他浏览器或设备，也没有检查微信内浏览器与真实手机。本次 estimated 标记变化用于触发记录冲突，不用于验证估算重量的准确性。 [Playwright 隔离上下文](https://playwright.dev/python/docs/browser-contexts) · [设备模拟范围](https://playwright.dev/python/docs/emulation)

在仓库根目录运行。默认使用 Playwright Chromium；本次使用本机 Edge。脚本需要相邻 browser_common.py，任一状态断言失败时非零退出。`--html` 可选择固定文件，`--screenshots` 可保存冲突现场到本机。

```sh
python -m pip install playwright==1.62.0
python -m playwright install chromium
python bench/2026-12-01/stock-editor-conflicts.py
python bench/2026-12-01/stock-editor-conflicts.py --channel msedge --output stock-editor-conflicts-rerun.json
```

结果保存每组完整的初始状态、修改页状态、首次处理、旧输入、重试与最终状态。素材来自公开包及合成数量，不包含个人库存、做菜记录或私有后台。 [固定版 HTML](https://raw.githubusercontent.com/zhetao068-lgtm/zaoyoushu-kitchen/79e92c5a65e4485072992cabb381e0f53bb882df/index.html) · [来源与许可](../../DATA-SOURCES.md)
