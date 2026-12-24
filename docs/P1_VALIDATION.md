# P1 验收记录

验收基线为 `6a98d57`，上一个阶段的远程基线为 `bf7b134`。Windows 原生 Qt 平台，依赖见 [requirements.txt](../requirements.txt)。项目根目录执行 `.\.venv\Scripts\python.exe -m pytest -q`，实际回归结果为 **13 passed**。

| 需求 | 实现位置 | 验证方式 |
| --- | --- | --- |
| FW-01、UI-01 | [入口](../src/main.py)、[主窗口](../src/pixel_lab/ui/__init__.py)、[画布](../src/pixel_lab/ui/canvas.py) | 运行 QApplication 事件循环，检查窗口、启用状态、缩放和适应窗口。另用 780 × 500 和 1120 × 740 两个窗口尺寸检查工作流 |
| BAS-02、PRJ-02 | [坐标映射](../src/pixel_lab/algorithms/geometry.py)、[编辑状态](../src/pixel_lab/state/__init__.py) | [算法和状态测试](../tests/test_document.py) 检查角点及所有通道、无效角度、预览切换、取消和重复应用 |
| PRJ-03 | [编辑状态](../src/pixel_lab/state/__init__.py) | 历史分支清理、快照上限、原图隔离、恢复可撤销及导出状态均由状态测试核对 |
| PRJ-01 | [文件接口](../src/pixel_lab/image_io/__init__.py) | [文件测试](../tests/test_io.py) 覆盖中文路径、灰度转换、EXIF 方向、透明度、原图保护、异常格式、无效目录及替换失败后保留旧文件 |
| SYS-01、PRJ-04 | [窗口工作流测试](../tests/test_window.py) | 运行实际 Qt 控件和磁盘读写，固定文件选择和确认对话框的返回值，验证完整流程、取消、拒绝覆盖、丢弃确认与失败后编辑状态不变 |

## 同图端到端核对

在 Windows Qt 主窗口中打开 NumPy 生成的 720 × 480 RGB 定位图。红、绿通道沿横纵坐标递增，蓝通道按 60 像素方格交替。选择顺时针 90°，预览后应用，依次撤销、重做、恢复原图、撤销恢复，最后导出 PNG。另一次运行用 Return 快捷键应用，等待 Qt 按钮响应后核实历史记录。

- 撤销与恢复时分别将当前数组和原始数组逐值比较，均一致。
- 重新解码导出的 PNG，尺寸为 480 × 720，通道数为 3。与 NumPy 的 `rot90(input, -1)` 对比，1,036,800 个通道值中有 0 个差异。
- 实际窗口截图和生成样图保存在本机 `experiments/runs/P1/`。其中 `open.png`、`preview.png`、`export.png` 来自窗口抓取。批量输出受忽略规则保护，克隆后可通过上方窗口测试重现编辑流程。

## 验收边界

测试使用自行生成的定位图、色块和灰度图。原生文件选择器和系统确认框通过固定返回值测试分支，未做人工点选验收。超大图性能、跨平台兼容性与主观界面评价留待集成阶段。
