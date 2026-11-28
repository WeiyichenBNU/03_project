# MSDM5002 Final Project — 五子棋变体（随机连通棋盘）

HKUST MSDM5002 Fall 2026 期末项目。在随机连通的格线上玩五子棋变体：
17×13 棋盘，横向以 C_H = 0.85、纵向以 C_V = 0.7 的概率随机生成连接线，斜向恒连通；
**恰好五子连成一线才算赢**（按"连通段"计算，六连及以上不算获胜），棋盘下满视为**白胜**。

## 提交物约束

- 单个 `.py` 文件，基于课程骨架，只允许修改 `main(human_color)`、`best_move(state, color)`、`check_result(state)`；
- 只允许 `import pygame, numpy, time`；每步思考 ≤ 5 秒；导入时无副作用；
- 竞赛阶段只 `import best_move`，因此 `best_move` 只能依赖骨架提供的东西。

## 文档索引

| 文件 | 内容 |
|---|---|
| [PROJECT_CHARTER.md](PROJECT_CHARTER.md) | 项目宪章：信条、博弈论视角（收益结构 / tie-break）、规则形式化、候选方案 A–D、研究协议 |
| [HYPOTHESES.md](HYPOTHESES.md) | 假设库 H1–H10（可证伪 + 判据）、开发期工具 vs 提交物边界、arena 规范 |
| [ENGINE_RESEARCH.md](ENGINE_RESEARCH.md) | 引擎增强深度调研：556 窗口超图、poison 规则、实测基线、分层架构、学界/业界先例 |
| [prior-art-research.md](prior-art-research.md) | 早期先例调研与规则反推（Figure 3/5 的证据链） |
| `report/` | 报告草稿（docx + pdf，占位符待填） |
| `project_skeleton.py` | 课程提供的骨架代码 |

## 当前状态（2026-11-29）

- ✅ 规则反推：用作业 Figure 3 / Figure 5 证明"胜 = 连通段恰好 5"，六连不死；
- ✅ 先例与引擎调研、556 窗口超图引擎原型、H1 全量实验（1-ply 威胁差分 vs rollout UCT：**96.7% @0.15 s，80.0% @1.0 s**，交替先后手）；
- 🚧 Rapfi 作为 T4 对手/教师、H6 离线蒸馏管线、H4 时间曲线；
- ⏳ 三个函数的最终实现（G2–G4 阶段，尚未启动）。

## 本地开发

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python pygame numpy
```

> 课程 PDF 与分组表（`project_.pdf`、`_pygame.pdf`、`groups.xlsx`）不入库：前者是课程材料，后者含同学姓名。
