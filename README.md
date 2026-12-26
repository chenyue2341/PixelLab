# PixelLab

PixelLab 是《数字信号与图像处理》课程设计的原创桌面修图软件。项目计划用 PySide6 构建界面，用 NumPy 和 OpenCV 实现可解释的图像处理算法，并用 Pillow 处理图像读写和文字渲染、用 Matplotlib 生成实验图表。

细节面板将两项合并为一次应用。先平滑降低噪声，再锐化增强轮廓。强锐化会放大颗粒，强平滑会抹去细线。[实验和限制](docs/P2_3_VALIDATION.md)。

色彩面板可旋转色相、调饱和度和 HSL 明度。色温向左冷、向右暖，色调向左绿、向右品红。应用确认本组参数，取消回到当前图。[色彩实测](docs/P2_3A_VALIDATION.md)。

P2.2 起支持光照、曲线、亮度直方图均衡化、交互裁剪、打开 PNG/JPEG、查看、0.1° 步进的任意角旋转、预览与应用、撤销重做、恢复原图和全尺寸导出。

## Windows 开发环境

在项目根目录运行以下 PowerShell 命令。当前电脑的 Python 位于 `D:\python\python.exe`。首次配置时创建虚拟环境，已有 `.venv` 时从安装依赖开始。

```powershell
& 'D:\python\python.exe' -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
& .\.venv\Scripts\python.exe -m pip check
& .\.venv\Scripts\python.exe -c "import PySide6, cv2, numpy, PIL, matplotlib, pytest; print('PixelLab dependencies OK')"
```

## 启动与测试

在项目根目录执行以下命令。关闭窗口后可执行第二条命令运行回归测试。

```powershell
& .\.venv\Scripts\python.exe .\src\main.py
& .\.venv\Scripts\python.exe -m pytest -q
```

1. 用 Ctrl+O 打开 PNG 或 JPEG。滚轮或底部加减按钮控制缩放，拖动画布可平移，点击“适应窗口”重新居中。
2. 在右栏输入 0.0°–360.0° 或拖动滑块。顺时针为正，“逆 90°”对应 270°。快捷按钮相对当前已应用的图选择本次角度。旋转后尺寸随预览更新。Enter 应用，Esc 取消。“重置”只将本次角度归零。0° 和 360° 保持原状且不新增历史。
3. Ctrl+Z 撤销，Ctrl+Y 重做。“恢复原图”也可以撤销。历史按各快照实际字节数分配，快照预算为 128 MiB。
4. 按 Ctrl+Shift+S 另存图片。PNG 可保留透明度。JPEG 以白色背景合成并按质量 95 有损编码。导出使用已应用的全分辨率图像，禁止覆盖打开的源文件。

图形界面由 PySide6 提供。OpenCV 使用 `opencv-python-headless` 发行包。详见 [P1 验收记录](docs/P1_VALIDATION.md)。

## 光照和曲线（P2.2）

光照可组合设置光感、亮度、曝光和对比度。点“归零”清除单项。曲线图横轴为输入、纵轴为输出，左键添加或移动，右键删除内部点。可单独开启亮度均衡化，或在曲线之后叠加。下方灰色代表当前图像，青绿色代表预览，柱高表示数量，折线为累计比例。先应用或取消再切换工具。详见[验收](docs/P2_2_VALIDATION.md)。

## 构图 → 裁剪（P2.1）

打开图片后点击右侧“裁剪”。直接拖出自由选区，或选择原图、1:1、4:3、3:4、16:9、9:16。拖框内移动，拖边角调整，Shift 拖动重画，Ctrl 拖动画布。右侧显示输出像素。重置回自由全图，Esc 取消，Enter 应用。先应用或取消再切换工具。[验收记录](docs/P2_1_VALIDATION.md)

## 桌面工作区（P1.4）

打开图片后，左栏选择**构图**，在右栏预览并应用旋转。浅青绿色标出当前工具和可用主操作。色彩、细节、人像和文字目前为禁用的规划入口。顶栏文件名过长时，可悬停查看全名。

撤销和重做使用弯箭头，悬停可查看 Ctrl+Z 和 Ctrl+Y。角度输入框中同样使用文档历史快捷键。预览时先应用或取消再操作历史。底栏右端依次为缩小、缩放比例、放大和适应窗口。最小窗口为 780 × 500 逻辑像素。

[界面规范与资源许可](docs/UI_DESIGN.md) · [布局与回归结果](docs/P1_4_VALIDATION.md) · [用户体验单](docs/P1_4_MANUAL.md)

## 固定视图与旋转输出（P1.3）

每张已应用图片使用按对角线预留的正方形棋盘，打开时四周会多留空间。拖动滑块时只有图片绕中心旋转。左下“当前”是已应用的原始像素尺寸，右侧“应用后”是预计生成的实际尺寸。滚轮、拖动和适应窗口随时可用，手动放大只改变可见范围。应用后按新底图建立下一次编辑的工作区。

[诊断和验收](docs/P1_3_VALIDATION.md) · [手工复核旋转画布](docs/P1_3_MANUAL.md)

## 任意角旋转（P1.2）

同一次预览反复调整始终使用已应用图，点击应用后才能导出。非直角自动扩展至完整外接画布，棋盘格代表透明区域。PNG 保留透明度，JPEG 合成白底。连续应用多个非直角会重复插值并扩大画布，建议在一次预览内确定最终角度。直角保留原通道和像素值。

- [原理、实测与限制](docs/P1_2_VALIDATION.md) · [真人操作清单](docs/P1_2_MANUAL.md)
- [课程坐标映射和双线性插值说明](docs/ARCHITECTURE.md)

## 项目资料

- [课程需求和验收标准](REQUIREMENTS.md)
- [实施路线](PROJECT_PLAN.md)
- [模块架构与编辑流程](docs/ARCHITECTURE.md)
- [当前状态](PROJECT_STATUS.md) · [变更记录](CHANGELOG.md)
- [实验记录约定](experiments/README.md)
- [协作规范](AGENTS.md)
