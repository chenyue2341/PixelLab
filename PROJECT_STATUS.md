# PixelLab 项目状态

当前阶段为 P1，桌面编辑 MVP 已实现并通过本机回归。等待用户下达 P2 指令。

## 已完成

- 从老师提供的旧版 Word 任务书直接提取了完整正文，按来源建立需求、实现模块和验收标准。原件保留在项目根目录。
- 建立开发路线、模块架构、协作规则、实验记录约定和源码包骨架。
- 创建项目内独立虚拟环境并安装六项直接依赖。环境使用独立的 `site-packages`。
- 本地 `main` 已跟踪 GitHub 的 `origin/main`，使用 SSH 443 端口。任务书、虚拟环境和本地生成物由忽略规则覆盖。
- P1 完成 Qt 窗口、缩放查看、旋转预览、应用与取消、撤销重做、恢复原图和 PNG/JPEG 导入导出。启动方式见 [README](README.md)。
- [P1 验收记录](docs/P1_VALIDATION.md) 包含 13 个通过的自动化测试及 Windows Qt 实际运行的像素核对结果。

## P0 本机环境实测

| 项目 | 结果 |
| --- | --- |
| Windows | Windows 11 家庭版中文版 24H2，64 位，构建 26100.7623 |
| Python | Python 3.10.11，64 位，`D:\python\python.exe` |
| Python 启动器 | `py -0p` 在首次检查的会话未发现注册的解释器，直接调用上述路径可用 |
| pip | 基础解释器及项目虚拟环境均可用，版本均为 23.0.1 |
| Git | `2.55.0.windows.2`，`E:\Git\Git\cmd\git.exe`，初始检查时目录未建仓库 |
| 虚拟环境 | `venv` 和 `ensurepip` 可用，实际创建 `.venv` 成功，系统包隔离 |
| 基础环境已有库 | NumPy 2.2.6、Pillow 12.2.0、Matplotlib 3.10.8 |
| 基础环境缺少库 | PySide6、OpenCV、pytest |
| 项目虚拟环境 | PySide6 6.8.3、OpenCV 4.12.0.88（模块版本 4.12.0）、NumPy 2.2.6、Pillow 12.2.0、Matplotlib 3.10.8、pytest 8.4.2 |

`pip check` 通过。PySide6 在 Windows 平台创建了 QWidget 并运行 Qt 事件循环。Pillow 编码 PNG、OpenCV 解码及 NumPy 像素对比通过，Matplotlib Agg 成功输出内存 PNG。pytest 的临时环境检查结果为 `1 passed`。这些检查验证了依赖可用性，软件功能的验收从 P1 开始。

初次 Git 初始化使用沙箱账号，Windows 登录用户遇到仓库所有权检查。已使用登录用户重建空仓库，直接运行 Git 可用。原有空元数据保留在被忽略的 `.venv/p0-initial-git-metadata/`。

## 待实施与待确认

- P2 计划实现裁剪和其余基础编辑功能。P3 包括去雾、水印和基于人脸检测的局部美颜。
- P1 仅支持直角倍数旋转，暂时同步执行全分辨率运算。大图处理期间窗口可能短时等待。
- 正式课程报告前需取得学校模板并确认 2–3 人小组分工和答辩安排。
