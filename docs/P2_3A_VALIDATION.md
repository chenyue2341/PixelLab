# P2.3A 色彩检查点

## A 项目与范围

课程原创桌面修图软件，任务书 §3 BAS-09、10、13、14，支持 EXP-01/02、UI-01 与 PRJ-01 至 04。用户转达 P2.2 工程 PASS 并连续授权 P2.3A/B。基线取上期交接、本地和 GitHub main 实时一致的提交，详见 C。P2.2 人工仍 PENDING。原 97 项复跑通过。色彩已接入，接续 BAS-11、12。文字、高级模块、集成及个人报告与小组答辩沿 PROJECT_PLAN.md 待办。

## B 复核与数值

以项目根目录为工作目录，下表为实际命令，使用项目 .venv/Scripts/python.exe。原始输出在 ZIP 的对应 handoff 子目录，测试日志列出全部用例。Windows Qt 实例由脚本驱动，固定文件对话框，QWidget.grab 抓取应用窗口。截图和控件操作均属自动化。环境、机器日期与设备倍率见 gui.txt，依赖见 requirements.txt。原创 NumPy 合成靶图由项目生成，可用于本项目和课程演示，无外部照片。原创图标及系统字体来源见 docs/UI_DESIGN.md。性能输入由靶图最近邻扩至 3840×2160 RGB，计时从设置滑块到 Qt 处理事件返回，含全尺寸预览和画布更新，排除加载与导出。连续组为无间隔程序赋值，无法据此判定真人拖动帧率。

| ZIP 内 handoff/P2_3A | 命令 |
| --- | --- |
| baseline.txt（P2.2） | .venv\\Scripts\\python.exe -m pytest -v --tb=short |
| check.txt（优化前专项） | .venv\\Scripts\\python.exe -m pytest -v --tb=short tests/test_color.py tests/test_editor_chrome.py |
| tests.txt（最终全量） | .venv\\Scripts\\python.exe -m pytest -v --tb=short |
| gui.txt、PNG | .venv\\Scripts\\python.exe tools/p23_evidence.py |

算法见 [架构](ARCHITECTURE.md)，源码 algorithms/color.py、ui/tonal.py、ui/__init__.py。tests/test_color.py 及 tests/test_editor_chrome.py 追加 12 项，导航断言随注册表扩充。共 109 项通过。patches.png 为 720×420 RGB 原色、中性灰和渐变。以下均从同一输入独立生成，名称.png 为窗口，名称_result.png 为全尺寸应用图。每组均检查预览、应用、回读与独立调用相同。

| 需求 | 参数与观察 | 判定 |
| --- | --- | --- |
| BAS-09 | (180,120,60) 饱和度 −100 得 (120,120,120)，+100 得 (240,120,0)。gray 全部去色 | PASS |
| BAS-10 | primaries +120° 红→绿→蓝→红，+480° 同值。明度 ±100 到白黑，灰阶旋转增饱和仍灰。combined 五项依次 −36、40、16、−20、28，最大通道差 186 | PASS |
| BAS-13 | 灰 128 在 −100/+100 得 (78,128,178)/(178,128,78)，见 warm | PASS |
| BAS-14 | 灰 128 在 −100/+100 得 (103,178,103)/(153,78,153)，见 green | PASS |
| PRJ-01/02/03 | RGB 与 RGBA 零值恒等、透明保护，数值联动、归零、连续拖动、视图矩阵、取消、一次应用、撤销重做、全尺寸 PNG 回读及恢复 | PASS |

色相 15/30/45° 分别 124.71、129.14、123.71 ms。连续 46–85° 至松手 122.87 ms。优化前工作稿见 initial.txt（同命令，历史日志，旧版数组取模和浮点拷贝，未单独提交），首轮 344.85–353.84 ms。现采用分块、原位环绕、跳过无效轴和 OpenCV 饱和转换。同尺寸直接复用全分辨率候选，40 ms 拖动合并。同步期间仍可能短暂停顿。

## D 总控审查

开发方建议色彩工程 PASS。请审查组合裁切、经验色偏和手动缩放下的响应。真人清单 PENDING。依连续授权检查点后可进入 P2.3B，完整交接后须待总控审查和用户授权。
