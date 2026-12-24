# PixelLab

PixelLab 是《数字信号与图像处理》课程设计的原创桌面修图软件。项目计划用 PySide6 构建界面，用 NumPy 和 OpenCV 实现可解释的图像处理算法，并用 Pillow 处理图像读写和文字渲染、用 Matplotlib 生成实验图表。

目前处于 P0 初始化阶段，首个可运行的应用入口安排在 P1。

## Windows 开发环境

在项目根目录运行以下 PowerShell 命令。当前电脑的 Python 位于 `D:\python\python.exe`。首次配置时创建虚拟环境，已有 `.venv` 时从安装依赖开始。

```powershell
& 'D:\python\python.exe' -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
& .\.venv\Scripts\python.exe -m pip check
& .\.venv\Scripts\python.exe -c "import PySide6, cv2, numpy, PIL, matplotlib, pytest; print('PixelLab dependencies OK')"
```

应用可运行后，将在此补充启动和测试命令。OpenCV 使用 `opencv-python-headless` 发行包，图形界面由 PySide6 提供。

## 项目资料

- [课程需求和验收标准](REQUIREMENTS.md)
- [实施路线](PROJECT_PLAN.md)
- [模块架构与编辑流程](docs/ARCHITECTURE.md)
- [当前状态](PROJECT_STATUS.md) · [变更记录](CHANGELOG.md)
- [实验记录约定](experiments/README.md)
- [协作规范](AGENTS.md)
