# MSDM5002 Final Project — 要求解读 + 先例调研（prior-art research）

> 性质：研究笔记，不是最终报告（report 35% 要自己写 3–5 页 PDF）。
> 时间：2026-11-29（Asia/Singapore）。方法：读 project_.pdf / project_skeleton.py / _pygame.pdf，
> 用图和骨架代码反推规则，跑 benchmark 实测速度，检索同课程往届仓库与文献。
> 所有"实测"均在 DSH 自带 Python 3.12 + numpy 2.3.5 上跑出（脚本在 /tmp/proj_check/）。

---

## 1. 作业要求（逐条清单）

**形式**：4–5 人小组，两组对战。全校 16 组。分数：程序 35%、个人 PDF 报告 35%、组内互评 15%、竞赛 15%。

**棋盘规则（变体五子棋）**

- 17 行 × 13 列；横向格线以概率 $C_H=0.85$ 随机生成，纵向 $C_V=0.7$；对角线**不画线但恒连通**。
- 落子只能落在空点；黑先。
- 胜利：**恰好五子连成一线**。连成 6 子及以上**不算赢**，棋局继续。
- 棋盘下满：平局，但竞赛计分时视为**白胜**（因为黑先有优势）。

**状态表示** `state = (board, edgeH, edgeV)`

| 变量 | 形状 | 含义 |
|---|---|---|
| `board` | (17,13) int | `+1` 黑、`-1` 白、`0` 空 |
| `edgeH` | (17,12) bool | `edgeH[r,c]=True`：`(r,c)` 与 `(r,c+1)` 横向连通 |
| `edgeV` | (16,13) bool | `edgeV[r,c]=True`：`(r,c)` 与 `(r+1,c)` 纵向连通 |

斜向（`(r,c)`–`(r+1,c±1)`）永远连通，状态里没有对应数组。

**允许修改的三个函数**（其余不能动）

1. `main(human_color)` — 整个交互程序。
2. `best_move(state, color)` — 返回 `(r, c)`；**每步最多 5 秒**，超时视为卡死/判负。
3. `check_result(state)` — 返回 `(result, stones)`：无人赢 `(False, (5,2) 占位)`；有人赢 `(True, 连成五子的 5 个坐标)`。

**硬性约束**

- 常量必须从骨架里取（**不得硬编码**：测试时 `N_R`、`N_C`、`C_H`、`C_V` 可能变，写死就挂）。
- 只能 `import` Pygame、NumPy、time 三个。→ `math`/`random`/`collections` 之类也不要引，sqrt 用 `**0.5`，log 用 `numpy.log`，随机数用 `np.random`。
- 策略必须与 **MCTS** 相关（但鼓励加启发式/战术）。
- **竞赛只 `import best_move`** → 模块级不能有副作用（不能在建棋盘时开 pygame 窗口），`best_move` 只能依赖骨架提供的东西。

**交互程序 (a)–(h)**

- (a) 开窗口 + 随机棋盘；`human_color=+1` 人执黑先手、`-1` 人执白后手，其它值关闭窗口（可做自对弈动画）。
- (b) 点有效空点落子；`state` 用 numpy、`surface` 用 pygame，窗口必须同步。
- (c) 电脑在 `best_move` 给的点落子。
- (d) 新落子加高亮边框、上一子重绘去掉边框（`draw_stone(..., highlight=True)` + `update()`）。
- (e) 每步后调 `check_result`：有人赢 → 窗口打印结果（`print_result(surface, ±1)`）并高亮获胜五子。
- (f) 结束后窗口锁定，再点击无效。
- (g) 随时可关闭窗口。
- (h) 自行补全其余部分（可加 UI、撤销等）。

**竞赛规则**

| 名次 | 额外得分 |
|---|---|
| 每赢一轮 | +1% |
| 两轮全胜 | +3% |
| 四强 | 再 +3% |
| 上限 | 15% |

快棋赛：1–1 时**总思考时间少者胜** → `best_move` 不是越慢越好，够用就好。

**报告（35%，3–5 页 PDF）**

MCTS 的理解 + 小组的策略 + 个人贡献 + 分工 + 互评表。要求"展示对 MCTS 的深刻理解"，且"并非唯一按 MCTS 实现也能拿分"。

**Pygame 讲义要点**（_pygame.pdf）：`pg.init()` / `display.set_mode` / 事件循环 `/ pg.event.get()` / `QUIT` / `pg.quit()`；绘制完必须 `pg.display.update()`；`pg.font.Font(pg.font.get_default_font(), size).render(...)`；鼠标用 `event.pos`。**出错时窗口会卡死**，要在控制台 `pg.quit()`。

---

## 2. 规则判读（用论文图的像素级反推，已验证）

论文 6 张图都是 seed=5002 的真实程序截图，可以拿来当回归测试用例。以下是与"几何五连"直觉不同的关键点：

**① 五子必须"连通"，空格/断边不算。**
Figure 3 左盘：黑子在 10×10 盘第 0 行 `c0..c4` 正好五连，但标题写 *"Black does not win because there are gaps"*。用 numpy 复现 seed 5002 的 `random((10,9))<0.85` 得 `edgeH[0] = [1,1,0,0,0,1,1,1,1]` → 连通段只有 `3,1,1`，所以不赢。我用复现脚本渲染出的边图案（右下孤立点 + 小 2×2 方块、右上长横线）与论文截图完全一致，证明图与骨架初始化顺序吻合。
Figure 3 右盘：黑子在列 9 的 `r0..r4`，`edgeV[:,9]` 前四个是 False → 每段长度 1，不赢。

**② "恰好五子"按连通段长度算，不是按整条线总长算。**
Figure 5：黑子在列 0 的 `r{0,2,3,4,5}`，黑再落 `(1,0)` 后，`{1,2,3,4,5}` 成为连通的 5 子 → 赢。此时**整条线上共 6 颗黑子**，但最长连通段恰好是 5。所以判胜是"某个方向上经过该子的极大连通段长度恰为 5"，而不是"这条线上总共有 5 颗子"。
Figure 4：6 颗斜向相邻黑子 → 不赢（"more than five connected"）。
⇒ 实现上：从落点向两侧走，**遇到未连通的边就停**，得到段长；`== 5` 才算赢。合并两段（如 2+2→补中间成 5）算赢；合并出 6（如 3+3→补中间）**不算赢**。

**③ 斜向恒连通**：对角线判胜不需要查任何数组。

**④ 平局的返回**：`print_result` 里 `0 → 'Draw!'`。我的判读：满盘平局不是"有人赢" → `check_result` 返回 `False`（不返回白胜），由 `main` 自己检测满盘并 `print_result(surface, 0)`。"白视为胜"只用于**竞赛记分**。← 这一条需要老师/助教口径确认（见第 6 节）。

**⑤ 一个容易踩的坑**：`__main__` 里 `np.random.seed(SEED)` 后依次 `random((17,12))<C_H`、`random((16,13))<C_V`。自己写测试时要按这个顺序生成，才能复现论文/同伴的局面。

---

## 3. 棋盘统计（实测，seed 5002）

| 指标 | 数值 |
|---|---|
| 可行的五连窗口 | **341 / 556 = 61.3%** |
| 其中横向 | 64 / 153（41.8%，期望 0.85⁴=52%，seed 偏差） |
| 纵向 | 43 / 169（25.4%，期望 0.7⁴=24%） |
| 斜向 | **234 / 234（100%，恒连通）** |
| 斜向占可行窗口比例 | **69%** |

**含义**：斜向是唯一"保证能走"的方向，开局/中局的主要战场在斜线上；横向只有 42% 的四连边在，纵向 25%。写策略时把"斜线价值"排在最前是有道理的。报告里这也是一个很好的"具体问题具体分析"的例子。

**随机对局的胜负分布**（1500 局随机模拟）：黑 50%、白 50%、**平局 0%**。
⇒ ①在这块 17×13 的图上随机下满几乎不可能，平局罕见；②随机模拟对双方都像 50/50 硬币，**纯随机 rollout 几乎不携带信息**——这正是 MCTS 在五子棋上"模拟深度缺陷"的量化证据（见第 5 节）。

---

## 4. 先例调研

### 4.1 同课程往届（直接先例，仅作结构与坑位参考，禁止抄）

| 仓库 | 年份/语言 | 结构 | star | license |
|---|---|---|---|---|
| [NNNeil-C/HKUST_DDM_MSDM5002_final](https://github.com/NNNeil-C/HKUST_DDM_MSDM5002_final) | 2022 / C++ | `src/mcst/` 用 setup.py 编成 .so，Python 用 ctypes 调用；`src/game.py` 带 `second` 参数 | 3 | GPL-3.0 |
| [chiuchiuuu/MSDM5002-MCTS](https://github.com/chiuchiuuu/MSDM5002-MCTS) | 2021 / Python | `MCTS.py`、`PolicyValueNet.py`、`GomokuGameState.py`（**8×8 经典五子棋**，无连通性）；`max_time=10` 参数 | 0 | 无 |
| [chrisliu0424/MSDM5002_Final_Project](https://github.com/chrisliu0424/MSDM5002_Final_Project) | 2022 / notebook | 只有 notebook 与 `interface_for_test.ipynb` | 0 | 无 |
| [Villarai/MSDM5002](https://github.com/Villarai/MSDM5002) | 2025 / Python | `5002FP/`：**极坐标圆形棋盘 16×10**（另一变体），`Kernel.py` 用卷积核做棋形特征，`Player.py` 有 simulate/rollback + αβ，`blpha_go.py` 二进制算子 | 0 | 无 |

要点：
- 2021 那届的规则是**经典五子棋**（8×8、无连通性），不能照搬；2025 那届是**圆形棋盘**变体。网上现成实现没有一个能直接套，本作业的"连通边"规则必须自己写。
- NNNeil-C 把 MCTS 写成 C++ 扩展来提速 → 侧面说明**纯 Python MCTS 吃紧**；但本作业只允许 pygame/numpy/time，不能走这条路。
- 这几个仓库**都没有 license**（除 GPL-3.0 的 C++ 那个）→ 不能复制代码/文字。课程作业本身也不允许抄袭；可读、可借鉴思路，代码与报告必须自己写。

### 4.2 通用五子棋 MCTS 实现（可借鉴架构）

| 仓库 | star | 关键做法 |
|---|---|---|
| [junxiaosong/AlphaZero_Gomoku](https://github.com/junxiaosong/AlphaZero_Gomoku) | 3641（MIT） | `mcts_pure.py`：标准 UCT（`c_puct=5`、`n_playout=2000`、`_evaluate_rollout` 随机走到 1000 步）；`update_with_move(last_move)` **复用上一棵子树**；`game.py` 的 `has_a_winner` 只检查落子点 × 4 方向 |
| [TCL606/Gomoku](https://github.com/TCL606/Gomoku) | 课程模板 | `mcts_player.py`：`UCT c=5`、`TreeNode.U` 累计效用、随机未扩展动作、`n_playout` 可调；`board.py` 的 `get_info()` 用 4 方向平移数组**向量化**做棋形匹配（live_four/four/live_three/…），是 numpy 加速的现成范式 |
| [lpereira/gomoku](https://github.com/lpereira/gomoku) | 376 | C 实现，perft/置换表思路（Go 棋盘） |
| [zhangyilang/RHMCTS](https://github.com/zhangyilang/RHMCTS) | — | README 直接说："没有约束时树宽太宽，**原始 MCTS 太慢**，达不到棋局时间限制" |

### 4.3 文献

- **UCT-ADP（arXiv:1912.05407）**：摘要原文即"用 progressive bias + 两个剪枝策略 + 浅层网络代替随机模拟，**消除模拟的搜索深度缺陷**（eliminate the search depth defect of the simulation process）"；候选点限制为 **2-adjacent grids**（半径 2）。→ 与本作业"纯 Python + 5 秒"的场景完全对得上：候选点半径 2 + 先验偏置 + 战术外壳。
- **Connect6（"恰好六子"）**：与本题"恰好五子"最接近的规则变体（[Yang & Tseng, 2016, MCTS 开局库](https://researchr.org/publication/YangT16-10/bibtex)；[GRB 研究计划](https://www.grb.gov.tw/search/planDetail?id=8345108)）。这类"exact-k"棋的 MCTS 也靠开局库/棋形先验，而不是纯随机模拟。
- **playout policy 的影响**：Fuego 等工作的结论是"模拟策略的质量 vs 模拟次数"存在权衡（随机策略最便宜但最弱）。本作业实测支持这一点：随机模拟对局 = 50/50 硬币。

---

## 5. 性能实测（决定 n_playout / 时间预算）

环境：Python 3.12（DSH 自带）+ numpy 2.3.5，17×13，seed 5002，纯 Python 棋盘用 flat list。

| 项目 | 实测 |
|---|---|
| 随机模拟整局（含连通性判赢） | **3 300–3 700 playouts/s**，约 40 万步/s，平均 122.6 步/局 |
| 带树 + 半径 2 候选的 UCT（30 子局面，2 s 预算） | **约 6 100–6 500 playouts/s**（rollout 变短，反而更快） |
| 4.5 秒预算可得 | **≈ 2.7–2.9 万 playouts** |
| 全盘扫描判赢（40 子、提前退出） | 71 µs / 次 |
| 半径 2 候选点生成（60 子） | 381 µs / 次，161 个候选 ← **热点，别每个节点都重算** |

**强度对照**（同一套规则、同一 seed 棋盘）

| 对局 | 结果 |
|---|---|
| 战术型（能赢就赢 / 对手能赢就堵 / 否则随机） vs 纯随机 | **200/200 = 100%** |
| 纯 UCT（0.3 s/步 ≈ 1 800 playouts，半径 2 候选） vs 战术型 | **5/6 胜** |

解读：
1. "能赢就赢、不能赢就堵"这种 30 行的战术外壳，比随机强到 100%——**几乎零成本的提升，必须加**。
2. 纯 UCT 在 0.3 s/步就已经压着战术型打（5/6），说明 5 秒预算下纯 UCT 完全可行；真正的对手是"同样加了战术的强队"，那才是需要 progressive bias / 棋形特征 / 更好的 rollout 的地方。
3. 随机模拟对双方 50/50 → 单次 rollout 的方差极高，**想变强要么增加 playout 数，要么让 rollout 更"懂"棋**（这正好是报告里可以展开的 MCTS 理解）。

---

## 6. 建议的实现方案（等用户确认后动手）

### 6.1 `best_move`：UCT + 战术外壳

```
best_move(state, color):
  1) 战术层（先于搜索）：
     a. 是否存在一着成"恰好五连"的点 → 直接下（胜）。
     b. 对手是否有一着成五的点 → 占掉（必要时检查多个）。
     c. 其余情况进 MCTS。
  2) MCTS：
     - 根候选 = 距任意棋子 Chebyshev ≤ 2 的空点（空盘时取全部/中心附近）。
     - 树节点存 (move, parent, n, w, children, 未扩展候选)；节点落子用 board 拷贝或 undo 栈。
     - selection: 对手层取 min、自己层取 max（negamax 风格 UCB），或纯 UCT（每节点对"轮到谁"取 max）。
     - expansion: 随机弹出一个未扩展候选。
     - simulation: 随机走到终局；**回传视角固定为根玩家**（draw 按白胜算，即黑视角为 -1）。
     - 时间控制：`time.perf_counter()` 到 4.2–4.5 s 停（留出绘制余量）；返回访问次数最多的子节点；
       若有"必胜着"（term 子节点）立即返回。
     - 树复用：全局缓存 `last_state -> 子树`，`state` 完全一致才复用（竞赛里每步都会重新调用）。
  3) 兜底：任何异常都要有合法点返回（不能崩，崩了整局算负）。
```

**关键实现细节（都不难，但漏了就丢分）**

- 节点落子检查必须是**局部**判赢（只看新落点 4 个方向），别每次全盘扫描。
- 候选点半径 2 的生成要增量维护（按落子点更新邻居集合），否则成为瓶颈（60 子时 381 µs/次）。
- 常量全部从 `project_skeleton` 里取（`NUM_OF_ROWS` 等），不要写 17/13/0.85。
- `best_move` 里不要 `print` 大量日志（竞赛输出会拖慢/污染）。
- 只 import pygame/numpy/time。

### 6.2 `check_result`：全盘扫描 + 极大连通段

```
check_result(state):
  for 每个非空点 i:
      for 4 个方向:
          向两侧走：同色且"该边存在"才继续；
          段长 == 5 → return True, np.array(5 个坐标)
  return False, np.ones((5,2))*-1
```
注意：段长算法天然满足 Figure 4（6 子不赢）与 Figure 5（6 颗子但连通段 5 赢）。返回顺序要求是"连成五子"的 5 个点，`draw_stone` 用它们加高亮。

### 6.3 `main(human_color)`：按 (a)–(h) 抄骨架结构

- 用骨架里的 `draw_board` / `draw_stone` / `print_result`，不要重写。
- 点击换算 `r=round((y-PAD_y)/SEP_y)`、`c=round((x-PAD_x)/SEP_x)`，落子前检查 `0<=r<N_R`、`0<=c<N_C` 且 `board[r,c]==0`。
- 人机轮转顺序由 `human_color` 决定：`+1` 人先手、`-1` 电脑先手；其它值 → `pg.quit()` 返回（可选：自对弈动画）。
- 每步：`draw_stone(new, highlight=True)` → 重绘旧子去掉高亮 → `check_result` → 赢则 `print_result` + 高亮 5 子 + 锁定。
- 满盘：自己判 `not board.any()` → `print_result(surface, 0)` + 锁定。
- `while running:` 里必须有 `pg.event.get()`，否则窗口假死。

### 6.4 运行环境（需要你确认）

- 系统 `python3` 是 **3.14.4**：没有 pip、没有 numpy/pygame；`pygame 2.6.1` 官方 wheel 只到 **cp313**，装不上。
- 两个方案：
  1. **（推荐）** 用 `uv` 建 3.12 虚拟环境：`uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python pygame numpy`（pygame 2.6.1 有 cp312 manylinux wheel），之后 `./.venv/bin/python project_skeleton.py`。
  2. 系统 3.14 装 `pygame-ce`（2.5.8 有 cp314 wheel，`import pygame` 兼容），但需要 `uv pip install --system`，会污染系统 Python，不建议。
- 显示器：`DISPLAY=:0`、`WAYLAND_DISPLAY=wayland-0` 可用，能真的弹出窗口。

### 6.5 报告（35%）可用的素材

- MCTS 四步（selection / expansion / simulation / backprop）、UCT 公式与 exploration 常数。
- 本作业的特殊性（这是"深刻理解"的好素材）：连通边 → 不是所有 5 格窗口可行（61.3%）；斜向恒连通（69% 可行窗口）；exact-5 → overline 不赢、合并段可能"白干"；平局=白胜的不对称；221 格 + 随机边 → 树宽、时间预算、候选剪枝。
- 实测数据（第 5 节）+ 对局数据（战术 100%、UCT 5/6）→ "策略"章节的硬证据。

---

## 7. 待你确认 / 尚未解决

1. **平局口径**：`check_result` 满盘返回 `False`（由 main 打印 `'Draw!'`），还是返回白胜？我按前者理解（"白胜"只用于竞赛记分），需要和助教确认。
2. **环境**：是否同意在项目目录建 `.venv`（Python 3.12）+ 安装 pygame/numpy？（或你已有别的环境，告诉我用哪个解释器）
3. **下一步**：先写报告草稿，还是先实现程序（`best_move` 的 UCT + 战术外壳、`check_result`、`main`）？
4. **是否要冲竞赛**：如果要，需要再加 progressive bias / 棋形特征（工作量约 +1–2 天）；如果只要 1–2 轮 + 报告分，第 6 节方案够用。

## 8. 证据可追溯

- 图：`/tmp/proj_pdf/fig3.png`、`fig4.png`、`fig5.png`、`fig6.png`（论文截图 400 dpi 裁切）
- 脚本：`/tmp/proj_check/repro_board.py`（复现 seed 5002 边图案）、`stats.py`（棋盘统计 + 战术 vs 随机）、`uct.py`（UCT 吞吐 + 对战）、`feasibility.py`（模拟速度）
- 文件：`project_.pdf`（6 页）、`_pygame.pdf`（14 页）、`project_skeleton.py`（完整可运行骨架）、`groups.xlsx`（17 组）
