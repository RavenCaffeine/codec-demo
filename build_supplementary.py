#!/usr/bin/env python3
"""Build supplementary.html (S4 statistics + S5 per-language WER/PER).

Reads the CSVs produced in ../汇总数据/R3Q6_significance and ../汇总数据/R3Q7_language
and writes one self-contained page with the data inlined.
Usage:  python build_supplementary.py
"""
import json, os, datetime
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "汇总数据")

ci = pd.read_csv(os.path.join(SRC, "R3Q6_significance", "per_config_mean_ci95.csv"))
pw = pd.read_csv(os.path.join(SRC, "R3Q6_significance", "pairwise_pvalues.csv"))
lang = pd.read_csv(os.path.join(SRC, "R3Q7_language", "wer_per_by_language.csv"))

BLOCKS = [("Data scale", "(a)", "Hours"), ("Hop size", "(b)", "Hop"),
          ("Feature dim", "(c)", "Dim D"), ("Codebook width", "(d)", "Width K"),
          ("Codebook depth", "(f)", "Depth N")]
METRICS = ["mel_mae", "mcd", "pesq", "f0_rmse", "f0_corr", "wer", "per", "spk_sim", "utmos"]

data = {"blocks": [], "lang": [], "generated": datetime.date.today().isoformat()}
for name, tag, head in BLOCKS:
    b = {"name": name, "tag": tag, "head": head, "configs": [], "ci": {}, "pairs": {"adjacent": [], "vs_reference": []}}
    sub = ci[ci.block == name]
    b["configs"] = list(dict.fromkeys(sub.config.astype(str)))
    for r in sub.itertuples():
        b["ci"].setdefault(str(r.config), {})[r.metric] = [r.mean, r.ci95_low, r.ci95_high]
    for typ in ("adjacent", "vs_reference"):
        s = pw[(pw.block == name) & (pw.type == typ)]
        for (a, c), g in s.groupby(["config_a", "config_b"], sort=False):
            b["pairs"][typ].append({"a": str(a), "b": str(c), "m": {
                r.metric: [r.diff_a_minus_b, r.ci95_low, r.ci95_high, r.p_holm, str(r.better)] for r in g.itertuples()}})
    data["blocks"].append(b)

cols = ["block", "config", "en_wer_mean_%", "zh_wer_mean_%", "all_wer_mean_%",
        "en_per_mean_%", "zh_per_mean_%", "all_per_mean_%",
        "en_wer_ci95_%", "zh_wer_ci95_%", "en_per_ci95_%", "zh_per_ci95_%"]
data["lang"] = [dict(zip(["block", "config", "en_wer", "zh_wer", "all_wer", "en_per", "zh_per", "all_per",
                          "en_wer_ci", "zh_wer_ci", "en_per_ci", "zh_per_ci"],
                         [str(x) if i < 2 else x for i, x in enumerate(row)]))
                for row in lang[cols].itertuples(index=False)]
data["lang_gt"] = {"en_wer": 2.63, "zh_wer": 6.13, "all_wer": 4.38, "en_per": 1.60, "zh_per": 4.79, "all_per": 3.20}


# ---- S3: codebook perplexity / utilization ----
CB = os.path.join(SRC, "R3Q5_codebook", "codebook_perplexity_utilization_100k.csv")
cb = pd.read_csv(CB)
data["s3_table"] = json.loads(cb.to_json(orient="records"))

# ---- S1: rate / precision / cost ----
RT = os.path.join(SRC, "R3Q1Q3_rate")
data["s1_quant"] = json.loads(pd.read_csv(os.path.join(RT, "quantized_rate_cost.csv")).to_json(orient="records"))
data["s1_cont"] = json.loads(pd.read_csv(os.path.join(RT, "continuous_rate.csv")).to_json(orient="records"))

tpl = open(os.path.join(HERE, "supplementary.template.html"), encoding="utf-8").read()
out = tpl.replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False))
open(os.path.join(HERE, "supplementary.html"), "w", encoding="utf-8").write(out)
print("wrote supplementary.html")
