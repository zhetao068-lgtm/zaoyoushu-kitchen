# 离线菜谱文件的路径变化与库存恢复

*Pantry recovery after changing the path of an offline recipe file*

灶有数工程论文 · 北京时间 2026 年 12 月 11 日

## 摘要

离线版被复制或重新打开时，库存能否恢复取决于浏览器实际使用的存储区域。本实验使用三个独立的 Edge 测试配置，每组通过页面录入不同的合成库存，再观察九种打开方式，共 27 次。同一配置下的刷新、另开标签页、变化地址片段或查询参数、同目录改文件名、跨目录副本、中文路径，以及关闭浏览器后重开，24 次都恢复了原库存。新配置打开同一文件的 3 次均没有库存记录。所有 HTML 副本的内容在实验前后逐字节一致。 [实验脚本](../../bench/2026-12-11/offline-file-storage.py) · [逐组读回结果](../../bench/2026-12-11/offline-file-storage-results.json)

## English abstract

We recorded distinct synthetic tomato and egg quantities through the public offline UI in three separate Edge profiles. Nine opening conditions per trial produced 27 observations. All 24 observations in the seeded profile recovered the same stock, including a refresh, a new tab, fragment and query changes, three byte-identical copies at different paths, and a full browser relaunch using the same profile. All three fresh-profile controls opened the original file with an empty pantry and no application storage key. Each HTML copy was byte-identical to the release before and after the trial. The results characterize the tested Windows Edge configuration and distinguish successful recovery from the contents of the HTML file itself. [Script](../../bench/2026-12-11/offline-file-storage.py) · [Results](../../bench/2026-12-11/offline-file-storage-results.json)

## 问题与方法

此前的恢复实验用合成存储接口区分有效记录、错误记录与写入异常。本次用实际 Edge 测重开原地址、换文件名或打开副本时，页面能否读回已录入的数量。公开版从 localStorage 读取应用存储键，再将通过校验的内容放入库存模型。实验同时记录原始存储键是否存在、键中的合成数量以及应用看到的数量。 [此前的库存恢复研究](../2026-11-19/storage-recovery.md) · [公开版读取实现](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/eced9c941db7d1492a663e85a6f57d317f1443c0/index.html#L3596) · [WHATWG Web Storage](https://html.spec.whatwg.org/multipage/webstorage.html#the-localstorage-attribute)

每组从同一公开 HTML 字节创建四份文件。原文件、同目录改名副本、另目录同名副本，以及中文目录下的中文文件名副本，都在同一块本机磁盘的临时目录。用 Playwright 启动新的持久浏览器配置，分别从原地址录入番茄 321、654、987 克和鸡蛋 7、11、13 个。每组先在当前进程检查文件地址变体，再关闭进程并用原配置目录重开。最后用空白配置打开原地址作为对照。 [Playwright 持久浏览器配置接口](https://playwright.dev/python/docs/api/class-browsertype#browser-type-launch-persistent-context)

## 路径与配置的观测结果

| 打开方式 | 组合数 | 原存储键存在 | 读回两项原值 |
| --- | ---: | ---: | ---: |
| 同一标签、原地址刷新 | 3 | 3 | 3 |
| 同一配置、原地址新标签 | 3 | 3 | 3 |
| 同路径，片段切换为库存页 | 3 | 3 | 3 |
| 同路径，加查询参数 | 3 | 3 | 3 |
| 同目录，另一文件名 | 3 | 3 | 3 |
| 另目录，同名文件 | 3 | 3 | 3 |
| 中文目录与中文文件名 | 3 | 3 | 3 |
| 浏览器进程重开，沿用保存过的配置 | 3 | 3 | 3 |
| 原地址，空白浏览器配置 | 3 | 0 | 0 |

24 次恢复中，存储键和应用模型的两项数量逐次吻合。每组结束后，全部副本的字节都与发布文件一致。27 次打开的 origin 字符串均为 `file://`，使用空白配置的 3 次读到的是空库存。 [逐次存储与模型结果](../../bench/2026-12-11/offline-file-storage-results.json)

URL 标准给本地文件的源处理留有实现空间，MDN 也指出 file 地址的 localStorage 行为可随浏览器变化。因此，同一配置下这些副本能读回数据，是这次测试的观测。在另一版本、另一系统或不同容器里打开文件，需要重测。 [WHATWG URL 源算法](https://url.spec.whatwg.org/#concept-url-origin) · [MDN 对文件地址存储行为的说明](https://developer.mozilla.org/en-US/docs/Web/API/Window/localStorage)

## 环境、局限与复现

实测环境为 Windows 10 AMD64、Python 3.11.3、Playwright 1.62.0 和 Edge 158.0.4370.61。使用 390×844 CSS 像素、触摸、简体中文、上海时区和离线上下文。27 次打开及对应的录入过程中，受监测页面的 HTTP/HTTPS 请求、页面异常、控制台警告和错误均为零。公开 HTML 为 2,263,560 字节，SHA-256 为 `f428a0c2d2f8de7af2f3ac7435635af5c054d77110c5c6dd49300cdc1b2839d4`。实验只使用临时测试配置和合成库存，应用宿主或浏览器升级后的行为需独立观察。 [固定版 HTML](https://raw.githubusercontent.com/zhetao068-lgtm/zaoyoushu-kitchen/eced9c941db7d1492a663e85a6f57d317f1443c0/index.html) · [菜谱来源与许可](../../DATA-SOURCES.md)

在仓库根目录执行。当前结果使用本机 Edge。脚本也支持默认 Playwright Chromium，需先安装对应浏览器。通过 `--html` 可以指定固定版文件。

```sh
python -m pip install playwright==1.62.0
python -B bench/2026-12-11/offline-file-storage.py --channel msedge --output offline-file-storage-rerun.json
```
