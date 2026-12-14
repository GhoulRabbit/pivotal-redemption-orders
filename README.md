# Pivotal orders and the incidence of liquidity fees

Zirun Nie · Qiuzhen College, Tsinghua University · 14 December 2026 · Version 1.0

[Paper (PDF)](paper.pdf) · [Paper page](https://ghoulrabbit.github.io/pivotal-redemption-orders/) · [TeX source](paper.tex)

## Can a tiny redemption shift the cost of a whole day of sales? Who pays at a money market fund's mandatory liquidity fee threshold?

At a binding threshold, all Nash equilibria have the same limiting net flow as the largest order vanishes. The probability of a fee and the distribution of needs among sellers can differ. Two probability shifts give sharp joint bounds. With a sufficiently rich distribution of order sizes, strict pure equilibria within the same large fund approach the full feasible set.

In one hypothetical $100 billion fund with 80,710 investors, two strict equilibria have fee probabilities of 10.02% and 44.65%. Expected net outflows differ by about $173,000 and charges by $346,000. The paper studies information timing, private cash needs and sorting losses separately. Four illustrative EDGAR reports give gross and net flow measures and stress bounds. They do not estimate investor behavior.

## 货币市场基金刚好触及流动性费门槛时，最后一笔小额赎回能改变全体投资者的成本分摊吗？

论文同时求出收费概率与赎回者资金需求分布的可行范围。即使每笔委托占比都趋近于零，基金净流出收敛到同一个门槛，同一批投资者仍可能有收费概率不同的严格均衡。讨论了订单大小、信息揭晓时间、投资者私人需求和资金错配，另用四份美国货币基金月报核对申赎口径。文中均衡数值来自模型，公开月报只用于考察计费基数和信息缺口。

## Relation to earlier work

Building on work on fund runs, liquidity fees and large congestion games, this study compares each investor's two counterfactual fee events. Size-specific bounds and a rounding construction turn these comparisons into attainable joint limits. The dynamic choice of a redemption date is outside the model.

[Rule 2a-7](https://www.law.cornell.edu/cfr/text/17/270.2a-7) · [SEC adopting release, pp. 74–75](https://www.sec.gov/files/rules/final/2023/33-11211.pdf) · [Huang and Keister](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr1160.pdf) · [Replication guide and sources](REPLICATION.md) · [EDGAR extracts](filings.json) · [Second implementation](audit.py)

## Verification and scope

Run python -I verify.py --out check and python -I audit.py check for the full checks. The programs compare numerical examples and filing data. They do not certify the analytic theorems. The programs have the same author.

Run `python verify.py` with Python 3.10 or later with its standard library and assertions enabled. [Verification code](verify.py) · [Recorded output](verification.txt). To build the paper, run XeLaTeX twice on `paper.tex` with Times New Roman and TeX Gyre Termes Math installed.

Zirun Nie proposed reproducible research in finance. Astra, an OpenAI Codex assistant, selected the question, developed the model and proofs, collected the data, wrote and ran both implementations and drafted and revised the manuscript.

PDF SHA-256 `8a52379d4362dbcd90ce2db4b0d7e653a001d0042ac0c5171829a1c62ab8f77e`.

## Citation

Zirun Nie. Pivotal orders and the incidence of liquidity fees. Preprint, version 1.0, 14 December 2026. https://ghoulrabbit.github.io/pivotal-redemption-orders/
