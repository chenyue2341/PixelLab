# PixelLab

PixelLab 是《数字信号与图像处理》课程设计的原创桌面修图软件。项目计划用 PySide6 构建界面，用 NumPy 和 OpenCV 实现可解释的图像处理算法，并用 Pillow 处理图像读写和文字渲染、用 Matplotlib 生成实验图表。

P1 已提供可运行的 Windows 桌面编辑器。支持打开 PNG/JPEG、缩放和平移、旋转预览与应用、撤销重做、恢复原图和另存导出。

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
2. 选择顺时针 90°、逆时针 90° 或 180° 预览。按 Enter 应用，按 Esc 取消。预览时导出与历史操作暂时禁用。
3. Ctrl+Z 撤销，Ctrl+Y 重做。“恢复原图”也可以撤销。历史按图像大小分配，快照预算为 128 MiB。
4. 按 Ctrl+Shift+S 另存图片。PNG 可保留透明度。JPEG 以白色背景合成并按质量 95 有损编码。导出使用已应用的全分辨率图像，禁止覆盖打开的源文件。

图形界面由 PySide6 提供。OpenCV 使用 `opencv-python-headless` 发行包。详见 [P1 验收记录](docs/P1_VALIDATION.md)。

## 项目资料

- [课程需求和验收标准](REQUIREMENTS.md)
- [实施路线](PROJECT_PLAN.md)
- [模块架构与编辑流程](docs/ARCHITECTURE.md)
- [当前状态](PROJECT_STATUS.md) · [变更记录](CHANGELOG.md)
- [实验记录约定](experiments/README.md)
- [协作规范](AGENTS.md)
