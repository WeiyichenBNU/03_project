# MSDM5002 · 随机连通棋盘五子棋

[课程题目](project_.pdf)规定横、竖方向按棋盘上的边连接，两个斜向始终连通。同一方向的极大同色连通段恰好为五才获胜。满盘无胜线时，界面显示和局，竞赛将该局计给白方。

提交单个 Python 文件，只修改[课程骨架](project_skeleton.py)中的 `main`、`best_move` 和 `check_result`。策略须使用 MCTS，每手预算至多 5 秒。允许的库为 Pygame、NumPy 和 time。

当前代码是课程骨架。下一步做一个能下完整局、能回放的最小 MCTS。先用反例检查断边、恰五和白方计分，再从开发盘里复盘一局败棋，查清更好的应手有没有进入候选、进入后为什么没被选中。

第一版的目录、模块职责、依赖方向和验收顺序见[仓库架构规划](docs/architecture.md)。

## 开发环境

项目统一使用 uv 管理 Python、`.venv/` 和依赖。在仓库根目录执行以下命令。首次同步会准备 [.python-version](.python-version) 指定的 CPython 3.12.16，按 [uv.lock](uv.lock) 安装运行和开发依赖。本项目已用 uv 0.13.9 验证。

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked python -m unittest discover -s tests -v
```

运行课程窗口用 `uv run --locked python project_skeleton.py`。日常命令统一加 `--locked`，依赖声明与锁文件不匹配时会直接报错。修改依赖用 `uv add`、`uv add --dev` 或 `uv remove`，同时提交 [pyproject.toml](pyproject.toml) 和锁文件。NumPy 与 Pygame 是运行依赖，Ruff 属于开发组，测试使用 Python 标准库 unittest。[uv 锁定与同步](https://docs.astral.sh/uv/concepts/projects/sync/)

## Python 代码约定

- 开发代码使用 Python 3.12 语法，源文件为 UTF-8，四空格缩进，Ruff 格式化目标行宽 88。函数、变量和模块用英文 `snake_case`，类用 `PascalCase`，常量用 `UPPER_CASE`。坐标统一用 `(row, col)`。[PEP 8](https://peps.python.org/pep-0008/)
- 新增开发函数为参数和返回值写类型标注，`self`、`cls` 依惯例省略。Ruff 检查标注、未定义名称、未使用导入和导入顺序等。用 `uv run --locked ruff format .` 格式化开发代码，具体规则以 [Ruff 项目配置](pyproject.toml) 为准。
- 课程文件只在三个指定区域内编辑，沿用原签名、标识符和 CRLF 换行。Ruff 对它做 lint 并跳过整文件格式化，原件已有的单行语句、未用导入与变量、导入顺序以及未标注的课程接口有文件级例外。新增代码遵守上述风格。提交文件中各处的静态导入限于 `pygame`、`numpy`、`time`，由[提交约束测试](tests/test_submission.py)检查。
