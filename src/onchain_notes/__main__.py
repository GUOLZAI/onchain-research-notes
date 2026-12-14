"""命令行入口：读取本地观察记录（JSON / CSV），整理为结构化研究笔记。"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from . import __version__

REQUIRED = ("id", "date", "chain", "category", "title", "observation")
CONFIDENCE_ORDER = {"高": 0, "中": 1, "低": 2}
STATUS_ORDER = ["待核实", "跟踪中", "已记录"]


def load(path: Path) -> tuple[list[dict], str]:
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        for r in rows:
            for key in ("evidence", "tags"):
                r[key] = [x.strip() for x in (r.get(key) or "").replace("；", ";").split(";") if x.strip()]
        return rows, "本地 CSV 输入"
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return data, "本地 JSON 输入"
    return list(data.get("observations", [])), data.get("note", "本地 JSON 输入")


def validate(rows: list[dict]) -> tuple[list[dict], list[str]]:
    clean, issues, seen = [], [], set()
    for i, r in enumerate(rows, 1):
        missing = [k for k in REQUIRED if not str(r.get(k, "")).strip()]
        if missing:
            issues.append(f"第 {i} 条缺少字段：{', '.join(missing)}，已跳过")
            continue
        if r["id"] in seen:
            issues.append(f"编号 {r['id']} 重复，已跳过")
            continue
        seen.add(r["id"])
        r = dict(r)
        r.setdefault("evidence", [])
        r.setdefault("tags", [])
        r["confidence"] = r.get("confidence") or "未标注"
        r["status"] = r.get("status") or "未标注"
        r["follow_up"] = r.get("follow_up") or "—"
        clean.append(r)
    clean.sort(key=lambda r: (r["date"], r["id"]))
    return clean, issues


def analyze(rows: list[dict]) -> dict:
    by_cat: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_cat[r["category"]].append(r)
    tags = Counter(t for r in rows for t in r["tags"])
    tag_ids: dict[str, list[str]] = defaultdict(list)
    for r in rows:
        for t in r["tags"]:
            tag_ids[t].append(r["id"])
    related = {t: ids for t, ids in tag_ids.items() if len(ids) > 1}
    return {
        "count": len(rows),
        "date_range": [rows[0]["date"], rows[-1]["date"]] if rows else [],
        "by_category": {k: len(v) for k, v in sorted(by_cat.items(), key=lambda kv: -len(kv[1]))},
        "by_chain": dict(Counter(r["chain"] for r in rows).most_common()),
        "by_status": dict(Counter(r["status"] for r in rows).most_common()),
        "by_confidence": dict(Counter(r["confidence"] for r in rows).most_common()),
        "tags": dict(tags.most_common()),
        "related_by_tag": related,
        "open_items": [r["id"] for r in rows if r["status"] in ("待核实", "跟踪中")],
    }


def bar(n: int, total: int, width: int = 12) -> str:
    filled = round(width * n / total) if total else 0
    return "█" * filled + "░" * (width - filled)


def build_markdown(rows: list[dict], stats: dict, source_note: str, issues: list[str]) -> str:
    L = ["# 果篮子链上研究笔记 · 结构化观察", "",
         f"> **数据说明**：{source_note.rstrip('。')}。本笔记只做记录与整理，不构成投资建议。", ""]
    if rows:
        L += [f"- 记录数量：{stats['count']} 条",
              f"- 记录区间：{stats['date_range'][0]} 至 {stats['date_range'][1]}",
              f"- 待跟进：{len(stats['open_items'])} 条（{', '.join(stats['open_items']) or '无'}）",
              f"- 工具版本：{__version__}", ""]
    if issues:
        L += ["## 输入检查", ""] + [f"- {x}" for x in issues] + [""]

    L += ["## 一、分布概览", ""]
    for title, key in (("按类别", "by_category"), ("按链", "by_chain"), ("按状态", "by_status"), ("按可信度", "by_confidence")):
        L += [f"**{title}**", "", "| 项目 | 数量 | 占比 |", "| --- | ---: | --- |"]
        for k, v in stats[key].items():
            L.append(f"| {k} | {v} | `{bar(v, stats['count'])}` |")
        L.append("")

    L += ["## 二、时间线", "", "| 日期 | 编号 | 链 | 类别 | 标题 | 状态 |", "| --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        L.append(f"| {r['date']} | {r['id']} | {r['chain']} | {r['category']} | {r['title']} | {r['status']} |")
    L.append("")

    L += ["## 三、分类笔记", ""]
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        groups[r["category"]].append(r)
    for cat in stats["by_category"]:
        L += [f"### {cat}", ""]
        for r in sorted(groups[cat], key=lambda r: (CONFIDENCE_ORDER.get(r["confidence"], 9), r["date"])):
            L += [f"#### {r['id']} · {r['title']}", "",
                  f"- 日期：{r['date']}　链：{r['chain']}　可信度：{r['confidence']}　状态：{r['status']}",
                  f"- 观察：{r['observation']}",
                  f"- 依据：{'；'.join(r['evidence']) if r['evidence'] else '未记录'}",
                  f"- 标签：{'、'.join(r['tags']) if r['tags'] else '无'}",
                  f"- 后续跟进：{r['follow_up']}", ""]

    L += ["## 四、标签关联", ""]
    if stats["related_by_tag"]:
        L += ["| 标签 | 关联记录 |", "| --- | --- |"]
        for t, ids in stats["related_by_tag"].items():
            L.append(f"| {t} | {', '.join(ids)} |")
    else:
        L.append("没有跨记录共享的标签。")
    L.append("")

    L += ["## 五、待跟进清单", ""]
    todo = [r for r in rows if r["id"] in stats["open_items"]]
    todo.sort(key=lambda r: (STATUS_ORDER.index(r["status"]) if r["status"] in STATUS_ORDER else 9, r["date"]))
    if todo:
        for r in todo:
            L.append(f"- [ ] **{r['id']}**（{r['status']}）{r['title']}：{r['follow_up']}")
    else:
        L.append("暂无待跟进事项。")
    L += ["", "---", "", "果篮子 · 以研究驱动判断 · 先核对事实，再给出判断。", ""]
    return "\n".join(L)


def main(argv=None) -> int:
    here = Path(__file__).resolve()
    default_input = here.parents[2] / "data" / "sample_observations.json"
    p = argparse.ArgumentParser(description="果篮子链上研究笔记：整理本地观察记录")
    p.add_argument("--input", default=str(default_input) if default_input.exists() else None,
                   help="本地 JSON 或 CSV 观察记录（默认使用仓库内示例）")
    p.add_argument("--out", default="output", help="输出目录（默认 output）")
    a = p.parse_args(argv)
    if not a.input:
        p.error("请通过 --input 指定 JSON 或 CSV 文件")
    src = Path(a.input)
    rows, note = load(src)
    rows, issues = validate(rows)
    stats = analyze(rows)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "notes.md").write_text(build_markdown(rows, stats, note, issues), encoding="utf-8")
    (out / "notes.json").write_text(json.dumps({"source_note": note, "stats": stats, "observations": rows, "issues": issues},
                                               ensure_ascii=False, indent=2), encoding="utf-8")
    with (out / "follow_ups.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "date", "status", "title", "follow_up"])
        for r in rows:
            if r["id"] in stats["open_items"]:
                w.writerow([r["id"], r["date"], r["status"], r["title"], r["follow_up"]])
    print(f"果篮子链上研究笔记 v{__version__} · 输入 {src}")
    print(f"  有效记录 {stats['count']} 条，跳过 {len(issues)} 条")
    print(f"  类别分布：{stats['by_category']}")
    print(f"  待跟进：{len(stats['open_items'])} 条")
    print(f"输出目录：{out.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
