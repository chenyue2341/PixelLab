# P2.3 色彩和细节工程交接

## A 项目状态

课程桌面修图软件，任务书 §3 基础编辑 BAS-09、BAS-10、BAS-11、BAS-12、BAS-13、BAS-14，关联 UI-01、PRJ-01 至 04、EXP-01/02。总控经用户转达已通过 P2.2 工程，授权连续完成 A/B。基线 0b3a66e432694bd5a119fcbc8b0c07288b79a108 在上期交接、开发前本机与实时 main 一致，97 项复跑通过。A 在 de45fe99470b1f6c00b9e4cc1013bf103bc96571 独立完成 109 项并推送出包，B 再增 28 项。最终提交和实际文件见 C。当前已完成本期六项，后续基础文字、高级功能、集成实验、个人报告和小组答辩沿 PROJECT_PLAN.md 待办。

## B 复现步骤及证据

以项目根目录为工作目录，下表为实际命令，使用项目 .venv/Scripts/python.exe。原始输出在 ZIP 的对应 handoff 子目录，测试日志列出全部用例。Windows Qt 实例由脚本驱动，固定文件对话框，QWidget.grab 抓取应用窗口。截图和控件操作均属自动化。环境、机器日期与设备倍率见 gui.txt，依赖见 requirements.txt。原创 NumPy 合成靶图由项目生成，可用于本项目和课程演示，无外部照片。原创图标及系统字体来源见 docs/UI_DESIGN.md。性能输入由靶图最近邻扩至 3840×2160 RGB，计时从设置滑块到 Qt 处理事件返回，含全尺寸预览和画布更新，排除加载与导出。连续组为无间隔程序赋值，无法据此判定真人拖动帧率。RGBA 性能样本也采用最近邻扩大。命令中路径相对仓库，日志取合并标准输出和错误流。打包及 Git 核对命令见 commands.txt，push.txt 省略账户路径。默认 SSH 初次查询认证失败，逐命令使用本机系统 OpenSSH 后实时核对成功。

| ZIP 内 handoff/P2_3/A | 命令 |
| --- | --- |
| baseline.txt（P2.2） | .venv/Scripts/python.exe -m pytest -v --tb=short |
| check.txt（优化前专项） | .venv/Scripts/python.exe -m pytest -v --tb=short tests/test_color.py tests/test_editor_chrome.py |
| tests.txt（最终全量） | .venv/Scripts/python.exe -m pytest -v --tb=short |
| gui.txt、initial.txt | .venv/Scripts/python.exe tools/p23_evidence.py |

上表为检查点记录，本包在 handoff/P2_3/A 下保留其文本证据，图像在最终 HEAD 重新生成。色彩专项实现、原理、输入与测试矩阵见 [A 验收](P2_3A_VALIDATION.md) 及 [架构](ARCHITECTURE.md)。下表均在 handoff/P2_3，命令前缀为 `.venv/Scripts/python.exe`。

| 日志 | 参数 | 结果与版本 |
| --- | --- | --- |
| check.txt | -m pytest -v --tb=short tests/test_filters.py tests/test_editor_chrome.py | 调优前 37 项通过 |
| optimized.txt、retry.txt | -m pytest -v --tb=short tests/test_filters.py | 优化编辑中行首缩进错误，收集失败。修正缩进后 27 项通过，随后补高斯数值参照和切页测试 |
| initial.txt、tuning.txt、gui.txt | tools/p23_detail_evidence.py | 依次为调优前、调整卷积与写回后、切页修复后的最终实测。前两版为工作稿，无独立提交 |
| tests.txt | -m pytest -v --tb=short | 最终全量 **137 通过，0 失败**，用例逐条列出，包含原 97 项和全部新增用例 |

### 需求与图像

- 色彩 BAS-09、BAS-10、BAS-13、BAS-14。patches 输入，原色色相 +120° 循环，饱和度 −100 去色，色温 +100 偏暖，色调 −100 偏绿，组合参数见 gui.txt。五组窗口、应用图及数值见 本包 handoff/P2_3 下的同名文件和本次日志。色温采用编码 RGB 经验偏移，极端调整有色域裁切。
- 细节 BAS-11、BAS-12。algorithms/filters.py 与 ui/tonal.py、ui/__init__.py 连接到现有文档与画布。edge_noise.png 为 720×420 RGB，上方阶跃 80→160，下方固定种子 23 的 N(128,18²) 噪声，四舍五入限幅。统计 R 通道第 80 行第 360 与 359 列之差和 [220:380,100:620] 区域总体方差。坐标从 0 起。以同一输入独立执行，名称.png 为真实预览窗口，名称_result.png 为应用后像素，预览、应用与回读逐值核对。强度依次为锐化、平滑。

| 图像 | 强度 | 相邻梯度 | 方差 |
| --- | --- | ---: | ---: |
| edge_noise | 0、0 | 80.0 | 322.27347 |
| sharp | 50、0 | 134.0 | 1163.11162 |
| smooth | 0、50 | 16.0 | 6.92826 |
| both | 65、25 | 46.0 | 64.67711 |

锐化 50 使边缘两侧达到 53 和 187，增强局部反差，同时放大噪声和过冲。平滑 50 抑制波动也使阶跃过渡变宽，联合参数在两者间折中。均为合成样例。边界、公式、Alpha 归一化及库职责见 docs/ARCHITECTURE.md。

- alpha.png 改第 320–399 列覆盖率为 64，400 列起全透明藏绿。weighted 锐化 35、平滑 75 后 Alpha 变化 0，隐藏 RGB 保留，替换为隐藏品红后可见通道差异 0。tests/test_filters.py 覆盖极小图、常量、极值、半透明解析权重、全透明、镜像边界及分条连续。
- PRJ-01 至 04。tests/test_editor_chrome.py、tests/test_filters.py 驱动真实控件，检查数值联动、归零、取消与组合拖动从当前重新计算，页面切换停表，缩放取景矩阵、历史单步、恢复、重做和全尺寸 RGBA 1280×720 PNG 导出逐值回读。导航只扩展已接入项。代码与依赖均在 ZIP。

### 4K 全分辨率预览

| 工具 | 逐次设置 15、30、45 的耗时 ms | 连续 46–85 至释放 ms |
| --- | --- | ---: |
| RGB 色相 | [147.17, 137.34, 133.81] | 137.4 |
| RGB 锐化 | [126.52, 124.34, 126.46] | 126.68 |
| RGB 平滑 | [92.41, 102.26, 111.11] | 135.93 |
| RGBA 固定锐化 35 调平滑 | [424.32, 435.26, 455.91] | 525.41 |

40 ms 定时器合并拖动，松手立即刷新。RGBA 连续组初测 920.02 ms，使用 OpenCV 多通道乘除、饱和转换与蒙版写回后见上表。保留全图候选，应用复用。计时依赖硬件、图像及事件调度。最大尺度、巨幅文件与低内存设备仍有同步阻塞和历史预算风险。

## D 总控审查与停止

开发方建议工程 PASS，真人 PENDING。请总控检查高强度锐化光晕、噪声与细节折中、色偏裁切、4K 透明图响应。总控裁定、实机体验回填及后续阶段授权待用户处理。停在 P2.3，下一项原计划 BAS-15 文字，须经审查及明确授权后启动。
