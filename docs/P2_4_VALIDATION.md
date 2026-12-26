# P2.4 文字工具与基础编辑验收

## A 项目状态与边界

目标是可演示且能解释算法的课程桌面修图软件。任务书 §3 对应 BAS-01 至 BAS-15，附带 UI-01、PRJ-01 至 04、EXP-01/02。用户转达总控对 P2.3A、P2.3 的工程裁定 PASS，并确认 P2.3 真人验收已完成。原 C1–C4、D1–D4 记录按交接快照保留，未提供的操作、缩放、逐项结果和截图沿用原证据状态。本次授权只覆盖 BAS-15 与基础编辑集成。P2.4 已实现 BAS-15 文字。BAS-01 至 BAS-15 全部走通自动化 GUI 组合流程，137 项既有回归与 38 项新增用例全部通过。P2.4 等待真人验收，工程建议与条件见 D。

起点是 f0f0924cb3ee1c90d859228e3ab66826b60416d0。开发前 main 工作区干净，跟踪 origin/main。已有交接、本地、缓存和 GitHub HEAD 与 main 实时查询一致，双向差为 0/0。最终版本和实际变更见交接 C 及 ZIP 清单。当前已接入构图、光照、色彩、曲线、细节和文字。P3 高级功能、P4 集成实验及 P5 个人报告与小组答辩沿 PROJECT_PLAN.md 保留。

## B 工程复核

### BAS 逐项核对

下表为本轮复核。代码路径相对 src/pixel_lab，测试路径相对 tests。每行的 PASS 只描述本机自动化。tests.txt 保存全部测试 ID，flow.txt 保存实际参数、各步尺寸和 SHA-256。组合流程逐次比对控件结果与对应算法调用，两者共用算法实现。独立预期另由像素、几何和历史用例验证。

| 编号 | 任务书功能 | 实现状态与位置 | 本次自动化和样例 | 真人状态 |
| --- | --- | --- | --- | --- |
| BAS-01 | 构图（裁剪） | 已完成 · ui、algorithms.geometry | PASS · 构图选 1:1，保留 x∈[200,1000)，y∈[0,800)。test_crop.py | 历史单保留 · 本期 PENDING |
| BAS-02 | 旋转（P1.2 升级） | 已完成 · ui、algorithms.geometry、state | PASS · 17.5° 后长宽各 1004，test_free_rotation.py 与 test_rotation_roundtrip.py | 历史单保留 · 本期 PENDING |
| BAS-03 | 光感 | 已完成 · ui、algorithms.tone | PASS · 设置 26，test_levels 和 test_order_and_alpha 检查分区响应 | 历史单保留 · 本期 PENDING |
| BAS-04 | 亮度 | 已完成 · ui、algorithms.tone | PASS · 设置 +7，test_levels 覆盖双向偏移和截断 | 历史单保留 · 本期 PENDING |
| BAS-05 | 曝光 | 已完成 · ui、algorithms.tone | PASS · 设置 +0.3 EV，test_light_panel 及 test_levels 核对线性增益 | 历史单保留 · 本期 PENDING |
| BAS-06 | 对比度 | 已完成 · ui、algorithms.tone | PASS · 设置 +10，test_levels 核对灰阶间距 | 历史单保留 · 本期 PENDING |
| BAS-07 | 曲线调整 | 已完成 · ui、algorithms.tone | PASS · 图上点 (105,124)，test_curve_panel 与 test_curve_knots 验证拖动、删除与查表 | 历史单保留 · 本期 PENDING |
| BAS-08 | 直方图均衡化 | 已完成 · ui、algorithms.histogram | PASS · 曲线后点均衡，test_cdf_and_equalization 核对低对比与常量样本 | 历史单保留 · 本期 PENDING |
| BAS-09 | 饱和度调整 | 已完成 · ui、algorithms.color | PASS · 设置 +26，test_primaries 与 test_hsl_independent 验证增减及去色 | P2.3 整体完成¹ · 本期 PENDING |
| BAS-10 | HSL | 已完成 · ui、algorithms.color | PASS · H −14°、S +26、L −8，test_hsl_independent 与 test_primaries 检查独立性及环绕 | P2.3 整体完成¹ · 本期 PENDING |
| BAS-11 | 锐化 | 已完成 · ui、algorithms.filters | PASS · 锐化 45，test_step_and_clipping 检查阶跃与饱和截断 | P2.3 整体完成¹ · 本期 PENDING |
| BAS-12 | 平滑 | 已完成 · ui、algorithms.filters | PASS · 平滑 16，test_noise 及 test_alpha_weights 检查方差及透明邻域 | P2.3 整体完成¹ · 本期 PENDING |
| BAS-13 | 色温 | 已完成 · ui、algorithms.color | PASS · 设置 +15，test_neutrals 核对冷暖双向 | P2.3 整体完成¹ · 本期 PENDING |
| BAS-14 | 色调 | 已完成 · ui、algorithms.color | PASS · 设置 +8，test_neutrals 核对绿和品红方向 | P2.3 整体完成¹ · 本期 PENDING |
| BAS-15 | 文字 | 已完成 · ui、algorithms.overlay | PASS · 两行中文与英文，拖动、合成、应用和回读。test_overlay.py、test_text_editor.py | 本期 PENDING |

¹ P2.3 整体完成依据用户确认。C1–C4、D1–D4 保留当期单据。BAS-01 至 08 按各自原记录查阅。本期独立回填 [P2.4 真人清单](P2_4_MANUAL.md)。人像禁用检查见 test_only_available_tools_navigate。

### 运行命令、基线与调试

项目根目录执行，解释器为 .venv/Scripts/python.exe。运行命令按发生顺序见 commands.txt，原始日志位于 ZIP 内 handoff/P2_4/。从子进程合并捕获 stdout 和 stderr，启用 Python UTF-8，保留原始输出字节。Qt 测试、固定文件与颜色对话框返回值、程序输入、鼠标操作和窗口取证均属自动化。 包内以 run.txt 保存本地命令记录器原文，文件名对应被执行的子进程。基线和调试输出是工作快照。标准运行可直接使用表下两条命令。

| 记录 | 版本与用途 | 结果 |
| --- | --- | --- |
| baseline.txt | P2.3 提交，改动前全量 | 137 passed in 8.70s |
| nav.txt、pixels1.txt | 开发中导航专项、算法首轮 | 1 和 25 项通过 |
| ui1.txt 至 ui4.txt | 开发中真实控件，原始失败保留 | 初次测试枚举写法错误，面板最小宽超限。改用 QTextCursor.End，收紧字形按钮。Esc 在快捷键派发时被截获，仅监听按键仍失败 |
| ui5.txt、text.txt、ui6.txt | 接受 ShortcutOverride 后先测 8 项，再测 47 项，最后加局部与文档快捷键检查 | 分别 8、47、11 项通过 |
| flow1.txt | 初版流程，交互与输出工作稿 | 通过。调整示例文字落点并追加独立 Alpha 参照后重跑，最终以 flow.txt 为准 |
| flow.txt、run/ | tools/p24_evidence.py 完整 GUI | 7 次提交全程检查通过 |
| legacy.txt | 最终工作稿单跑基线 14 个测试文件，仅导航页清单增加文字 | 137 passed in 8.90s |
| tests.txt | 完整交付代码，基线 137 个用例 ID 全部保留 | 175 passed in 12.05s，失败 0，跳过 0 |

专项新增 27 项算法、11 项界面。测试名（参数展开值见 tests.txt）为 test_chinese_english_multiline、test_style_and_fallback、test_source_over、test_clip、test_tiny、test_identity、test_bad_style、test_same_color_and_opaque_alpha、test_large_multiline_matches_crop、test_invalid_inputs、test_input_and_cancel、test_history_and_branch、test_noop、test_drag_zoom_pan、test_text_export、test_open_during_text、test_text_between_other_tools、test_click_to_position、test_local_and_document_shortcuts、test_small_panel。清单中的旧版调试日志来自本期开发过程，未将失败工作稿单独提交。最终证据随本提交源码交接。

复现时在新检出目录运行以下命令。实验脚本使用新建的 run/，已有时请另选干净检出目录以保留旧证据。

~~~powershell
.venv/Scripts/python.exe -m pytest -v --tb=short
.venv/Scripts/python.exe tools/p24_evidence.py
~~~

### 全链路实测

记录取自 2026-12-26T17:17:55.874817+08:00 机器时钟。环境按脚本打印的顺序为系统、Python、PySide6、NumPy、Pillow、OpenCV、Qt 平台。依赖见 requirements.txt。

~~~text
2026-12-26T17:17:55.874817+08:00 Windows-10-10.0.26100-SP0 3.10.11 6.8.3 2.2.6 12.2.0 4.12.0 windows
~~~

tools/p24_evidence.py 使用 NumPy 原创合成 RGB 斜向色阶、正弦分带与同心圆扫频靶。输入 signal.png 为 1200×800。第二组为自建 RGBA 覆盖率条带。两者及样例文字可供本项目复测和课程演示。截图为本机 Windows Qt 的 QWidget.grab 整窗原图，1400×925 物理像素、DPR 1.25，仅描述本次自动化。字体由 Windows 提供，见 [界面与许可](UI_DESIGN.md)。实测使用 Microsoft YaHei UI Bold 66.0 px。未打包字体程序、账户路径、个人照片或私有原图。

1. 通过打开按钮读 signal.png。原图比例 3:2，居中选 1:1，再旋转 17.5°。见 run/rotation.png。输出透明扩展为 1004×1004。
2. 光照、色彩各应用一组。鼠标操作曲线中间点并开启均衡，细节先平滑再锐化。下列日志顺序与本次操作相同。面板见 run/pipeline.png，全尺寸文字前图见 run/before_text.png。
3. 输入中文，用真实 Return 换行，键入英文。调整色样、加粗和不透明度。将居中框拖至图像左上区域，参数和实际落点如下。run/text_preview.png 有前景框，run/applied.png 已清框。应用后通过导出按钮写两个格式，再读入检查。run/exported.png 为导出后窗口。

~~~text
01 crop (800, 800, 3) differing channels 0
02 rotate 17.5 (1004, 1004, 4) differing channels 0
03-06 light 26 7 .3 10 (1004, 1004, 4) differing channels 0
09 10 13 14 color -14 26 -8 15 8 (1004, 1004, 4) differing channels 0
actual curve points [(0, 0), (105, 124), (255, 255)]
07 08 curve + equalize (1004, 1004, 4) differing channels 0
11 12 detail 45 16 (1004, 1004, 4) differing channels 0
text '像素实验室\nPixelLab' TextStyle(family='Microsoft YaHei UI', size=66, color=(248, 246, 223), opacity=230, bold=True, italic=False) drag (337, 418) to (170, 247)
changed pixels 20628 max delta 224
selection (170, 247, 330, 168) pixels outside 952576 changed outside 0
~~~

全尺寸 RGBA 候选、应用结果和 run/finished.png 的解码数组逐字节相同，差异通道 0，框外变化 0。run/finished.jpg 为 1004×1004 RGB。用 Pillow 手动白底合成、质量 95 编码的独立输出作回读参照，差异通道 0。与编码前白底像素比较，平均绝对通道误差 1.33278 字节。源文件字节与开图前一致，回读像素与开图像素一致。7 次撤销至开图，7 次重做至文字，恢复原图可撤销。另在撤销后应用新文字，旧分支失效。PRJ-01 至 03 PASS。

### 掩膜及半透明像素

源码 algorithms/overlay.py，界面 ui/text.py 与 ui/canvas.py，状态 state，导出 image_io。原理、输入范围、库职责、坐标、边缘和舍入见 [架构](ARCHITECTURE.md)。输入 run/rgba_before.png，相同字形在全透明底上以最大不透明度提取 run/coverage.png，半透明样例见 run/rgba_after.png。下列为真实日志，同一笔画覆盖 255 的采样点按 x、y 标记。

~~~text
alpha float reference (220, 780, 4) differing channels 0 sha256 64e6750aed3492abb4975c314b4af0240d943a750958b5a0b5195acb16c40454
straight RGBA '像素   Signal    文字' TextStyle(family='Microsoft YaHei UI', size=72, color=(249, 160, 63), opacity=128, bold=True, italic=False) box (59, 64, 661, 92)
uncovered pixels 153467 changed outside 0 antialiased pixels 4053
sample 163 78 coverage 255 [31, 82, 153, 0] [249, 160, 63, 128]
sample 319 81 coverage 255 [31, 82, 153, 96] [190, 139, 87, 176]
sample 609 79 coverage 255 [31, 82, 153, 255] [140, 121, 108, 255]
~~~

| (x,y) | 底图直通 RGBA | 输出直通 RGBA |
| --- | --- | --- |
| (163, 78) | [31, 82, 153, 0] | [249, 160, 63, 128] |
| (319, 81) | [31, 82, 153, 96] | [190, 139, 87, 176] |
| (609, 79) | [31, 82, 153, 255] | [140, 121, 108, 255] |

Qt 提供字形覆盖率。tools/p24_evidence.py 用浮点归一化公式另算输出，逐通道差异 0。透明底上的隐藏色不参与可见混合。遮罩以外所有通道保持原样。测试另含半透明抗锯齿边缘、RGB 和 RGBA、字体回退、1×1、负坐标与大图与局部裁切逐值对照。

### 已知限制与待复核点

- 同一系统字体、字形、Qt 版本和渲染环境下比较像素。不同系统的候选字体和缺字回退可能改变行宽或出现缺字。真人中文输入法候选、系统原生对话框、字形可读性和多屏缩放待验。
- 手动换行，每次输入最多 4096 个字符，字号 1–2048 px。应用合入像素，独立撤销仍受 128 MiB 快照预算约束。RGB 在当前编码值域内混合，JPEG 采用白底有损压缩。
- 大图同步预览仍需候选副本。P2.3 记录的 4K 透明图多参数延迟保留给 P4。本次 1004×1004 记录用于一致性检查，4K 性能待后续专项评估。
- 流程使用固定合成样本和规则化对话框。不同照片的主观文字对比度、中文输入法、真实点击感受待真人确认。

## D 总控审查与暂停

开发方建议 P2.4 工程 **PASS**，真人 **PENDING**。请总控复核 BAS 逐项覆盖、边缘合成、超出范围行为、应用后栅格化的交互和源图保护。待用户填写验收清单、总控批准并取得后续明确授权，再审定进入 P3。原定路线始于图像去雾，详见 PROJECT_PLAN.md。本次停在 P2.4。
