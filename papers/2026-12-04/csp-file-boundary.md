# 离线 HTML 内嵌 CSP 的运行时阻断与文件信任边界

*Runtime enforcement and file-trust boundaries of inline CSP in offline HTML*

灶有数工程论文 · 北京时间 2026 年 12 月 4 日

## 摘要

发布包内的脚本哈希核对通过之后，还需要区分浏览器执行许可与下载文件来源可信度。本实验从公开 HTML 生成十种仅在临时目录存在的无害副本，在两种手机视口下共运行 20 组浏览器流程。原文件的 12 段脚本与 1 段样式哈希均匹配。固定原策略时，新增脚本、新增样式和只加一个换行的原脚本各在两个视口中触发阻断；首段脚本被阻断的两组出现六个后续运行错误且列表为空。更新对应许可后执行恢复；同时改写策略、移除策略或在策略之前插入的无害标记脚本均能执行，普通正文文字也能改变。20 组断言全部符合预期，18 组完成搜索。结果说明该自包含策略限制运行时资源，却不提供整份文件的独立来源认证。 [实验脚本](../../bench/2026-12-04/csp-file-boundary.py) · [完整结果](../../bench/2026-12-04/csp-file-boundary-results.json)

## English abstract

We generated ten benign temporary variants of the public offline HTML and opened each at 320×568 and 390×844 CSS pixels, producing 20 browser runs. All 12 original script hashes and the original stylesheet hash matched their embedded policy. With the original policy unchanged, an unlisted script, an unlisted stylesheet, and a newline-only change to the first script each caused enforcement in both viewports: six runs recorded one policy violation apiece. Blocking the first script left the recipe list empty and produced six downstream page errors per run. Updating the matching allowance restored execution. Benign markers executed when the policy was rewritten with them, removed, or encountered after the marker script; plain body text also changed without a violation. All 20 scenario assertions matched expectations, and 18 app-ready runs completed a recipe search. No HTTP requests were recorded. These local-file observations distinguish resource execution controls from independent file provenance; they do not test signatures, server-delivered policies, other engines or real phone browsers. [Script](../../bench/2026-12-04/csp-file-boundary.py) · [Results](../../bench/2026-12-04/csp-file-boundary-results.json)

## 问题与方法

首发校验重算了当时版本的脚本与样式哈希。本次改用当前固定公开文件，检查浏览器是否实际执行或拒绝对应资源，并测试“能控制整个下载文件”的条件。首发记录是 2,212,699 字节、11 段脚本；本次输入为 2,263,560 字节、12 段脚本，均不是对同一字节快照的重复计数。 [首发校验](../02-local-pantry-security.md) · [当前固定版策略](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/2ac672a32c7c9615916fda6b99ceba6fa09781f9/index.html#L7)

脚本先重算当前文件全部 12 段内嵌脚本和 1 段样式的 SHA-256，确认许可中均含对应值。随后只在系统临时目录生成十种副本，原 index.html 字节保持不变。无害脚本仅把专用全局计数器加一；样式仅设置专用 CSS 自定义属性；正文改动仅添加“合成页面标记”。它们不访问库存、凭据或外部地址。

每组使用独立 Playwright 上下文，以 file URL 加载副本，启用离线、触摸、手机参数、简体中文和上海时区。两种视口为 320×568 和 390×844 CSS 像素。观察包括标记计数、计算后样式值、正文标记、MealCatalog 与 MealModel 是否存在、初始菜谱行数、securitypolicyviolation 事件、控制台及页面错误。

事件观察器由测试框架在文档初始化时注册；待测脚本和样式本身都由修改后的 HTML 正常解析，不用 Playwright.evaluate 代替它们执行。页面加载后保留 120 毫秒供异步策略事件送达，这段等待不是性能测量。对预期可运行的 18 组，继续用实际搜索框、提交按钮查询“番茄炒蛋”，检查第一条标题。 [Playwright 上下文隔离](https://playwright.dev/python/docs/browser-contexts)

## 十种副本的结果

下表每行在两个视口中结果相同，各代表两组。阻断事件均为 enforce，blockedURI 均为 inline。

| 临时副本 | 标记或应用行为 | 每组策略事件 |
| --- | --- | ---: |
| 原样对照 | 应用正常，搜索通过 | 0 |
| 原策略后追加未列入许可的脚本 | 标记不执行，应用搜索通过 | 1，script-src-elem |
| 追加脚本并把其哈希加入策略 | 标记执行一次，应用搜索通过 | 0 |
| 首段原脚本只多一个换行，保留旧哈希 | 首段被阻断，模型不可用，列表为空 | 1，script-src-elem |
| 同一换行副本更新对应哈希 | 模型与列表恢复，搜索通过 | 0 |
| 原策略下追加未列入许可的样式 | 自定义属性未生效，应用搜索通过 | 1，style-src-elem |
| 追加样式并把其哈希加入策略 | 自定义属性生效，应用搜索通过 | 0 |
| 增加普通正文文字 | 文字改变，应用搜索通过 | 0 |
| 移除策略标签后追加脚本 | 标记执行一次，应用搜索通过 | 0 |
| 在原策略标签之前插入脚本 | 标记执行一次，应用搜索通过 | 0 |

共六组观察到策略事件，各一条，并各有一条对应控制台信息。其余十四组没有记录到策略事件或控制台警告、错误。首段脚本被阻断的两组，各出现六个后续页面错误，首个为 MealCatalog is not defined；其他十八组没有页面错误，且都完成了搜索。全部二十组没有 HTTP/HTTPS 请求。

两组原脚本阻断属于预先设计的故障，不能把“界面空白”当作没有原因的加载失败，也不能将本实验报告为所有组都无错误。截图观察同样显示：换行但未更新哈希的副本仍有页面外壳，菜谱主体未能生成。实验最终核对原发布文件未改变。

## 运行时许可与文件来源

在原策略已经生效且许可未变的三个改动中，浏览器确实拒绝了不匹配资源。这里的换行是当前 LF 输入中的一个额外字符，哈希匹配没有把它当作无关格式变化忽略。这说明只改程序而不重新生成匹配策略，可能使合法发布副本无法运行。 [CSP3 内联匹配算法工作草案](https://www.w3.org/TR/2026/WD-CSP3-20261027/#match-element-to-source-list)

策略和代码一起改写的样例也表明：持有并能修改整份离线文件的人，可以生成一份内部哈希自洽但内容已经变化的副本。单独的普通正文修改同样未触发脚本或样式策略。因此，从本实验可推断，嵌在同一可编辑文件里的许可列表不能独立确认整份文件来自哪个发布者。此处未执行外部签名验证，不给出超出实验的防篡改保证。

策略之前的标记脚本执行，与 meta 策略在解析后才约束后续内容的规则相符。该样例是加载前编辑文件，不是加载后修改已生效 meta 标签。CSP3 对两者作了区别；本文引用的是 2026 年 10 月 27 日版本的工作草案。 [CSP3 meta 策略交付说明](https://www.w3.org/TR/2026/WD-CSP3-20261027/#meta-element)

这些结果支持两类分别进行的核对：构建时检查资源与许可是否匹配，分发时用独立取得的固定提交或校验记录比对文件。需要签名或服务器响应头策略的场景，应另行设计并验证；本实验没有部署或测量这些机制。公开源码仍按公开仓库方式提供，执行许可本身不构成源码保密措施。

## 环境、局限与复现

实测为 Windows 10 AMD64、Python 3.11.3、Playwright 1.62.0、Edge 158.0.4370.45。没有可用的 Browser 插件，采用常规 Playwright 和临时上下文。原 HTML 的 SHA-256 为 `f428a0c2d2f8de7af2f3ac7435635af5c054d77110c5c6dd49300cdc1b2839d4`。结果保存每份副本的字节数与 SHA-256，错误文字做了路径清理，不包含本机私人目录。

范围只包含这一浏览器引擎、file URL、当前 LF 编码文件和两种模拟视口。没有真实手机、微信内浏览器、任意注入入口、网络外发、外部响应头策略、签名、磁盘恢复或完整威胁模型评估。120 毫秒观察窗也不是所有异步行为均已穷尽的保证。实验没有关闭原文件的安全策略，没有把放宽后的副本用于生产发布。

在仓库根目录运行。默认使用 Playwright Chromium，本次使用已安装的 Edge。临时副本在运行结束后清理，策略不符或行为与预期不同会令脚本非零退出。`--html` 可选固定输入，`--screenshots` 可把现场保存在指定本机目录。

```sh
python -m pip install playwright==1.62.0
python -m playwright install chromium
python -B bench/2026-12-04/csp-file-boundary.py
python -B bench/2026-12-04/csp-file-boundary.py --channel msedge --output csp-file-boundary-rerun.json
```

新增材料只使用公开程序和无害合成标记；原菜谱数据及其来源许可未改写。 [固定版 HTML](https://raw.githubusercontent.com/zhetao068-lgtm/zaoyoushu-kitchen/2ac672a32c7c9615916fda6b99ceba6fa09781f9/index.html) · [来源与许可](../../DATA-SOURCES.md)
