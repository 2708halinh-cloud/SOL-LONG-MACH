"""Kiểm định ba mô hình trên các chỉ số W đã tính."""
from __future__ import annotations
import argparse
import json
from itertools import combinations
from pathlib import Path
from scipy import stats

def eta_squared(groups):
    values = [x for group in groups for x in group]
    if not values:
        return None
    grand = sum(values) / len(values)
    ss_between = sum(len(g) * (sum(g)/len(g) - grand) ** 2 for g in groups if g)
    ss_total = sum((x-grand)**2 for x in values)
    return ss_between / ss_total if ss_total else 0.0

def run_tests(records, metrics=("W_freq", "W_score")):
    models = sorted({row["model"] for row in records})
    if len(models) != 3:
        raise ValueError(f"Cần đúng 3 mô hình; nhận được {len(models)}: {models}")
    output = {}
    for metric in metrics:
        groups = {m: [float(r[metric]) for r in records if r["model"] == m and r.get(metric) is not None] for m in models}
        if any(len(v) < 2 for v in groups.values()):
            raise ValueError(f"Mỗi mô hình cần ít nhất 2 quan sát hợp lệ cho {metric}")
        arrays = [groups[m] for m in models]
        anova = stats.f_oneway(*arrays)
        kw = stats.kruskal(*arrays)
        pairs = []
        pair_list = list(combinations(models, 2))
        for a, b in pair_list:
            test = stats.mannwhitneyu(groups[a], groups[b], alternative="two-sided", method="auto")
            pairs.append({"model_a": a, "model_b": b, "U": float(test.statistic),
                          "p_raw": float(test.pvalue),
                          "p_bonferroni": min(1.0, float(test.pvalue) * len(pair_list))})
        output[metric] = {
            "n_by_model": {m: len(groups[m]) for m in models},
            "one_way_anova": {"F": float(anova.statistic), "p": float(anova.pvalue)},
            "kruskal_wallis": {"H": float(kw.statistic), "p": float(kw.pvalue)},
            "eta_squared": eta_squared(arrays),
            "pairwise_mann_whitney_bonferroni": pairs,
            "interpretation_note": "Kiểm định độc lập không mô hình hóa việc cùng prompt được dùng cho mọi model; cần phân tích ghép/mixed-effects để xác nhận."
        }
    return {"schema": "01_COACHING_STATISTICS_V1", "models": models, "results": output}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", help="JSON do phan_tich_pythagoras.py tạo")
    parser.add_argument("output", help="JSON thống kê")
    args = parser.parse_args()
    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    result = run_tests(data.get("records", []))
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

if __name__ == "__main__":
    main()
