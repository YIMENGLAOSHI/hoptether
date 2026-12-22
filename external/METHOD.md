# 外协包方法说明（METHOD）— HopTether 沙箱验证

> 五件套清单（与 `flow-topological-storage/experiments/C2_中性原子阵列验证/` 同构）：

| 文件 | 作用 |
|---|---|
| `PREREGISTRATION.md` | 预注册：判据 J1–J4、偏差控制、判定规则（开跑前冻结） |
| `data_template.csv` | 数据模板：每跳一行，含绳参数、初始绳态、θ、越锚面、重建误差 |
| `analyze_hoptether.py` | 判定脚本：无数据 EXTERNAL_NOT_RUN / 样本不足 INSUFFICIENT_DATA / 回执带 scope |
| `BUDGET.md` | 预算档位（全部【假设】未询价），合作方执行 |
| `METHOD.md` | 本清单与执行顺序 |

## 执行顺序

1. 合作方确认机时与报价（BUDGET）→ 台账登记；
2. 冻结本目录（git tag）→ 开跑；
3. 按 data_template.csv 回填实测 → 跑 `analyze_hoptether.py`；
4. 回执（JSON）连同原始 CSV 提交归档；失败跳不得删除。

## 与零硬件仿真的关系

C-T1（`sim/`）已在 360 格点上给出预测：垂直±2° 名义工况 89% 通过、横跳 0% 通过、
36 例越锚面。本实验**直接检验这三个预测**——若沙箱结果与预测方向相反（例如横跳大量
通过），按纪律记录为 H-T1 证伪并回流修订模型，不得只引用通过的部分。
