# AGENTS.md

本文件对 opencode 及所有参与本项目的 AI 助手生效。优先级：用户当前明确指令 > 本文件 > `docs/` 缓存 > 既有代码风格。冲突时先提问。

## 1. 项目概览

基于 **Python + PyQt6** 的桌面端游戏评价程序。当前 Python 3.14，Windows 开发环境。

```text
main.py                 程序入口（目前为空）
core/models/            领域模型与配置（GameInfo、GameGenre、GameTag、EvaluationDimension、config）
core/library/           内存态游戏库 GameLibrary、变更事件 DTO
core/db/                数据库/仓储层（GameRepo 目前为占位）
core/services/          服务编排层 LibraryService（目前为占位）
data/init_data/         初始 JSON 数据（game_genres.json、game_tags.json）
tests/                  当前为可直接运行的演示/校验脚本，不是标准 pytest 用例
```

分层约定：UI → `core/services` → `core/library`/`core/db`。UI 不得直接写 SQL；SQL 不散落在 UI 中。

## 2. 常用命令

```bash
# 环境（Windows PowerShell / cmd）
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt      # 注意：requirements.txt 目前为空

# 运行程序
python main.py                       # 入口目前尚未实现

# 全量测试
python -m pytest -q                  # 目前收集到 0 个测试（脚本无 test_ 函数）

# 运行单个 pytest 测试（写成正式测试后）
python -m pytest tests/core/models/test_xxx.py::test_name -q

# 运行现有脚本式“测试”（无 test_ 函数，需用模块方式保证能 import core）
python -m tests.core.models.test_evaluation_dimension
python -m tests.core.models.test_genre_merge
python -m tests.core.library.test_dimension_library
python -m tests.core.library.test_game_library
```

说明：
- 直接 `python tests/.../x.py` 会因 `sys.path` 不含项目根目录而 `import core` 失败，务必用 `python -m ...`。
- 项目目前没有 ruff / flake8 / mypy / pre-commit 配置，也没有 lint 命令；不要擅自引入。
- PyQt6 与 pytest 已安装但未写入依赖文件；修改 `requirements.txt` 前必须提问。

## 3. 授权边界

AI 默认只编写 **数据库逻辑** 与 **UI 逻辑**。以下必须**先提问并获批准**：
- `main.py`、程序入口；依赖与配置文件（`requirements.txt`、`pyproject.toml` 等）。
- `tests/` 及测试基础设施、`docs/`、`AGENTS.md`、README、构建/CI/脚本。
- 资源文件（图片、图标、QSS、翻译、音频）、目录结构、文件重命名或删除。
- 数据库 schema、建表、迁移、索引、旧数据兼容方案。
- 公共接口、领域业务规则、评分算法；任何影响多模块的改动。

禁止：顺手重构、改无关代码、擅自新增依赖、删除数据、破坏性 git 操作、硬编码密钥、伪造测试结果。

Git：仅在用户明确要求时提交；提交信息沿用现有风格（`feat: 中文说明`）；不要 amend 已推送的提交或改写历史。

## 4. docs 工作流

项目规则要求先读后写 `docs/`（`INDEX.md`、`PROJECT_STATE.md`、`TASKS.md`、`DECISIONS.md`，按任务读 `SCHEMA.md`/`UI_SPEC.md`/`TESTING.md`/`KNOWN_ISSUES.md`）。**当前仓库尚无 `docs/` 目录**：若已存在则先按索引读取；不存在时不要擅自创建或大改目录，先在汇报中说明。完成任务后按规则更新相关 docs（改动文件、验证命令与结果、未决问题），只写结论，不粘贴大段源码。

## 5. 代码风格

- 遵循 PEP 8；4 空格缩进；文件编码 UTF-8。
- 命名：模块/函数/变量 `snake_case`，类 `PascalCase`，常量 `UPPER_SNAKE_CASE`，私有成员前缀 `_`。
- 导入：标准库 → 项目绝对导入（`from core.models... import ...`），组间空行；不要用相对导入。
- 类型：使用现代内置泛型与联合类型，如 `list[str]`、`dict[str, EvaluationDimension]`、`X | None`；公开函数与方法写类型注解。
- 类与关键方法使用简短中文 docstring，与现有风格一致；不要添加无意义注释。
- 变更事件/传输对象用 `@dataclass`；枚举用 `Enum`（参考 `core/library/library_change.py`）。
- 返回值保持稳定：查不到统一返回 `None`，批量变更返回 `list[...]` 或 `None`，不要随意改已有返回结构。
- 对外暴露可变对象时返回副本（`copy()`），避免调用方破坏内部状态；参考 `get_game_genre`、`get_game_tag`。
- 单个函数职责单一，避免超长函数；异常不得静默吞掉。
- 判空统一用 `is None` / `is not None`；现有 `not x is None` 写法不要继续扩散。
- 字符串拼接优先 f-string；路径优先 `pathlib.Path`，不要手拼分隔符。
- 不使用可变对象（`[]`、`{}`）作默认参数；列表字段在 `__init__` 中初始化为 `[]`。
- 不引入未使用的导入、调试用 `print`（脚本式测试除外）或注释掉的死代码。
- 修改公共方法签名、返回类型、字段名时视为跨模块改动，先确认调用方与兼容方案。

## 6. 错误处理与接口契约

- 预期内的失败（未找到、越界、非法状态）返回 `None` 或空结果，不抛异常；现有 API 已采用该约定。
- 禁止裸 `except`、`except Exception: pass`；无法处理时记录上下文并向上抛，不得静默吞掉。
- 修改返回值或参数顺序前先确认所有调用方；优先新增方法，避免破坏旧签名。
- 事件/DTO 用 `@dataclass`，对外部输入的校验放在 UI/服务层，核心模型不依赖 UI。
- 文件、数据库连接等资源使用 `with` 或显式关闭；线程/定时器在窗口关闭时释放。

## 7. 数据与模型约定

- `data/init_data/game_genres.json` 的键为类型名，字段为 `main_dimension`/`sub_dimension`（单数命名）；标签文件为 `标签名 -> [维度...]`。改动数据形状须先批准。
- 关系标识目前用名称字符串（`GameInfo.name` 兼作 id）；若引入独立 id，先确认迁移方案。
- 档位、分数阈值等常量集中在 `core/models/config.py`，业务代码不要硬编码 90/80/60 等阈值。
- 分数区间由 `TIER_BOUNDS` 与簇数量推导；修改档位会影响已有数据与测试预期，先确认。
- 新增模型字段时提供合理默认值，避免破坏现有构造调用。

## 8. 已知代码陷阱（勿照抄）

- `GameGenre` / `GameTag` 的 `__init__` 把 `list[str]` 赋给字段（而非 `[]`），属于现有 bug；新代码应初始化为空列表。
- `GameLibrary.get_dimension` 声明返回 `EvaluationDimension`，实际可能为 `None`；调用方需判空。
- `tests/` 下两个 library 脚本用 monkeypatch 修正了 `get_game_total_review` 的笔误，并直接访问 `_dimensions`、`_game_genres`；这是测试脚本写法，不应成为生产代码范式。
- 修复业务 bug 前先确认预期行为，不要为了“让测试过”而改算法。

## 9. 数据库规范

- 先读 `docs/SCHEMA.md` 与现有模型，确认字段、约束、命名后再改。
- 仅使用参数化 SQL，禁止字符串拼接；明确事务边界，异常回滚；管理连接生命周期。
- 临时测试使用临时数据库，不污染真实数据；不打印敏感数据或完整 SQL 参数。
- 新增/修改表结构、迁移、批量更新必须先获批准。

## 10. UI 规范

- 遵循 `docs/UI_SPEC.md`（若存在）；PyQt6 更新只在主线程执行。
- 耗时数据库操作不得阻塞主线程，使用既有线程/Worker 方案；没有方案先提问。
- 信号槽避免重复连接与循环导入；关闭窗口时释放连接、线程、定时器。
- 控件命名、布局、空状态、错误提示保持一致；错误提示不暴露 SQL、路径等内部细节。
- 表单校验属 UI 逻辑；涉及业务规则先确认。不擅自改全局 QSS、主题、图标。

## 11. 测试与 TDD

- 课程要求至少一个核心功能采用 TDD。默认不改 `tests/`，但可设计用例并在获批后编写。
- 流程：先写失败测试确认 Red → 最小实现变 Green → 保持通过再 Refactor → 回归测试。
- 覆盖正常输入、边界、异常；使用临时数据库；结果如实记录，不伪造。
- 现有脚本式测试可用于手动验证，但不是正式测试基线。

补充：
- pytest 只收集 `test_` 开头的函数/方法；现有脚本只有 `main()`，所以 `python -m pytest -q` 显示收集到 0 个测试，属正常现状。
- 新增正式测试应采用 `test_` 函数 + `assert`，目录镜像 `core/` 结构，避免依赖真实数据库或网络。
- 测试产生的临时文件/临时数据库需在用例结束清理；不要污染 `data/`。
- 不得为了“让测试通过”而放宽断言或删改测试；先确认是测试错了还是实现错了。

## 12. 完成定义（DoD）

交付前必须：满足已确认的验收标准；只改授权范围文件；项目仍可运行；执行并记录相关测试/启动检查；按要求更新 docs；输出汇报：

```text
完成情况：
改动文件：
验证命令与结果：
docs 更新：
风险/待确认：
```

任何不确定（需求、交互、schema、依赖、跨模块影响）都先提问，不得猜测或静默跳过规则。
