"""OLDCC Defense Spending by State, Fiscal Year 2024."""
from ..core import cache, util, xlsx

META = {
    "id": "oldcc_spending", "order": 62,
    "title": "Defense Spending by State, Fiscal Year 2024 (online data workbook)",
    "publisher": "DoD Office of Local Defense Community Cooperation (OLDCC)", "year": 2024,
    "use": "军事顾问：分州国防合同、工资、总支出、占州 GDP 比例",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://oldcc.gov/defense-spending-state-fiscal-year-2024",
}
URL = "https://oldcc.gov/sites/default/files/2025-11/oldcc_spending_by_state_fy2024_online_data_final_abridged_nov2025.xlsx"


def fetch():
    cache.download(META["id"], URL, "oldcc_spending_by_state_fy2024.xlsx", validate=cache.not_html)


def process():
    p = cache.source_dir(META["id"]) / "oldcc_spending_by_state_fy2024.xlsx"
    recs = xlsx.records(xlsx.read_rows(p, "15.All Stats, FY2024"), must_have=("State", "Contract Spending"))
    out = {}
    for r in recs:
        st = r.get("State")
        if not isinstance(st, str) or not st.strip() or st.strip().lower().startswith(("total", "note", "source")):
            continue
        out[st.strip()] = {
            "contracts": util.num(r.get("Contract Spending")), "grants": util.num(r.get("Grant Spending")),
            "payroll": util.num(r.get("Ttl. Payroll")), "total": util.num(r.get("Spending in State")),
            "pct_gdp": util.num(r.get("Pct. of State GDP")), "per_resident": util.num(r.get("Spending per Resident")),
            "personnel": util.num(r.get("Ttl. Personnel")),
        }
    util.write_json(util.interim(META["id"]), {"fiscal_year": 2024, "states": out})
