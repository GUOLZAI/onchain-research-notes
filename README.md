# 果篮子链上研究笔记

**On-chain Research Notes · 观察 · 依据 · 跟进**

把零散的链上观察记录整理成结构化研究笔记：按类别归档、生成时间线、统计分布、找出共享标签的关联记录，并列出待核实与待跟进事项。

> 仓库内置的是**演示用途编写的示例观察记录**，不对应真实链上事件、真实地址或真实数据。笔记只做记录与整理，不构成投资建议。

## 功能

| 模块 | 说明 |
| --- | --- |
| 输入读取 | 支持本地 JSON 与 CSV 观察记录 |
| 输入检查 | 缺少必填字段或编号重复的记录会被跳过并写入报告 |
| 分布概览 | 按类别、链、状态、可信度统计 |
| 时间线 | 按日期排列全部记录 |
| 分类笔记 | 每条记录保留观察、依据、标签、可信度与后续跟进 |
| 标签关联 | 找出被多条记录共同使用的标签 |
| 待跟进清单 | 汇总“待核实”和“跟踪中”的记录，另存为 CSV |

## 记录字段

| 字段 | 必填 | 说明 |
| --- | :---: | --- |
| `id` | ✓ | 记录编号 |
| `date` | ✓ | 观察日期 |
| `chain` | ✓ | 所属链或网络 |
| `category` | ✓ | 类别，如资金流向、协议动态、风险提示、生态观察 |
| `title` | ✓ | 标题 |
| `observation` | ✓ | 观察到的事实 |
| `evidence` | | 依据，JSON 中为列表，CSV 中用分号分隔 |
| `tags` | | 标签，JSON 中为列表，CSV 中用分号分隔 |
| `confidence` | | 可信度：高 / 中 / 低 |
| `status` | | 状态：待核实 / 跟踪中 / 已记录 |
| `follow_up` | | 后续跟进事项 |

## 结构

```text
src/onchain_notes/
  __main__.py                 读取、检查、整理与输出
data/
  sample_observations.json    示例观察记录
docs/
  notes.md                    示例结构化笔记
  notes.json                  示例笔记与统计
  follow_ups.csv              示例待跟进清单
```

## 运行

只依赖 Python 3.9+ 标准库，无需安装第三方包。

```bash
PYTHONPATH=src python3 -m onchain_notes
```

使用自己的记录：

```bash
PYTHONPATH=src python3 -m onchain_notes --input path/to/observations.json --out output
PYTHONPATH=src python3 -m onchain_notes --input path/to/observations.csv --out output
```

默认示例输出见 [docs/notes.md](docs/notes.md)。

## 记录原则

- 先写观察到的事实，再写依据。
- 没有依据的内容标记为待核实。
- 区分事实、来源标记与个人解读。

---

果篮子 · 以研究驱动判断
