# HopTether 跳跃-系留耦合验证

> 🏠 [账户主页](https://github.com/YIMENGLAOSHI) ｜ 🗂 [全目录 garden-index](https://github.com/YIMENGLAOSHI/garden-index) ｜ 📜 [运营登记 garden-registry](https://github.com/YIMENGLAOSHI/garden-registry)

> 状态：**RUNNING（零硬件阶段完成，外协等待机时）** ｜ 启动：2026-12-22
> 来源：[`garden-feasibility/scouting`](https://github.com/YIMENGLAOSHI/garden-feasibility) 编号 01 · R3 原生建造 · G2 集成缺口
> 纪律：全部结论标【假设】/证据级；失败也发布；不申请专利、不持权益。

## 一句话

在 Science Robotics 2025 已做掉「系留+测绘」（N-01-09）之后，本项目只打一个空白：
**跳跃动力学与系留绳的耦合**——先用零硬件仿真把摆振判据证伪/证实到极限，再上沙箱。

## 零硬件阶段结论（C-T1，E4 本地数值，360 格点）

1. **横跳全灭**：α=90° 摆振 72/72 >15°（17–85°），绳阻尼救不了 → 设计约束：必须垂直跳；
2. **名义工况可行**：垂直±2°、不越锚面，107/120（89%）通过 15° 判据；
3. **失效模式**：36 例越锚面（绳绕锚）；高跳速+弱阻尼+紧绳出现荡秋千泵浦放大（2°→20–60°）。

详见 [`sim/RESULTS.md`](sim/RESULTS.md)；判定与假设清单可复跑（`python sim/tether_sim.py`，零依赖）。

## 交付物

| 路径 | 内容 |
|---|---|
| [`sim/tether_sim.py`](sim/tether_sim.py) | 质点-弹簧阻尼绳 RK4 仿真 + 360 格点扫描（确定性，selftest 含负对照） |
| [`sim/RESULTS.md`](sim/RESULTS.md) | 结果、三个设计发现、方法澄清记录、假设 H-T1~T3 与证伪条件 |
| [`external/`](external/) | **外协五件套**：预注册（J1 摆振<15°/J2 越锚面/J3 重建<10cm/J4 样本量）+ 数据模板 + 判定脚本 + 预算（未询价）+ 方法 |
| [`docs/对照设计_N-01-09.md`](docs/对照设计_N-01-09.md) | 与绳降漫游车（N-01-09）的同任务对照协议（D1 碎石通过率 +20pp 等四判据 + 负对照） |

## 复跑（零依赖）

```bash
python sim/tether_sim.py --selftest   # 确定性 + 负对照
python sim/tether_sim.py > /tmp/out.json   # 全扫描
python external/analyze_hoptether.py      # 无数据 -> EXTERNAL_NOT_RUN
python -m unittest discover tests -v
```

## 下一步

1. 外协询价（`external/BUDGET.md` 全部【假设】档位待报价）；
2. 机时确认后按预注册开跑，判定脚本回执带 scope；
3. 若沙箱与 C-T1 预测方向相反（如横跳大量通过）→ H-T1 证伪、回流修订模型，不得挑引用。

## 边界

1. 仿真为二维质点+线性绳【假设】，结论限参数网格，不得外推；
2. 摆振 <15° 是映射可用的必要条件候选（H-T3），不是充分条件；
3. 不构成对 Science Robotics 2025 团队工作的复现或评价；对照限方案级。
