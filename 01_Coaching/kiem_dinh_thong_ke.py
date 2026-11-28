"""Kiểm định ba mô hình; giữ cả phân tích độc lập và phân tích ghép theo prompt."""
from __future__ import annotations

import argparse
import json
import math
from itertools import combinations
from pathlib import Path
from collections import defaultdict

from scipy import stats


def _finite(values):
    return [float(value) for value in values
            if value is not None and math.isfinite(float(value))]


def eta_squared(groups):
    """Eta-squared một yếu tố: SS_between / SS_total."""
    clean = [_finite(group) for group in groups]
    values = [value for group in clean for value in group]
    if not values:
        return None
    grand = sum(values) / len(values)
    ss_between = sum(
        len(group) * (sum(group) / len(group) - grand) ** 2
        for group in clean if group
    )
    ss_total = sum((value - grand) ** 2 for value in values)
    return ss_between / ss_total if ss_total else 0.0


def _paired_prompt_values(records, models, metric):
    """Trung bình các lần lặp trong từng prompt×model; chỉ giữ prompt đủ 3 model."""
    buckets = defaultdict(list)
    for row in records:
        prompt_id = row.get("prompt_id")
        value = row.get(metric)
        model = row.get("model")
        if prompt_id is None or model not in models or value is None:
            continue
        value = float(value)
        if math.isfinite(value):
            buckets[(str(prompt_id), model)].append(value)

    prompt_ids = sorted({prompt_id for prompt_id, _ in buckets})
    complete = []
    for prompt_id in prompt_ids:
        if all(buckets.get((prompt_id, model)) for model in models):
            complete.append([
                sum(buckets[(prompt_id, model)]) / len(buckets[(prompt_id, model)])
                for model in models
            ])
    return complete


def run_tests(records, metrics=("W_freq", "W_score")):
    models = sorted({row["model"] for row in records if row.get("model")})
    if len(models) != 3:
        raise ValueError(f"Cần đúng 3 mô hình; nhận được {len(models)}: {models}")

    output = {}
    for metric in metrics:
        groups = {
            model: _finite([
                row.get(metric) for row in records if row.get("model") == model
            ])
            for model in models
        }
        if any(len(values) < 2 for values in groups.values()):
            raise ValueError(f"Mỗi mô hình cần ít nhất 2 quan sát hợp lệ cho {metric}")

        arrays = [groups[model] for model in models]
        anova = stats.f_oneway(*arrays)
        kw = stats.kruskal(*arrays)

        pairs = []
        pair_list = list(combinations(models, 2))
        for model_a, model_b in pair_list:
            left, right = groups[model_a], groups[model_b]
            test = stats.mannwhitneyu(
                left, right, alternative="two-sided", method="auto"
            )
            denominator = len(left) * len(right)
            rank_biserial = (
                2.0 * float(test.statistic) / denominator - 1.0
                if denominator else None
            )
            p_raw = float(test.pvalue)
            pairs.append({
                "model_a": model_a,
                "model_b": model_b,
                "n_a": len(left),
                "n_b": len(right),
                "U": float(test.statistic),
                "p_raw": p_raw,
                "p_bonferroni": min(1.0, p_raw * len(pair_list)),
                "rank_biserial": rank_biserial
            })

        paired = _paired_prompt_values(records, models, metric)
        if len(paired) >= 3:
            friedman = stats.friedmanchisquare(
                *[[row[index] for row in paired] for index in range(3)]
            )
            friedman_result = {
                "n_complete_prompts": len(paired),
                "statistic": float(friedman.statistic),
                "p": float(friedman.pvalue),
                "replicates_handling": "Lấy trung bình các replicate trong từng prompt×model trước khi ghép."
            }
        else:
            friedman_result = {
                "n_complete_prompts": len(paired),
                "statistic": None,
                "p": None,
                "note": "Cần ít nhất 3 prompt có đủ dữ liệu của cả ba mô hình."
            }

        output[metric] = {
            "n_by_model": {model: len(groups[model]) for model in models},
            "one_way_anova": {
                "F": float(anova.statistic), "p": float(anova.pvalue)
            },
            "kruskal_wallis": {
                "H": float(kw.statistic), "p": float(kw.pvalue)
            },
            "eta_squared": eta_squared(arrays),
            "friedman_paired_by_prompt": friedman_result,
            "pairwise_mann_whitney_bonferroni": pairs,
            "interpretation_note": (
                "ANOVA/Kruskal–Wallis và Mann–Whitney là phân tích không ghép; "
                "Friedman ghép theo prompt là kiểm tra bổ sung. Các replicate "
                "được giữ lồng trong prompt×model khi tính Friedman. "
                "Eta-squared là kích thước hiệu ứng của ANOVA."
            )
        }

    return {
        "schema": "01_COACHING_STATISTICS_V2",
        "models": models,
        "results": output
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", help="JSON do phan_tich_pythagoras.py tạo")
    parser.add_argument("output", help="Tệp JSON thống kê")
    args = parser.parse_args()
    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    result = run_tests(data.get("records", []))
    Path(args.output).write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
