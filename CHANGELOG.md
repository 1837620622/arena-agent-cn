# Changelog

## [0.3.1] - 2027-01-02

### 修复

- **`shapes` 中文文本默认字体**：`build_model` / `build` 写入含 CJK 字符的 `shapes.text` 且未指定 `font` 时，默认从 `Arial` 改为 `Microsoft YaHei`，不再依赖 Windows 字体链接；纯拉丁文本仍默认 `Arial`，显式 `font` 原样使用。`build-spec.md`、`delivery.md`、`README.md` 写明该默认规则。
- 新增离线单测（mock Arena COM）覆盖中文、纯英文与显式字体三种情况；真实 Arena 14/16 中的中文字形未实机验证。

## [0.3.0] - 2027-01-01

### 新增

- **导图目标尺寸与 4K 预设**：`screenshot` 和 `validate --png` 新增 `--width` / `--height`（像素，可只给一个）、`--4k`（即 3840×2160）和 `--dpi`（1–2400，默认 300）；MCP 的 `screenshot_model` / `validate_model` 对应 `width`、`height`、`preset: "4k"`、`dpi`。`snapshot.size_ppu()` 按区域纵横比把区域放入目标宽高，超单张 120,000,000 像素或单边 30,000 像素上限时按上限降低，块数超过 `max_tiles` 时同样降比例；尺寸选项不能与 `--ppu` 同用，`--4k` 不能与 `--width` / `--height` 同用。
- 导出的 PNG 在 pHYs 块写入 dpi 元数据（`--4k` 与未指定 `--dpi` 时为 300）；返回值新增 `dpi`。离线测试用 mock 的 Arena 导图流程验证 3840×1920 输出与 PNG 600 dpi、单边/总像素上限和块数降档。

### 修复

- **文本报表编码**：`results` / `get_results` 读取 `.out` 报表、`reference` / `template_reference` 读取 Arena 模板文本时不再按系统默认代码页解码。现在先按 UTF-8 严格解码，失败后按 GB18030（中文 Windows 上 Arena 写出的 ANSI 码页），仍未通过时用系统代码页，最后回退为 UTF-8 替换字符；新增 `--encoding`（MCP `encoding`）指定代码页，未知编码报错并返回退出码 2。中文 Windows 上生成的 GBK 报表在 Linux / macOS 上读取时统计名称不再乱码。
- `results.py` 的 `t975` 注释按实际误差更正：`df > 30` 的近似式在 `df = 31` 误差约 0.0021（2.0374 对精确值 2.0395），`df >= 41` 时误差低于 0.001，公式本身未改。

### 变更

- 新增 GitHub Actions CI（`.github/workflows/ci.yml`）：`windows-latest` 跑 Python 3.10–3.14，`ubuntu-latest` 跑 Python 3.12；每个组合依次做可编辑安装、`compileall`、离线 `pytest`、CLI 冒烟（`--version`、`install --print`、用 `tests/data/clinic.db`/`clinic.out` 导出 CSV 并校验行数与列）、`uv build` 产物成员检查；Windows 上额外验证真 pywin32 导入以及 `core`、`worker`、`snapshot`、`server` 等模块在真 Windows 下原样导入。runner 上没有 Rockwell Arena，COM 实操（建模、仿真、导图、动画）不在 CI 覆盖范围。

### 测试

- 新增 MCP stdio 握手测试：启动 `python -m arena_agent mcp`，发一条 `initialize`，校验返回的 `protocolVersion`、`serverInfo` 与 `tools` 能力。
- 新增 GB18030 与 UTF-8 两份中文统计名 `.out` 报表的解析测试、`--encoding` 参数与未知编码退出码测试、许可证行与模板参考 / 保留字文件的中文解码测试。
- 新增导图尺寸测试：`size_options` / `check_dpi` / `size_ppu` 换算与 120 MP、30,000 px 上限裁剪，mock 导图写出 3840×1920、600 dpi PNG，块数上限降档，CLI `--4k` / `--width` / `--height` / `--dpi` 与冲突参数退出码 2，`validate` 向 `snapshot` 传递尺寸与 dpi。

## [0.2.12] - 2027-01-01

### 修复

- **跨平台导入**：`core.py`、`worker.py`、`snapshot.py` 的 win32/winreg 导入改为可降级导入，`cli.com()` 在缺少 pythoncom 时也走同一降级路径。非 Windows 环境调用 Arena COM 时抛出 `ArenaError("Windows + Rockwell Arena required")`；`tests/test_arena.py` 顶部增加 `pytest.importorskip("pythoncom")`，离线单测和报表命令可在 Linux 原生运行。
- **同秒 SQLite 混读**：`results.read_db` 优先按 `RunOutput.ID DESC LIMIT 1` 取最新一次运行，并按关联表隔离四类统计；视图没有运行 ID 列时回退到原有的按时间逻辑。补充同秒两次运行的回归测试。
- **安装器**：Codex 技能目标改为 `~/.agents/skills/arena-modeling`，`status()` 兼容检测旧 `~/.codex/skills/`；新增 Cursor 支持（写入 `~/.cursor/mcp.json`，技能安装到 `~/.cursor/skills/arena-modeling`）。
- **构建输入校验**：`build()` 校验 `modules`（对象列表）与 `declare`（对象）类型，畸形输入返回结构化错误，不再抛 `AttributeError`。

### 变更

- `.mcp.json` 的源码地址固定到 `v0.2.12`；README 注明 Claude Code 插件通过 `uvx` 启动，使用前需先安装 `uv`。
- `skills/arena-modeling/SKILL.md`：frontmatter 补充 `license`、`compatibility`、`metadata.version`；开头改为 `arena-agent` MCP 服务（仓库 `arena-agent-cn`）；补写 `set_edition`（CLI：`arena-agent edition limited|full|auto`）以及顶层 `arena-agent --help` / MCP `tools/list` 说明。
- 统一画布范围说明（`skills/arena-modeling/references/build-spec.md`、`README.md`）：可见画布 ±32,000；自动排布收至 ±28,500；显式坐标不裁剪，超出 ±32,000 时在 `layout_warnings` 告警。
- README 注明 `timeout` 仅适用于 Arena 14，Arena 16 使用原生同步批跑。
- `.claude-plugin/marketplace.json` 顶层增加 `description`，插件 `source` 改为 `.`。

### 测试

- 新增版本一致性测试：`pyproject.toml`、`src/arena_agent/__init__.py`、`.claude-plugin/plugin.json`、`skills/arena-modeling/SKILL.md` 的版本与 `.mcp.json` 的 tag 必须一致。
- 新增 SQLite 同秒运行隔离、构建输入校验、Codex 新技能目录与旧目录兼容、Cursor 安装器测试。

## [0.2.11] - 2026-11-19

- Arena 14 在原生 Check 或采帧前退出已完成的运行模式，保留正在播放或暂停的模型；采帧先登记断点，再启动播放。
- CLI 和 MCP 支持汇总、逐次与方案对比 CSV，保留 `.out` 和 SQLite `.db` 的原生重复编号，同名统计按来源保留；方案缺少匹配数据时报告具体方案并保留原表。
- 运行设置先校验再写入，批跑后核对设置恢复；可使用模块 ID 建立命名视图。
- 中文 README 与技能补充命令对照、报表字段、字体与排版、动画和交付复验。

## [0.2.10] - 2026-11-18

- 稳定 Arena 14 批跑超时、场景回退和模型关闭。
