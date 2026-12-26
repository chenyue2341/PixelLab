# PixelLab 项目状态

P2.4 已实现 BAS-15 文字。BAS-01 至 BAS-15 全部走通自动化 GUI 组合流程，137 项既有回归与 38 项新增用例全部通过。工程建议 PASS，P2.4 真人 PENDING。[验收矩阵](docs/P2_4_VALIDATION.md) · [真人清单](docs/P2_4_MANUAL.md)。交接保存在本机 handoff/P2_4_HANDOFF_FOR_GPT.md、handoff/P2_4_EVIDENCE.zip。已停在 P2.4，等待用户真人验收及总控审查。

用户转达总控对 P2.3A、P2.3 的工程裁定 PASS，并确认 P2.3 真人验收已完成。原 C1–C4、D1–D4 记录按交接快照保留，未提供的操作、缩放、逐项结果和截图沿用原证据状态。

## P2.3 交接时状态（历史）

P2.3A 色彩和 P2.3B 细节覆盖 BAS-09 至 BAS-14。全量自动回归 137 项通过，开发方建议工程 PASS。停在 P2.3，等待总控结论与用户授权。 [验收](docs/P2_3_VALIDATION.md) · [真人清单](docs/P2_3_MANUAL.md)。真人 PENDING，历期人工单保留。本地 handoff/P2_3_HANDOFF_FOR_GPT.md、handoff/P2_3_EVIDENCE.zip。

## P2.3A 交接时状态（历史）

总控已通过 P2.2。BAS-09、10、13、14 工程自动验收 109 项通过。按连续授权接续 P2.3B 锐化与平滑。 [验收](docs/P2_3A_VALIDATION.md) · [真人清单](docs/P2_3A_MANUAL.md)。真人 PENDING，历期人工单保留。本地 handoff/P2_3A_HANDOFF_FOR_GPT.md、handoff/P2_3A_EVIDENCE.zip。

## P2.2 交接时状态（历史）

当前停在 P2.2。BAS-03 至 BAS-08 工程自动验收通过，97 项通过，真人 PENDING。见 [验收](docs/P2_2_VALIDATION.md)、[人工单](docs/P2_2_MANUAL.md)。本地 handoff/P2_2_HANDOFF_FOR_GPT.md、handoff/P2_2_EVIDENCE.zip。尚未进入 P2.3。

P2.2A 已单独交接，P2.1 工程通过，总控授权 P2.2A/B。光照 92 项通过，[验收](docs/P2_2A_VALIDATION.md)。

P2.1 历史记录。用户确认 P1.4 体验满意并通过总控审查，已授权 P2.1。历史人工单保留原始状态。

## P2.1 通用预览与裁剪

- BAS-01 实现自由、原图和五种固定比例裁剪。与旋转共用延迟应用、取消、历史和全尺寸导出。原 69 项及新增 13 项全部通过。
- [验收](docs/P2_1_VALIDATION.md) · [真人单](docs/P2_1_MANUAL.md)。本地 handoff/P2_1_HANDOFF_FOR_GPT.md、handoff/P2_1_EVIDENCE.zip。真人 PENDING，未进入 P2.2。

## P1.4 桌面编辑器界面

- [界面规范](docs/UI_DESIGN.md) · [本轮验收](docs/P1_4_VALIDATION.md) · [真人体验单](docs/P1_4_MANUAL.md)。顶栏文件与历史、左栏工具、中间固定画布、右栏参数以及底栏显示状态。构图启用旋转，其余六类只展示禁用入口。
- P1.3 的 60 项回归和新增的 9 项 Qt 窗口用例全部通过。四档有效设备倍率各核对 4 个尺寸请求。Qt 窗口抓图和未处理日志在本机 handoff/P1_4_EVIDENCE.zip，Git 快照和证据说明在 handoff/P1_4_HANDOFF_FOR_GPT.md。
- U1–U6 真人结果均为 PENDING。此前各期未回填事项继续保留。真实多屏切换、主观布局和体验待用户检查。

## P1.3 画布稳定性

- [原因和实测](docs/P1_3_VALIDATION.md) · [用户体验单](docs/P1_3_MANUAL.md)。同图同窗口下，滑块一趟 229 次角度变化，记录的不同视图组合从 48 种降至 1 种。原 46 项回归通过，总计 60 项通过。
- Qt 图元复用已提交底图，拖动只改角度。原有无损直角与预乘 Alpha 仿射处理延迟至应用。左下显示当前像素，右侧预报实际应用后尺寸。棋盘格只说明工作区边界。
- 本轮五项真人检查 PENDING，另保留前期未回填事项。历史证据仍在。交接见本地 handoff/P1_3_HANDOFF_FOR_GPT.md、handoff/P1_3_EVIDENCE.zip。


## P1.2 旋转升级

- [验收与实测](docs/P1_2_VALIDATION.md) 覆盖顺时针 0.0°–360.0°、双向联动、三种快捷角、无损直角、透明仿射画布、预览与历史、PNG 与白底 JPEG。保留原 18 个测试场景，新增 28 个，完整回归 46 项通过。
- 实际运行 Windows Qt 窗口，保存 7 个角度的应用截图及对应 PNG/JPEG。逐值比较七张 PNG 与应用结果，通道差异全部为 0。取证和完整 Git 快照随本地 P1_2 包交付。
- [真人验收单](docs/P1_2_MANUAL.md) R1–R8 全部 PENDING，上一阶段 M1–M7 仍待真人记录。等待总控结论和用户下一步指令。

## P1.1 证据和准入

- [本轮验收](docs/P1_1_VALIDATION.md) 保留原 13 项回归，新增 3 项旋转组合和 1 项缩小显示时的全尺寸导出、1 项透明边界取景检查。PNG 旋转结果逐通道差异为 0。修正了含透明边的图片适应窗口时被裁出视口的问题。
- [真人清单](docs/P1_1_MANUAL.md) 逐项核对原生对话框、编辑、画布、导出、异常、透明度和布局，结果均为 PENDING。收到实际反馈后再登记验收，更新证据和交接版本。
- 阶段交接协议已写入 AGENTS.md。交接材料保存在本机 handoff/，Git 推送状态和完整版本以出包时的实时快照为准。
- 旧版变尺寸快照预算问题已在 P1.2 旋转路径中按快照字节数更新。后续仍需跟踪大图响应风险。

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

- P3 的原定范围见 PROJECT_PLAN.md，等待审查和授权。P4 保留透明 4K 联合预览卡顿与大图内存评估。
- Qt 预览仍需绘制可见区域。应用时需同步计算全尺寸像素，大图受内存及 OpenCV 输入输出尺寸约束。
- 正式课程报告前需取得学校模板并确认 2–3 人小组分工和答辩安排。
