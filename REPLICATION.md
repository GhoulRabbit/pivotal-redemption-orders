# Replicating Pivotal orders and the incidence of liquidity fees

## Offline run

Use Python 3.10 or newer with assertions enabled. The programs require no network, credentials, random seeds or third-party libraries. Run in a fresh copy of this directory.

```
python -I verify.py
python -I verify.py --out check
python -I audit.py check
xelatex -no-shell-escape -halt-on-error paper.tex
xelatex -no-shell-escape -halt-on-error paper.tex
```

The first command verifies the data fingerprint, runs the calculations and compares the generated table commands with tables.tex. Its expected output is in verification.txt. The second writes the same TeX commands to check/tables.tex and saves four CSV files. Use a new output directory to avoid overwriting earlier exports. audit.py evaluates those files separately and prints its own results. Both implementations were written by the same assistant. XeLaTeX needs Times New Roman and TeX Gyre Termes Math. The release build used TeX Live 2024. A rebuilt PDF may differ in timestamp and object identifiers.

* dates.csv contains every Item B.7 date, including an unmatched double zero. The first column is a string identifier with leading zeros. Amounts end in _cents. Blank previous_weekly_cents marks the first matched day of each month. The critical shortfall fraction is blank when gross redemptions are zero. The stress_lower field is the corner net rate, a lower bound for positive net flows at that corner. It has no lower-bound interpretation when the numerator is negative.
* pure.csv covers equal public positions with n from 10,000 through 12,047. The formula for asymptotic_phase deliberately uses the limiting price cutoff. Exact finite choices use the integrated costs even close to a count tie. Losses are basis points of initial assets.
* symmetric.csv contains binomial fixed points at the two slopes. The shift is the difference in sale rates multiplied by the square root of the population size.
* twosizes.csv contains two candidate equilibria at each population. The search is constructive and local. The margin certifies the two actions at the reported counts. It does not claim uniqueness or an exhaustive search in the large games. The second program checks every investor's incentive using separate quadrature.

## Raw inputs

The four rows below link to the actual SEC EDGAR reports. The numeric extract in filings.json is the complete input to the empirical calculations. Each record contains an accession-bearing source URL, EDGAR series and class identifiers, the report date and the series properties needed for inclusion. The data are US dollar strings in the units displayed in the filing. Decimal strings avoid binary rounding. Public filing reuse is described in the [SEC webmaster FAQ](https://www.sec.gov/about/webmaster-frequently-asked-questions).

|Report date|Series|Class|SEC accession and source|
|---|---|---|---|
|2026-07-31|S000007179|C000019654|[0000035402-26-004812](https://www.sec.gov/Archives/edgar/data/1022695/000003540226004812/xslN-MFP3_X01/primary_doc.xml)|
|2026-04-30|S000007179|C000019654|[0000035402-26-002747](https://www.sec.gov/Archives/edgar/data/1022695/000003540226002747/xslN-MFP3_X01/primary_doc.xml)|
|2026-03-31|S000007179|C000019654|[0000035402-26-002173](https://www.sec.gov/Archives/edgar/data/1022695/000003540226002173/xslN-MFP3_X01/primary_doc.xml)|
|2025-05-31|S000007182|C000019657|[0001752724-25-132172](https://www.sec.gov/Archives/edgar/data/1022695/000175272425132172/xslN-MFP3_X01/primary_doc.xml)|

These are purposive examples of large gross flows in two affiliated cash management series found in publicly indexed Form N-MFP3 reports. The other months of the funds were not sampled systematically. One must not use the fraction of outflows in these extracts as an estimate of how often a randomly chosen US fund triggers a fee.

### Crosswalk to the filed forms

1. Match Items 1, 2, 5, 7 and 8 to the date, registrant, series name, series code and one class. Check A.7, A.8, A.10 and A.10(a) for master, feeder, category and retail status. A.21 is yes and A.22 is no in each report. Items B.1, B.2 and B.4 identify the class and confirm that it accounts for the series net assets.
2. The field a is Item A.16, month-end net assets. The fully spelled liabilities field is A.15. The weekly array stores each date, the dollar value of weekly liquid assets and the percentage of total assets, in percentage points, from A.13(b,d). The extractor retained no holdings or private shareholder records. Weekly liquid assets are expressly a scale proxy. Their month-end dollar amount differs from A.15 plus A.16 by under 0.1% in all four reports, including a small positive difference in July. We do not assume a precise common valuation or rounding convention.
3. Item B.7(a) gives the days array, in the order [date, subscription dollars including reinvested dividends, redemption dollars]. The monthly array is B.7(b) in the same order of measures. Each gross column reconciles to its monthly total in cents. The weekly array is joined by date, never by row number.
4. The official source values were extracted from the rendered forms. To check extraction against EDGAR use the four direct links above and the crosswalk. The scripts operate on this fixed extract. They verify internal consistency and the SHA-256 fingerprint of the extract with LF line endings. Those tests do not independently authenticate an upstream filing or infer what a fund knew when deciding on its fee.

The corner stress uses a possible 2.5% shortfall of gross orders on the selling side, a decision base up to 105% of the larger current or previous weekly-liquidity total, and reported subscriptions as an upper bound. For the first match in a month it uses the current weekly-liquidity figure. All three selected dates have previous observations. No date is coded as a regulatory violation. Drivers of the model, including individual valuations and order sizes, are hypothetical throughout.

## Computation

The main program uses integer cents and rational arithmetic in the empirical inequalities. It uses 42-digit Decimal arithmetic, including logarithmic primitives for both branches, in finite public-order examples. Independent Bernoulli counts in the private-value examples are evaluated in double precision by recursion outward from the binomial mode. The graph in the paper uses the exact one-order phase function max(46/95 minus the horizontal coordinate, 0), with a horizontal guide at 46/103. It is drawn directly by TikZ.

The audit uses decimal accounting, a separate four-point Gauss–Legendre rule on each smooth branch, enumeration of every action profile for 6 to 13 equal positions at three widths, arithmetic progressions for the larger rank blocks and log-gamma binomial masses for private values. Its checks concern numerical examples. The analytic arguments and the preliminary literature comparison require ordinary scholarly review.
