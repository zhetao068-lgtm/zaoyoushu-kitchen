# 菜谱弹窗的键盘焦点进入、切步与返回

*Keyboard focus when opening, navigating, and closing recipe dialogs*

灶有数工程论文 · 北京时间 2026 年 12 月 5 日

## 摘要

从菜谱列表打开弹窗后，关闭与切步会决定键盘用户从哪里继续操作。本实验在两个手机视口与一个桌面视口中，对六条路径分别用 Escape 和关闭键退出，得到 36 组。每组被测弹窗打开后首先聚焦关闭键。直接查看三类菜谱及取消缺料提示的 24 组关闭后回到原按钮。库存够用或接受少量调整后开做的 12 组保存菜单，列表重建，关闭后焦点落到 body，按两次 Tab 才到页首品牌链接。30 组步骤操作到第 2 步时焦点保留在下一步按钮，退回第 1 步时上一步按钮被隐藏，焦点落到 body，再按 Tab 回到下一步。 [实验代码](../../bench/2026-12-05/dialog-keyboard.py) · [逐组键盘轨迹](../../bench/2026-12-05/dialog-keyboard-results.json)

## English abstract

We exercised six recipe and shortage dialog routes in two mobile viewport configurations and one desktop configuration, each with Escape and keyboard activation of the close button. All 36 target dialogs initially focused the close button. The original launcher regained focus in all 24 read-only details or shortage dismissal cases. Both cooking routes save a menu and rebuild the list. In all 12 cooking cases, the original launcher was detached, closing left document.activeElement at body, and two further Tab presses reached the brand link at the top of the page. In all 30 recipe step flows, moving forward to step 2 retained focus on the next button. Moving back to step 1 hid the previous button and reset activeElement to body, with the next Tab returning to the next-step control. Among 576 Tab and Shift+Tab samples from open dialogs, 492 focused a control inside the dialog and 84 had no application control focused. No sampled keypress focused a background application control. Results cover the specified desktop Edge configurations and synthetic stock. [Script](../../bench/2026-12-05/dialog-keyboard.py) · [Focus traces](../../bench/2026-12-05/dialog-keyboard-results.json)

## 问题与方法

此前的手机实验测量控件尺寸，做菜进度实验记录关闭并重开后的步骤。本次使用键盘事件，检查打开时的初始焦点、步骤切换时的活动元素，以及关闭后能从哪里继续操作。 [手机流程研究](../2026-11-18/mobile-flow.md) · [进度恢复研究](../2026-11-20/step-recovery.md)

| 路径 | 样本与进入条件 |
| --- | --- |
| 查看定量菜 | 番茄炒蛋，用键盘激活菜名按钮 |
| 查看 HowToCook 参考菜 | 中式馅饼，用键盘激活看做法 |
| 查看内嵌扩充菜 | 三杯杏鲍菇，用键盘激活看做法 |
| 库存够用后开做 | 番茄炒蛋，番茄 280 克、鸡蛋 4 个 |
| 缺料调整后开做 | 番茄炒蛋，番茄 224 克、鸡蛋 4 个，在缺料提示中激活继续制作 |
| 退出缺料提示 | 番茄炒蛋，自己的库存为空，打开缺料提示后退出 |

每条路径在 320×568、390×844 和 1280×900 CSS 像素视口各验证两种关闭方式，共 36 组。前两个视口启用手机参数和触摸，所有组由 Playwright 发送真实浏览器键盘事件。每组以新的离线上下文打开同一个 file URL，准备合成的两人份库存后刷新，用完整菜名找到结果。实验先把焦点放到目标入口固定起点，再用 Enter 打开。此后的切步和关闭键均通过 Tab 或 Shift+Tab 实际到达，再用 Enter 激活。另一种退出方式直接发送 Escape。 [Playwright 键盘接口](https://playwright.dev/python/docs/api/class-keyboard#keyboard-press) · [设备模拟参数](https://playwright.dev/python/docs/emulation)

脚本记录 document.activeElement 对应的标签、标识、控件文字、所属弹窗及 document.hasFocus()。关闭后另外核对原入口这个具体 DOM 对象是否仍连接且聚焦。统计连续 Tab 和 Shift+Tab 时，将焦点在弹窗内、无应用控件聚焦、焦点在背景应用控件上分别计数。每组最后比对库存账本。两种开做路径只增加所选菜，缺料路径另保存应有的番茄用量调整。 [公开弹窗模板](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/fd080f3e0f61cd5fda40c7135bea60df46667eec/index.html#L852)

## 打开与关闭

六条路径各有 6 组，覆盖三个视口和两种关闭方式。36 个被测弹窗均把初始焦点放在自己的关闭键，用 Escape 或激活关闭键均成功关闭。

| 路径 | 关闭后的活动元素 | 从关闭状态再次按 Tab |
| --- | --- | --- |
| 查看定量菜 | 回到原菜名按钮，6 组 | 1 次到同一行的做这道 |
| 查看 HowToCook 参考菜 | 回到原看做法按钮，6 组 | 2 次到页首灶有数链接 |
| 查看内嵌扩充菜 | 回到原看做法按钮，6 组 | 2 次到页首灶有数链接 |
| 库存够用后开做 | body，原按钮已移出 DOM，6 组 | 2 次到页首灶有数链接 |
| 缺料调整后开做 | body，原按钮已移出 DOM，6 组 | 2 次到页首灶有数链接 |
| 退出缺料提示 | 回到原做这道按钮，6 组 | 2 次到页首灶有数链接 |

同一视口内，由直接查看番茄炒蛋和保存这道菜进入做菜的结果不同。两条做菜路径都先提交菜单再打开做法窗口，提交成功时会重新生成菜谱列表。旧按钮对象此时已经从 DOM 移除。关闭后活动元素是 body，文档当时仍有焦点。继续按 Tab 时，第一次没有聚焦页面控件，第二次到达页首品牌链接。直接查看同一道菜保留原列表，关闭后重新落在菜名按钮，下一次 Tab 便能到相邻的做这道。 [提交后重绘](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/fd080f3e0f61cd5fda40c7135bea60df46667eec/index.html#L3866) · [保存后打开做法](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/fd080f3e0f61cd5fda40c7135bea60df46667eec/index.html#L4092) · [列表重建](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/fd080f3e0f61cd5fda40c7135bea60df46667eec/index.html#L4225)

HTML 标准的弹窗流程会记录打开前的焦点供关闭时恢复。W3C 的模态弹窗指南建议在原入口已经不存在时，把焦点交给符合操作流程的控件。本样本中的返回位置差异表明，直接查看与保存后进入做菜需要分别检查。 [WHATWG HTML dialog](https://html.spec.whatwg.org/multipage/interactive-elements.html#the-dialog-element) · [W3C 模态弹窗键盘指南](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/#keyboard_interaction)

## 切步与连续按键

30 组做法窗口均验证第 1 步到第 2 步，再从第 2 步回到第 1 步。第一次切换后，活动元素仍是下一步按钮。第二次切换后，上一步按钮被隐藏，30 组的活动元素均为 body，弹窗保持打开。继续按一次 Tab，30 组均回到下一步按钮。公开版在第 1 步隐藏上一步，代码在更新文字和可见性时没有主动换焦点。 [逐步做菜渲染](https://github.com/zhetao068-lgtm/zaoyoushu-kitchen/blob/fd080f3e0f61cd5fda40c7135bea60df46667eec/index.html#L4155)

每组在首次打开后连续按 8 次 Tab 和 8 次 Shift+Tab。576 个观测中，492 个聚焦弹窗内控件。余下 84 个显示 activeElement 为 body 且 document.hasFocus() 为 false。没有观测到打开期间焦点落在背景的应用控件上。焦点记录来自页面文档，浏览器界面自身的具体焦点目标不在测量范围内。

## 环境、局限与复现

实测为 Windows 10 AMD64、Python 3.11.3、Playwright 1.62.0、Edge 158.0.4370.45。使用本机 Edge 的临时浏览器上下文。公开 HTML 为 2,263,560 字节，SHA-256 为 `f428a0c2d2f8de7af2f3ac7435635af5c054d77110c5c6dd49300cdc1b2839d4`。36 组均完成预期路径和账本检查，没有页面错误、控制台警告或错误、HTTP/HTTPS 请求。 [固定版 HTML](https://raw.githubusercontent.com/zhetao068-lgtm/zaoyoushu-kitchen/fd080f3e0f61cd5fda40c7135bea60df46667eec/index.html) · [菜谱来源与许可](../../DATA-SOURCES.md)

样本限于上述三道菜、指定库存及单一浏览器引擎。实验由已定位的入口开始，不评估用户从页首寻找入口需要的按键数。读屏播报、移动系统软键盘、实际触摸焦点、其他浏览器及所有菜谱的无障碍符合性仍需独立检查。

在仓库根目录运行。默认使用 Playwright 的 Chromium，本次用已安装的 Edge。可用 `--html` 指定公开快照，`--screenshots` 指定本机证据目录。结果文件包含每组逐次按键记录。

```sh
python -m pip install playwright==1.62.0
python -m playwright install chromium
python -B bench/2026-12-05/dialog-keyboard.py
python -B bench/2026-12-05/dialog-keyboard.py --channel msedge --output dialog-keyboard-rerun.json
```
