# PixelLab P2.1 交接与验收

## A. 状态和范围

目标为可演示、算法可解释的课程桌面修图软件。任务书 §3 构图 BAS-01，本次兼验 BAS-02、UI-01、PRJ-01 至 PRJ-04。历史 P1.4 交接与本次开始时的 main、GitHub main 均为 3032d2387742eb927e50491406f7e8b08df69d8d，工作树干净，双向差异 0/0。用户确认 P1.4 已审查且体验满意。沿用 P0/P1 环境，未改依赖。本期止于通用预览与裁剪。其余基础编辑留在 P2 后续，P3 高级功能、P4 实验和 P5 个人报告及小组答辩沿原路线。

## B. 本次自动化实测

- 4eebf4c 引入 Document.pending 和延迟执行的 Edit。5fc3d73 接入构图面板、Canvas 和 cropping.py、geometry.crop、测试与取证。当前全分辨率数组是唯一处理输入。图元逆变换消除平移和缩放，框内保留半开整数切片所有通道。原图比例按当前已应用帧计算。细节见 docs/ARCHITECTURE.md、docs/UI_DESIGN.md。
- 开始时运行 .venv\Scripts\python.exe -m pytest -q 得 69 passed in 6.14s，初次终端未另存。重构后同命令 69 项通过，原文 refactor.txt。裁剪开发中曾误把布局间距当控件，改用显式控件列表。平移断言改为实测滚动条增量，排除视口中心取整影响。中间失败仅记录原因，最终完整结果见 tests.txt。
- tests/test_crop.py 新增 13 项。5 组无效区域，6 组固定比例含原图及越界拖动，1 组透明像素、恒等、冲突、历史分支和双向组合，1 组真实 Qt 控件和鼠标。原 69 项保留，合计 82 项通过。RGBA 1600 × 900 顺时针 90° 后放大、平移 50 像素、拖框移动及调边角，切片 [680:1040,320:720]，缩小显示后应用、撤销、重做、PNG 回读与预期 400 × 360 逐值一致。另验 39.3° 后切片。
- capture/Color study.png 为项目 tools/p12_evidence.py 的原创定位图，允许本项目教学复测。测试数组由 NumPy 生成。Windows 系统字体、原创图标沿用 UI_DESIGN.md 许可。自动固定文件对话框，Qt 主窗口 grab 实拍 capture/crop.png 和 capture/applied.png，1120 × 740，DPR 1.25。RGB 640 × 360 选 4:3，capture/result.png 与 [0:360,80:560] 相比 480 × 360，最大通道差 0，差异通道数 0。原文 capture.txt。取证脚本使用新目录防止同名覆盖，复测请用干净副本。
- 原始日志位于 ZIP 的 handoff/P2_1/，最终测试及截图对应 5fc3d73 源码。命令如下，工作目录为项目根目录。

~~~powershell
.venv\Scripts\python.exe -m pytest -q | Tee-Object handoff/P2_1/refactor.txt
.venv\Scripts\python.exe -m pytest tests/test_crop.py -q --tb=short
.venv\Scripts\python.exe -m pytest -v --tb=short | Tee-Object handoff/P2_1/tests.txt
.venv\Scripts\python.exe tools/p21_evidence.py | Tee-Object handoff/P2_1/capture.txt
~~~

## D. 总控审查

开发方建议 P2.1 自动化与实现 PASS，真人体验 PENDING。请总控复核拖动手感、比例取整、切换限制与导出。极小框受至少一像素约束，缩小时多个像素共用显示点，建议放大精调。全尺寸复制受内存和历史预算限制。未做真人多屏或大图压力验证。尚未批准进入 P2.2，待总控结论和用户指定下一模块。
