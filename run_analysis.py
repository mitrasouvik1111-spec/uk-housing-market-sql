"""UK housing market analytics: HM Land Registry Price Paid data, analysed in SQL (DuckDB).

Usage:
    python run_analysis.py --data-dir data --years 2023 2024 2025

Downloads any missing yearly files, runs every query in sql/ in order, writes the
results to reports/*.csv, static charts to reports/figures/ and an interactive
dashboard to docs/index.html (served by GitHub Pages).
"""
from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

ROOT = Path(__file__).parent
SQL = ROOT / "sql"
REPORTS = ROOT / "reports"
FIGS = REPORTS / "figures"
DOCS = ROOT / "docs"
URL = "http://prod.publicdata.landregistry.gov.uk.s3-website-eu-west-1.amazonaws.com/pp-{year}.csv"

INK, MUTED, GRID = "#1f2937", "#6b7280", "#e5e7eb"
BLUE, ORANGE, TEAL, RED = "#2563eb", "#ea580c", "#0d9488", "#dc2626"
plt.rcParams.update({
    "figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED,
    "ytick.color": MUTED, "axes.grid": True, "grid.color": GRID, "font.size": 10,
    "axes.titleweight": "bold", "axes.titlesize": 12, "axes.axisbelow": True,
})


def download(data_dir: Path, years: list[int]) -> list[Path]:
    data_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for y in years:
        p = data_dir / f"pp-{y}.csv"
        if not p.exists():
            print(f"downloading {y} ...")
            urllib.request.urlretrieve(URL.format(year=y), p)
        paths.append(p)
    return paths


def run_sql(con: duckdb.DuckDBPyConnection, files: list[Path]) -> dict[str, pd.DataFrame]:
    file_list = "[" + ", ".join(f"'{p.as_posix()}'" for p in files) + "]"
    con.execute((SQL / "00_load.sql").read_text(encoding="utf-8").replace("{files}", file_list))
    out = {}
    for q in sorted(SQL.glob("0[1-9]_*.sql")):
        name = q.stem[3:]
        df = con.execute(q.read_text(encoding="utf-8")).df()
        df.to_csv(REPORTS / f"{name}.csv", index=False)
        out[name] = df
        print(f"{q.name}: {len(df):,} rows")
    return out


def gbp(x, _=None):
    return f"£{x/1000:,.0f}k"


def charts(r: dict[str, pd.DataFrame]) -> dict:
    FIGS.mkdir(parents=True, exist_ok=True)
    s = {}

    # 1. monthly volume and price
    m = r["monthly_trend"].copy()
    m["sale_month"] = pd.to_datetime(m["sale_month"])
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
    for mk, c in [("Rest of England & Wales", BLUE), ("London", ORANGE)]:
        d = m[m.market == mk]
        a1.plot(d.sale_month, d.transactions, color=c, lw=2, label=mk)
        a2.plot(d.sale_month, d.median_price_3m, color=c, lw=2, label=mk)
    for a in (a1, a2):
        a.axvline(pd.Timestamp("2025-04-01"), color=RED, ls="--", lw=1)
    a1.text(pd.Timestamp("2025-04-08"), a1.get_ylim()[1] * 0.92, "stamp duty\nrises 1 Apr 2025",
            color=RED, fontsize=9, va="top")
    a1.set_title("Monthly completed sales")
    a1.set_yscale("log")
    a1.legend(frameon=False)
    a2.set_title("Median sale price (3-month rolling)")
    a2.yaxis.set_major_formatter(gbp)
    fig.tight_layout()
    fig.savefig(FIGS / "monthly_trend.png")
    plt.close(fig)

    # 2. stamp-duty rush: YoY change in March 2025 and April 2025 by band
    sd = r["stamp_duty_deadline"].copy()
    sd["sale_month"] = pd.to_datetime(sd["sale_month"])
    rush = sd[sd.sale_month.isin(pd.to_datetime(["2025-03-01", "2025-04-01"]))]
    if not rush.empty:
        piv = rush.pivot(index="price_band", columns="sale_month", values="yoy_change_pct")
        piv.columns = [c.strftime("%b %Y") for c in piv.columns]
        fig, ax = plt.subplots(figsize=(9, 4.5))
        x = range(len(piv))
        w = 0.38
        ax.bar([i - w / 2 for i in x], piv.iloc[:, 0], w, color=ORANGE, label=f"{piv.columns[0]} (before deadline)")
        if piv.shape[1] > 1:
            ax.bar([i + w / 2 for i in x], piv.iloc[:, 1], w, color=BLUE, label=f"{piv.columns[1]} (after)")
        ax.axhline(0, color=INK, lw=0.8)
        ax.set_xticks(list(x), [b[3:] for b in piv.index])
        ax.set_ylabel("change in sales vs same month 2024 (%)")
        ax.set_title("Buyers rushed to complete before the April 2025 stamp duty rise")
        ax.legend(frameon=False)
        fig.tight_layout()
        fig.savefig(FIGS / "stamp_duty_rush.png")
        plt.close(fig)
        s["stamp_duty_yoy"] = {c: piv[c].round(1).to_dict() for c in piv.columns}

    # national month-level spike
    tot = sd.groupby("sale_month")[["transactions", "transactions_prev_year"]].sum()
    for mth in ["2025-03-01", "2025-04-01"]:
        t = pd.Timestamp(mth)
        if t in tot.index and tot.loc[t, "transactions_prev_year"] > 0:
            s[f"total_yoy_{t:%b_%Y}"] = round((tot.loc[t, "transactions"] / tot.loc[t, "transactions_prev_year"] - 1) * 100, 1)

    # 3. price heaping
    h = r["price_heaping"]
    latest = h.sale_year.max()
    hy = h[h.sale_year == latest]
    fig, ax = plt.subplots(figsize=(10, 4.5))
    colors = [ORANGE if b % 50000 == 0 else BLUE for b in hy.bucket_end]
    ax.bar(hy.bucket_end - 2500, hy.transactions, width=4500, color=colors)
    ax.xaxis.set_major_formatter(gbp)
    ax.set_title(f"Sale prices pile up at round numbers ({latest}, £5k buckets; orange = up to a £50k mark)")
    ax.set_ylabel("sales")
    fig.tight_layout()
    fig.savefig(FIGS / "price_heaping.png")
    plt.close(fig)
    hb = hy.set_index("bucket_end").transactions
    heap = {}
    for t in (200000, 250000, 300000, 400000, 425000, 500000):
        upto, after = hb.get(t), hb.get(t + 5000)
        if upto and after:
            heap[f"£{t//1000}k"] = round(upto / after, 2)
    s["heaping_ratio_upto_vs_next"] = heap
    s["round_price_share"] = round(float((hy.transactions * hy.round_share).sum() / hy.transactions.sum()), 3)

    # 4. new-build premium
    nb = r["new_build_premium"].copy()
    nb["label"] = nb.property_type.map({"D": "Detached", "S": "Semi", "T": "Terraced", "F": "Flat"})
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.barh(nb.label, nb.like_for_like_premium_pct, color=TEAL)
    for y, v in enumerate(nb.like_for_like_premium_pct):
        ax.text(v + 0.5, y, f"+{v:.0f}%", va="center", color=INK)
    ax.set_xlabel("premium over established homes, same district & year (%)")
    ax.set_title("New-build premium, like for like")
    fig.tight_layout()
    fig.savefig(FIGS / "new_build_premium.png")
    plt.close(fig)
    s["new_build_premium_pct"] = dict(zip(nb.label, nb.like_for_like_premium_pct.round(1)))

    # 5. property type
    ft = r["flats_lease"]
    s["type_yoy_latest"] = (ft[ft.sale_year == ft.sale_year.max()]
                            .set_index(["market", "property_type"]).yoy_pct.dropna().to_dict())
    s["type_yoy_latest"] = {f"{k[0]} | {k[1]}": v for k, v in s["type_yoy_latest"].items()}

    # 6. district league
    dl = r["district_league"]
    yr = dl.year_to.max()
    d = dl[dl.year_to == yr]
    top, bottom = d.head(10), d.tail(10)
    both = pd.concat([top, bottom]).drop_duplicates("district")
    fig, ax = plt.subplots(figsize=(8, 7))
    both = both.sort_values("mix_adjusted_change_pct")
    ax.barh(both.district.str.title(), both.mix_adjusted_change_pct,
            color=[TEAL if v >= 0 else RED for v in both.mix_adjusted_change_pct])
    ax.axvline(0, color=INK, lw=0.8)
    ax.set_xlabel(f"mix-adjusted median price change, {yr-1} to {yr} (%)")
    ax.set_title(f"Fastest rising and falling districts, {yr}")
    fig.tight_layout()
    fig.savefig(FIGS / "district_league.png")
    plt.close(fig)
    s["districts_ranked"] = int(len(d))
    s["top_districts"] = top[["district", "mix_adjusted_change_pct"]].head(5).values.tolist()
    s["bottom_districts"] = bottom[["district", "mix_adjusted_change_pct"]].tail(5).values.tolist()
    return s


def dashboard(r: dict[str, pd.DataFrame]) -> None:
    DOCS.mkdir(exist_ok=True)
    m = r["monthly_trend"]
    sd = r["stamp_duty_deadline"]
    h = r["price_heaping"]
    dl = r["district_league"]
    nb = r["new_build_premium"]
    yr = int(dl.year_to.max())
    fig = make_subplots(
        rows=3, cols=2, vertical_spacing=0.1, horizontal_spacing=0.08,
        specs=[[{}, {}], [{"colspan": 2}, None], [{}, {}]],
        subplot_titles=("Monthly completed sales", "Median price, 3-month rolling",
                        "Sales by £5k price bucket (latest year)",
                        "Sales vs a year earlier, by price band",
                        f"District price change {yr-1}→{yr}"))
    for mk, c in [("Rest of England & Wales", BLUE), ("London", ORANGE)]:
        d = m[m.market == mk]
        fig.add_scatter(x=d.sale_month, y=d.transactions, name=mk, line=dict(color=c), row=1, col=1,
                        legendgroup=mk)
        fig.add_scatter(x=d.sale_month, y=d.median_price_3m, name=mk, line=dict(color=c), row=1, col=2,
                        legendgroup=mk, showlegend=False)
    hy = h[h.sale_year == h.sale_year.max()]
    fig.add_bar(x=hy.bucket_end - 2500, y=hy.transactions, marker_color=TEAL, showlegend=False,
                hovertemplate="bucket centre £%{x:,.0f}: %{y:,} sales<extra></extra>", row=2, col=1)
    palette = [MUTED, ORANGE, BLUE, TEAL]
    for (band, d), c in zip(sd.dropna(subset=["yoy_change_pct"]).groupby("price_band"), palette):
        fig.add_scatter(x=d.sale_month, y=d.yoy_change_pct, name=band[3:], line=dict(color=c),
                        row=3, col=1)
    d = dl[dl.year_to == yr].sort_values("mix_adjusted_change_pct")
    fig.add_box(x=d.mix_adjusted_change_pct, text=d.district.str.title(), boxpoints="all", jitter=0.5,
                name="districts", marker_color=BLUE, showlegend=False,
                hovertemplate="%{text}: %{x:.1f}%<extra></extra>", row=3, col=2)
    fig.update_yaxes(type="log", row=1, col=1)
    fig.update_yaxes(tickprefix="£", row=1, col=2)
    fig.update_xaxes(tickprefix="£", row=2, col=1)
    fig.update_yaxes(ticksuffix="%", row=3, col=1)
    fig.update_xaxes(ticksuffix="%", row=3, col=2)
    fig.update_layout(height=1250, template="plotly_white", font=dict(family="Inter, Segoe UI, sans-serif"),
                      margin=dict(t=110, l=40, r=20, b=40), legend=dict(orientation="h", y=1.09, x=0))
    fig.update_yaxes(showticklabels=False, row=3, col=2)
    body = fig.to_html(full_html=False, include_plotlyjs="cdn")
    prem = ", ".join(f"{t}: +{v:.0f}%" for t, v in zip(
        nb.property_type.map({"D": "detached", "S": "semi", "T": "terraced", "F": "flats"}),
        nb.like_for_like_premium_pct))
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>UK Housing Market Dashboard · HM Land Registry</title>
<style>body{{font-family:Inter,'Segoe UI',sans-serif;max-width:1200px;margin:0 auto;padding:24px;color:#1f2937}}
h1{{margin-bottom:4px}} .sub{{color:#6b7280;margin-top:0}} .note{{color:#6b7280;font-size:14px}}</style></head>
<body><h1>UK Housing Market Dashboard</h1>
<p class="sub">Every residential sale in England &amp; Wales, {int(m.sale_month.astype(str).str[:4].min())}–{yr}, from HM Land Registry Price Paid data, analysed in SQL with DuckDB.</p>
<p class="note">Like-for-like new-build premium (same district, type and year): {prem}. Hover any chart for values.
Code: <a href="https://github.com/mitrasouvik1111-spec/uk-housing-market-sql">github.com/mitrasouvik1111-spec/uk-housing-market-sql</a></p>
{body}
<p class="note">Contains HM Land Registry data © Crown copyright and database right 2026, licensed under the Open Government Licence v3.0.</p>
</body></html>"""
    (DOCS / "index.html").write_text(html, encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=str(ROOT / "data"))
    ap.add_argument("--years", nargs="+", type=int, default=[2023, 2024, 2025])
    args = ap.parse_args()
    REPORTS.mkdir(exist_ok=True)
    files = download(Path(args.data_dir), args.years)
    con = duckdb.connect()
    r = run_sql(con, files)
    s = {"data_quality": r["data_quality"].iloc[0].to_dict()}
    s.update(charts(r))
    dashboard(r)
    (REPORTS / "summary.json").write_text(json.dumps(s, indent=2, default=str))
    print(json.dumps(s, indent=2, default=str))


if __name__ == "__main__":
    main()
