# Arena Agent 中文版

[![ci](https://github.com/1837620622/arena-agent-cn/actions/workflows/ci.yml/badge.svg)](https://github.com/1837620622/arena-agent-cn/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/1837620622/arena-agent-cn)](https://github.com/1837620622/arena-agent-cn/releases/latest)
![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776ab)
![Platform](https://img.shields.io/badge/platform-Windows%20%2B%20Rockwell%20Arena%2014%2F16-0078D6)
![MCP](https://img.shields.io/badge/MCP-22%20tools-34495E)

在 Windows 上通过 MCP 或命令行操作 Rockwell Arena：可编辑 `.doe` 建模、原生检查、批量仿真、方案比较、报表读取与 CSV 导出、命名视图导图，以及 Arena 14 二维动画定点截图。可用于 Codex、Claude Code、Cursor 和任何支持 stdio MCP 的客户端。

## 解决什么问题

Arena 里点鼠标建一个模型不难，难的是后面那些重复活：想比较 2 个、3 个、4 个柜员，只能改一次参数跑一遍、把 Report 里的数抄下来，跑 10 次重复还要逐次对；报告存在 SIMAN `.out` 或 SQLite `.db` 里，逐次重复和置信区间要手工整理成表；每个方案跑完还要各截一张图和动画帧，窗口挪一下，图又不一样了。

这个工具把这些动作变成命令：一次原生操作对应一个 CLI 子命令或 MCP 工具，参数由 JSON 给出，结果回到结构化 JSON 或 CSV。

动手之前先看边界：

- 真正建模、仿真、导图、采帧需要 **Windows + 本机装好且能正常打开的 Rockwell Arena**；Linux / macOS 上只能跑离线单测和报表命令（读 `.out` / `.db` 导出 CSV）。
- 实机验证在 **Arena 14.0 Professional** 上完成。Arena 16 保留版本识别、标准 COM 批跑、报表读取和通用导图，新版冷启动、运行和导图待实机复验。
- 字体、文字与轨道重叠、模板对话框截短、不同缩放的显示，仍需人工看最终 PNG / SVG / MP4。
- 连续视频编码（MP4）目前由外部录制流程完成，MCP 直接提供的是原生 PNG。

## 工作流程

```mermaid
flowchart TB
    U["一句话：把柜员改成 3 个，跑 10 次重复，导出逐次表"] --> A["AI 助手<br/>先 arena_status 看版本，再 arena_guide 读规范"]
    A --> N["建模<br/>template_reference · module_operands<br/>build_model → validate_model<br/>可编辑 .doe + 原生连线 + 布局检查"]
    A --> R["批跑与方案<br/>check_model → run_model / run_scenarios<br/>应用参数并在结束后恢复"]
    A --> P["导图与动画<br/>list_named_views → screenshot_model<br/>capture_animation_frame / capture_animation_frames<br/>Arena 原生 PNG"]
    N --> O["原生报表<br/>SIMAN .out · SQLite .db"]
    R --> O
    O --> G["get_results / results<br/>按统计名筛选 · 均值与 95% 半宽 · 逐次重复<br/>导出 UTF-8 BOM CSV"]
    G --> D["交付：.doe + CSV + 导图 / 动画帧"]
    P --> D
```

| 工作 | 工具调用顺序 |
| --- | --- |
| 新模型或修改旧模型 | `template_reference` / `module_operands` → `build_model` → `validate_model` |
| 读取已有 DOE | `inspect_model` → `list_named_views` → `screenshot_model` |
| 方案优化 | `run_scenarios` 直接返回每组结果，或通过 `csv_path` 导出同一张表，再按相同单位、时间窗口和重复次数比较 |
| 动画定点验收 | `list_named_views` → `capture_animation_frame`，再检查输出的仿真时刻和图像 |

一次只做一个原生 Arena 操作；批跑或动画任务完成后再开始下一项。仓库的 [AGENTS.md](AGENTS.md) 记录了字体、布局、画面验收及打包顺序，交付项目可以照着加自己的任务清单和指标。

## 快速开始

### 1. 安装（Windows + Arena）

先安装能正常打开的 Rockwell Arena；需要导图或动画时，在可交互的 Windows 桌面中运行。Windows 安装脚本通过 [uv](https://docs.astral.sh/uv/getting-started/installation/) 管理独立的 Python 3.12 环境，并登记检测到的本地客户端。

```powershell
git clone https://github.com/1837620622/arena-agent-cn.git
Set-Location arena-agent-cn
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
arena-agent --version
arena-agent doctor
```

需要单独登记某个客户端时执行对应命令；登记后重新连接 MCP，工具会出现在新会话中。

```powershell
arena-agent install --client codex
arena-agent install --client claude-code
arena-agent install --client cursor
```

安装完成后可用 `arena-agent install --print` 查看本机实际启动命令和参数，用于登记其他支持 stdio 的客户端。Codex 的技能目录是 `~/.agents/skills/arena-modeling`（状态检测同时识别旧版 `~/.codex/skills/`）；Cursor 的 MCP 配置写入 `~/.cursor/mcp.json`，技能安装到 `~/.cursor/skills/arena-modeling`。

Claude Code 插件市场：`/plugin marketplace add 1837620622/arena-agent-cn`，然后 `/plugin install arena-agent`。插件通过 `uvx` 启动 MCP 服务，使用前要先装 [uv](https://docs.astral.sh/uv/getting-started/installation/)。

CC Switch：在 Skills 页面添加仓库 `1837620622/arena-agent-cn`、分支选 `main`，安装 `arena-modeling` 后选择要同步的客户端。CC Switch 同步技能文件，Python 后端和 MCP 服务由上面的安装命令管理；用符号链接或 Windows 目录联接同步时，`arena-agent install` / `uninstall` 会保留链接并在结果里标注 `skill_managed_externally`。

### 2. 更新与版本固定

```powershell
git pull --ff-only
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -UpdateOnly
arena-agent --version
arena-agent doctor
```

脚本默认从 GitHub 的 `main` 安装。要固定到某个已发布版本，把 `ARENA_AGENT_SOURCE` 设为该版本的 GitHub 源码 ZIP 地址再运行（也支持本地仓库目录，供开发验证）。

```powershell
$env:ARENA_AGENT_SOURCE = 'https://github.com/1837620622/arena-agent-cn/archive/refs/tags/v0.3.0.zip'
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -UpdateOnly
Remove-Item Env:ARENA_AGENT_SOURCE
arena-agent --version
```

已有客户端配置时可用 `-UpdateOnly` 更新运行包。安装器会在替换环境前检查进程，提示占用时先结束对应的 Arena MCP 会话或命令行任务。已发布版本见 [Releases](https://github.com/1837620622/arena-agent-cn/releases)。

### 3. 用自带示例验收

仓库自带[银行分流与排队](examples/bank.json)和[诊所排队](examples/clinic.json)两个示例。在已克隆的仓库根目录运行，示例把 DOE 和报表放到独立工作目录，便于复跑和检查产物。

```powershell
$repo = (Get-Location).Path
$work = Join-Path $env:LOCALAPPDATA ('arena-agent\examples\bank-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $work -Force | Out-Null
Push-Location $work
try {
    arena-agent build (Join-Path $repo 'examples\bank.json')
    arena-agent validate bank.doe --reps 3 --png bank.png
    arena-agent results bank.doe --per-rep --csv bank-replications.csv --measures 'Waiting' 'Utilization'
} finally {
    Pop-Location
}
```

`validate` 依次调用 Arena 原生 Check 和批跑，报告布局警告、结束时间、重复次数、原生结果来源和统计项数量，并比对验收前后的 DOE 文件哈希。`ok: true` 表示这些检查通过。原生 `.out` 或 `.db` 等运行文件保存在模型旁，需要隔离结果时请先复制模型及其相对路径依赖。

## 常用任务

### 方案对比

在 `bank.doe` 所在目录写入 `cases.json`。下例只改变柜员资源容量，每组 10 次重复；每个场景可以用 `replications`（也接受 `reps`）覆盖通用重复次数，并用 `run_setup` 写自己的运行设置，同时写两个次数键时必须一致。

```json
[
  {"name": "两位柜员", "changes": {"Teller": {"Capacity": "2"}}},
  {"name": "三位柜员", "changes": {"Teller": {"Capacity": "3"}}}
]
```

```powershell
arena-agent scenarios bank.doe cases.json --reps 10 --per-rep --csv teller-replications.csv --measures 'Teller Service.Queue.Waiting'
```

对应的 MCP 工具是 `run_scenarios`：把 JSON 数组作为 `scenarios`，同时传模型绝对路径、`replications: 10`、`per_replication: true`、`measures` 和 `csv_path`。逐组结果保存在返回值的 `scenarios` 中；各方案都成功且产生匹配行后才写出 CSV。缺少统计或逐次数据时，`csv_error` 指出对应方案，已有 CSV 保留可用。同一 DOE 旁的原生报表会随运行更新，多方案比较以本次返回值或 CSV 为准。

### 读取报表与导出 CSV

`results` 和 MCP 的 `get_results` 可以读已有原生报表，不需要重新运行 Arena。路径有两种用法：

- 输入 `bank.doe`：在同名 `.out` 和 `.db` 中选最近更新、可读且有统计的文件（SQLite 的 WAL 更新时间也参与比较，时间相同优先 SQLite）；
- 输入 `bank.out` 或 `bank.db`：直接读指定文件，适合对照不同阶段留存的报表。

SIMAN 文本报表和 Arena 的模板参考文件都不带编码声明。工具先按 UTF-8 解码，不合法时改用 GB18030，因此中文 Windows 上 Arena 写出的 GBK 报表在 Linux / macOS 上读取也不会乱码；`.db` 由 SQLite 按 UTF-8 读取。遇到其它编码时用 `--encoding`（MCP 的 `encoding`，例如 `cp950`、`shift_jis`）指定代码页，无法解码的字节输出为替换字符；未知编码名报错，退出码 2。

```powershell
arena-agent results bank.out --csv bank-summary.csv --measures 'Waiting' 'Utilization'
arena-agent results bank.out --per-rep --csv bank-replications.csv --measures 'Waiting'
```

MCP `get_results` 示例：

```json
{
  "model": "E:\\work\\bank.out",
  "per_replication": true,
  "measures": ["Waiting"],
  "csv_path": "E:\\work\\bank-replications.csv"
}
```

| 字段或选项 | 含义 |
| --- | --- |
| `source` / `results_source` | 离线读取或实际批跑采用的原生报表路径 |
| `measures` / `--measures` | 按统计名称做不区分大小写的子串匹配，多个关键字满足其一即可 |
| `include_empty` / `--all` | 保留 SQLite 中无观测值的统计；SIMAN 文本保持原生行 |
| `replication_ids`、`replications` | 逐次模式下并列返回真实重复编号和值；原始报表中的编号缺口保留，缺值呈现为 `null` |
| `csv_path` / `--csv` | 输出 UTF-8 BOM CSV；默认每个统计一行，逐次模式每个统计与重复编号一行 |
| `encoding` / `--encoding` | 指定文本报表的代码页；缺省按 UTF-8、GB18030 依次尝试。`reference` / `template_reference` 也有同名参数 |
| `csv.path`、`csv.rows`、`csv.mode` | 输出路径、数据行数及模式；统计筛选无结果或逐次数据缺失时会报告写表错误 |

CSV 汇总列包含均值、95% 置信区间半宽、最小值、最大值和重复数，单次 SIMAN 数据还可包含观测次数、输出值或计数；逐次表包含 `replication` 和 `value`。两种表都有统计名称、来源及方案列。同名统计若在 SQLite 中来自不同类别或数据源，会各保留一条并在名称上附加来源。报表写入失败时保留已有 CSV。统计口径和独立、配对比较的前提见[结果读取说明](skills/arena-modeling/references/results.md)。

### 导图与二维动画

命名视图可以在 Arena 中保存，也可以在建模规格里为 `views[].modules` 写模块 `id` 或原生模块名。模块边界和 `margin` 决定截图范围，也可以传 `region: [x0, y0, x1, y1]` 固定矩形。

```powershell
arena-agent views existing.doe
arena-agent screenshot existing.doe upstream.png --view "ARRIVAL_UPSTREAM" --ppu 0.22
arena-agent screenshot existing.doe overview.png --tiles 96
arena-agent screenshot existing.doe overview-4k.png --4k
arena-agent screenshot existing.doe overview-4k.png --width 3840 --height 2160 --dpi 600
```

未指定 `--ppu` 时，导图优先按 Arena 当前缩放；区域较大时分块拼接，达到块数或图像尺寸上限时允许降低比例。独立截图的块数上限默认 64。导出后检查返回的 `size`、`tiles` 和 `pixels_per_unit`。工具会恢复绘图视野和分屏设置。

要直接指定成品像素尺寸，用 `--width` / `--height`（可只给一个，MCP 的 `width` / `height`）或 `--4k` 预设（即 3840×2160，MCP 的 `preset: "4k"`，不能与 `--width` / `--height` 同用）。区域按自身纵横比放入给定宽高，不会被拉伸；估算像素超过单张 1.2 亿像素或单边 30,000 像素时按上限降低，块数超过 `--tiles` 时也会降比例，实际尺寸以返回的 `size` 为准。尺寸选项不能与 `--ppu` 同时使用。`validate --png` 接受同样选项。

导出的 PNG 在 pHYs 块写入 dpi 元数据（默认 300，`--dpi` 可设 1–2400），Word / LaTeX 等按它换算打印尺寸；返回的 `dpi` 为实际写入值。

二维动画要先在 DOE 里建好实体图片、站点和路线、队列、状态值及命名视图，实机从零时刻播放，检查初始化表达式、运动方向、排队、状态切换和时钟。建议把动画、主要逻辑和资源回程分成独立的命名视图，图上保留业务标签及单位。

```powershell
arena-agent views "E:\work\animation.doe"
arena-agent animation-frame "E:\work\animation.doe" "E:\work\at80.png" --view "ANIMATION" --time 80
arena-agent animation-frames "E:\work\animation.doe" "E:\work\frames" --view "ANIMATION" --time 5 20 40 60 80
```

MCP 的同一操作接受下列参数：

```json
{
  "model": "E:\\work\\animation.doe",
  "out_path": "E:\\work\\at80.png",
  "view_name": "ANIMATION",
  "simulation_time": 80,
  "speed": 0.5,
  "timeout": 120
}
```

- `simulation_time` 使用模型的基本时间单位。Arena 的第一个断点取大于零的时刻，且模型须能在这次重复内到达该时刻；工具初始化后先设断点再开始播放，核对 Arena 实际暂停时刻后才写出 PNG。
- `speed` 是 Arena 的播放速度设置，`timeout` 是墙钟等待秒数。已有活动运行或暂停的模型时，自动截图会返回提示；自动截图会结束自己的临时运行并恢复选项，恢复失败时报告受影响的设置。
- 要保留当前动画状态，先在 Arena 里显示完整目标视图并暂停，再调用 `screenshot_model`；暂停态用原生单帧，保持当前视野。需要更大分辨率时先增大可用绘图区。
- `capture_animation_frames` 按递增时刻成组导出，每帧都从零重放，适合取 5 到 8 个关键时刻（起始、首次排队、稳态、状态切换、结束）。相邻帧出现跳跃时，先比对仿真时钟和对应事件，再检查播放是否丢帧。
- MP4 录制采用现场播放并编码的方式：在 Windows 上用 Python/COM 控制 Arena、捕获绘图区，再用 FFmpeg 编码。在异常、段落切换和实际匀速播放处核对运动，最终对 MP4 全片解码，检查黑帧、窗口遮挡及模拟时钟变化。MCP 直接提供的是原生 PNG，连续视频目前由外部录制流程完成。

### 批跑超时和场景回退

Arena 14 的批跑默认等待 300 秒，长任务可延长：

```powershell
arena-agent run bank.doe --reps 30 --timeout 900
```

`scenarios` 和 `validate` 同样支持 `--timeout`；MCP 的 `run_model`、`run_scenarios`、`validate_model` 用 `timeout` 参数。时间按墙钟秒计，场景比较对每个场景单独计时。`timeout` 仅适用于 Arena 14；Arena 16 用原生同步批跑，传入 `timeout` 会报错。

已有运行或暂停中的模型会保留原状态，批跑返回提示。场景参数先检查原值是否可读，临时改名和参数在运行结束后恢复；运行设置先检查字段和单位，COM 写入失败会尝试恢复已写入的值。只执行 `setup` 或 `set_run_setup` 时若有错误会返回 `saved: false`。Arena 14 批跑等待超时返回 `timed_out: true`，请求 Arena 结束该次运行，并避免把未完成报表当作本轮结果；这个时限约束的是批跑轮询，COM 调用本身和 Arena 的模态对话框由应用控制。

`arena-agent close model.doe`（MCP `close_models`）默认只关闭空闲、已保存的模型；Arena 把文档标记为已修改时，回到界面决定保存或放弃。要明确保存一个已命名的模型并关闭，用 `arena-agent close model.doe --save`，或在 MCP 传 `save_changes: true`。

自动化脚本按 `$LASTEXITCODE` 判断结果：0 成功，1 操作失败（`error`、`ok: false`、没有可读报表或导出失败），2 命令行参数或用法无法解析。

### 排版、字体与出图

排版先在建模规格里定好，再靠导图核对，比事后修图省事。

- **位置**：没写 `x`、`y` 的模块按连接图排布——跟着上游模块向右一列，分支上下居中，长链折行成带。`layout` 可调 `dx`、`dy`、`columns`、`origin`（缺省 2600 x 1800，12 列一带）。自动排布会平移或压缩到 ±28,500 以内（给模块框和标签留余量，Arena 可见画布为 ±32,000），压缩时在 `warnings` 里说明；显式坐标不裁剪、不压缩，超出 ±32,000 时在 `layout_warnings` 里告警。数据模块（资源、变量、队列、实体等）不进流程图，与自动声明的属性、变量、队列、资源和实体类型一起按 6 列网格从 `declare_at` 排开，不会叠成一团，也不夹在流程模块之间。
- **字号层级**：`shapes` 的 `level` 提供三级：`title`（700 模型单位）、`section`（480，缺省）、`note`（320），`height` 可覆盖；`font`、`angle`、`italic`、`underline`、`bold` 直传 Arena。未给 `font` 时，含 CJK 字符的文本默认用 `Microsoft YaHei`，纯拉丁文本默认用 `Arial`；显式写的 `font` 原样使用。同一张图只用一套层级，标题、区域名、注释不混用字号；同图内同类标签统一字体（中文用 Microsoft YaHei，英文可用 Arial 或 Segoe UI）。
- **命名视图**：`views` 按业务区域保存，给 `modules` 就按真实模块边界加 `margin` 计算，给 `region` 就用给定矩形。导图按视图名导出，分区图与整图能对上同一块区域。
- **导图比例**取决于 Arena 当前视野、分块上限和图像尺寸上限。缺省区域覆盖流程图模块和附近 5,000 单位内的图形与文字，仅有声明时覆盖数据模块。导图前把 Arena 缩放到所需清晰度，导图后检查返回的 `pixels_per_unit`。缺省比例在块数和单张 1.2 亿像素、边长 30,000 像素的上限内自动降档；`--width` / `--height` / `--4k` 在同样的上限内尽量接近目标像素尺寸；显式指定 `pixels_per_unit` 时严格照办，超出上限直接报错。缩小用 LANCZOS，放大用 BICUBIC。PNG 默认写入 300 dpi 的 pHYs 元数据，用 `--dpi` 修改。
- **核对**：按最终观看尺寸逐张看 PNG，检查标签、单位、遮挡、边缘和拼接处；区域截面上的跨区连线要能通过相邻视图或整图追踪。原生对话框截短长表达式时，在截图旁补充从模型读回的完整字段。

## CLI 与 MCP 命令速查

| CLI | MCP 工具 | 用途 |
| --- | --- | --- |
| `--version` / `info` / `doctor` | `arena_status` | 程序版本、Arena 兼容模式、许可及接入诊断 |
| `guide` / `edition` | `arena_guide` / `set_edition` | 建模参考及许可状态说明 |
| `panels` / `defs` | `list_panels` / `list_module_types` | 查当前安装的模板面板和模块类型 |
| `operands` / `reference` | `module_operands` / `template_reference` | 查询模板的实际参数名称、默认值和原生参考 |
| `build` / `inspect` | `build_model` / `inspect_model` | 生成、另存并检查可编辑模型，读取模块、连线和运行设置 |
| `set` / `setup` / `delete` | `set_module` / `set_run_setup` / `delete_modules` | 改模块参数、改运行设置和删除指定模块 |
| `check` / `validate` | `check_model` / `validate_model` | 原生 Check，或完成检查、批跑和可选 PNG 导出 |
| `run` / `scenarios` | `run_model` / `run_scenarios` | 单次批跑或一组方案对比，支持逐次重复和统计筛选 |
| `results` | `get_results` | 离线读取原生报表、选统计、导出 CSV |
| `views` / `screenshot` | `list_named_views` / `screenshot_model` | 列出命名视图，导出整图、分区或 4K 目标尺寸 PNG |
| `animation-frame` / `animation-frames` | `capture_animation_frame` / `capture_animation_frames` | Arena 14 播放到一个或多个指定时刻并导出 PNG |
| `close` | `close_models` | 关闭空闲模型，保护未保存编辑 |

共 22 个 MCP 工具。接入后新会话依次调用 `arena_status` 和 `arena_guide`；`arena_guide` 可以按任务读取参考，例如 `topic: "skill"` 或 `topic: "delivery"`，CLI 对应 `arena-agent guide` 或 `arena-agent guide delivery`。文件参数指向运行后端的 Windows 主机，优先用绝对路径。[技能入口](skills/arena-modeling/SKILL.md)

建模参数、视图及标题样式见 [JSON 规格](skills/arena-modeling/references/build-spec.md)；排版复看、原生动画和从解压目录复验见[交付指南](skills/arena-modeling/references/delivery.md)；Arena 14 的报表弹窗、视口拼接和权限排查见[兼容性说明](skills/arena-modeling/references/gotchas.md)。

## Arena 版本

| 版本 | 运行方式 | 验证范围 |
| --- | --- | --- |
| Arena 14.x | 自动识别 COM 主版本。从可写目录冷启动，批跑使用原生 SIMAN `.out`，完成后恢复模型的旧报表设置 | Arena 14.0 Professional 原生验证了冷启动、MCP 重连、建模、仿真与导图 |
| Arena 16.x | 自动识别 Arena 16，沿用标准 COM 批跑，优先读 SQLite `.db`，可回退到原生 `.out` | 16.20 来自上游运行记录。本仓库测试覆盖版本分流和 SQLite 报表样本。新版功能的本机原生验证使用 Arena 14.0 |

运行 `arena-agent info` 或 MCP 的 `arena_status`，可查看已连接的 Arena 版本、版本模式和安装目录。模型的 `Record` 行由当前模板的实际字段决定。

## 验证边界与常见问题

| 情况 | 当前边界和处理方式 |
| --- | --- |
| Arena 14 | 原生验证覆盖冷启动、重连、建模、仿真、结果读取、编辑态导图、暂停态单帧和自动定点截图。不同模板仍须读回字段并运行 Check |
| Arena 16 | 保留版本识别、标准 COM 路径、报表读取和通用导图。使用 Arena 16 真实报表样本做过离线回归。当前发布使用 Arena 14 实机，Arena 16 的新版冷启动、运行和导图待实机复验 |
| 离线环境 | CI 在 Ubuntu 上跑离线单测和报表命令（读样本 `.out`/`.db` 导出 CSV），Windows 上跑 Python 3.10–3.14；runner 没有 Rockwell Arena，COM 实操不在 CI 覆盖范围 |
| 桌面或黑帧 | PNG 和连续动画需要交互式 Windows 桌面。导出期间会保持显示器唤醒。首次捕获全黑时重绘一次，仍返回全黑则停止导出。最小化、锁屏或远程桌面状态变化后，恢复活动桌面再重试 |
| 动画无法到达指定时刻 | 检查该时刻是否在一次重复的运行范围内，并确认模型通过原生 Check。慢速播放可加长 `timeout`，暂停成功时核对 PNG 对应的 `simulation_time` |
| 字体、边缘和显示层 | 工具能检测模块边界和导图视野。文字与轨道重叠、模板对话框截短、不同缩放和字体回退仍需人工检查最终 PNG、SVG 和 MP4。长文字优先调整布局或分行 |
| 原生运行文件 | Check、仿真和自动动画可能在 DOE 旁生成 Arena 原生运行文件。用工作副本隔离原始结果，并在打包时按任务清单选取成品 |
| Arena 14 报表弹出 `Invalid key password` | 关闭对话框和当前运行，再用 `run` 或 `run_model` 批跑。工具在运行期间关闭数据库报表并读取本轮 SIMAN `.out`，结束后恢复原报表设置 |
| 找不到报告 | 检查 `source`、时间戳及模型所在目录。指定确切的 `.out` 或 `.db` 可避免复读同名其他报表。Arena 14 批跑从本轮 SIMAN `.out` 读取统计 |
| CSV 写入或筛选失败 | 检查目标后缀是否为 `.csv`，以及文件是否已在 Excel 中打开。先用 `results` 查看统计名。只有汇总的报表可导出汇总表，逐次表需要原生重复记录 |
| CC Switch 与工具版本不一致 | 用 `arena-agent --version` 核对后端，检查 CC Switch 的技能来源是否为本仓库 `main`，然后重新连接 MCP 会话 |
| 导图与 4K 尺寸 | `--width` / `--height` / `--4k` 的换算、120 MP 与单边 30,000 px 上限裁剪、PNG dpi 元数据由离线单测和 mock 的导图流程覆盖；真实分块截图仍需在 Windows + Arena 实机核对返回的 `size`、`tiles` 与画面 |
| 许可、依赖与版本 | 大模型受本机许可限制。复制 DOE 时保留相对路径依赖和模板。使用当前安装版本重新检查和仿真 |

## 开发

```powershell
uv sync --extra dev
uv run pytest            # 离线单测：Windows 与 Linux 均可运行
uv run pytest -m arena   # 需要 Windows、Arena 和有效许可
```

`pytest` 默认运行离线测试，依赖 Windows COM 的端到端测试自动跳过。提交[问题](https://github.com/1837620622/arena-agent-cn/issues)时可附 Arena 版本、失败命令、精简模型与 `arena-agent doctor` 的相关输出。

## v0.3.0 主要变化

- 文本报表与模板参考文件不再按系统默认代码页解码：先 UTF-8，再 GB18030，再系统代码页，最后 UTF-8 替换字符；`results` / `reference` 新增 `--encoding`（MCP `encoding`），未知编码报错并以退出码 2 退出。
- 导图与验收导出支持目标像素尺寸：`screenshot` / `validate` 新增 `--width`、`--height`、`--4k`（3840×2160）和 `--dpi`，MCP 对应 `width`、`height`、`preset: "4k"`、`dpi`；超出单张 1.2 亿像素或单边 30,000 像素上限时按上限降低，PNG 写入 dpi 元数据（默认 300）。
- `t975` 近似式注释按实际误差更正；新增 GB18030 / UTF-8 中文报表、`--encoding`、模板参考解码、尺寸换算与 PNG dpi 的离线测试。

完整记录见 [CHANGELOG.md](CHANGELOG.md) 与 [v0.3.0 版本说明](https://github.com/1837620622/arena-agent-cn/releases/tag/v0.3.0)。

## 来源与许可

基于 [Musaib Bin Bashir 的 arena-agent](https://github.com/MusaibBashir/arena-agent) 开发，保留原作者版权与 [MIT 许可证](LICENSE)。Rockwell Arena 是 Rockwell Automation 的商业软件，本项目不包含、不修改、不绕过其授权。
