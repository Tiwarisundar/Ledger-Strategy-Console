"""
Ledger — Strategy Console (Track 2 Codelab)
Turn business data into strategic decisions.
Run: streamlit run app.py
Requires: ANTHROPIC_API_KEY environment variable
"""

import os
import json
import io
import pandas as pd
import streamlit as st
from anthropic import Anthropic

st.set_page_config(page_title="Ledger — Strategy Console", page_icon="📊", layout="wide")

# ---------- Setup ----------
api_key = os.environ.get("ANTHROPIC_API_KEY")
with st.sidebar:
    st.markdown("### ⚙️ Setup")
    if not api_key:
        api_key = st.text_input("Anthropic API Key", type="password",
                                 help="Set ANTHROPIC_API_KEY env var, or paste it here for this session.")
    st.markdown("---")
    st.caption("Upload a CSV with columns like date/month, region/category, revenue, cost — column names are auto-detected.")

st.title("📊 Ledger — Strategy Console")
st.caption("Track 2 Codelab · Business data → strategic decisions")

SAMPLE_CSV = """date,region,revenue,cost
2026-01,North,42000,31000
2026-01,South,28000,24000
2026-01,East,51000,33000
2026-01,West,19000,21000
2026-02,North,45000,32000
2026-02,South,26000,25000
2026-02,East,58000,35000
2026-02,West,17000,22000
2026-03,North,49000,33000
2026-03,South,31000,26000
2026-03,East,63000,36000
2026-03,West,15000,23000
2026-04,North,53000,34000
2026-04,South,29000,27000
2026-04,East,69000,38000
2026-04,West,13000,24000
"""

col1, col2 = st.columns([3, 1])
with col1:
    uploaded_file = st.file_uploader("Drop a CSV file", type=["csv"])
with col2:
    st.write("")
    st.write("")
    use_sample = st.button("Use sample dataset", use_container_width=True)

df = None
if uploaded_file is not None:
    df = pd.read_csv(uploaded_file)
elif use_sample:
    df = pd.read_csv(io.StringIO(SAMPLE_CSV))
elif "df" in st.session_state:
    df = st.session_state.df

if df is not None:
    st.session_state.df = df
    df.columns = [c.strip().lower() for c in df.columns]

    def guess_col(candidates):
        for c in df.columns:
            if any(k in c for k in candidates):
                return c
        return None

    date_col = guess_col(["date", "month", "period"])
    cat_col = guess_col(["region", "segment", "category", "product"])
    rev_col = guess_col(["revenue", "sales", "income"])
    cost_col = guess_col(["cost", "expense", "spend"])

    total_revenue = df[rev_col].sum() if rev_col else 0
    total_cost = df[cost_col].sum() if cost_col else 0
    margin = ((total_revenue - total_cost) / total_revenue * 100) if total_revenue else None

    # ---------- KPIs ----------
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Revenue", f"₹{total_revenue/1000:.0f}k")
    k2.metric("Total Cost", f"₹{total_cost/1000:.0f}k")
    k3.metric("Margin", f"{margin:.1f}%" if margin is not None else "n/a")
    k4.metric("Records", len(df))

    st.markdown("---")

    # ---------- Charts ----------
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Revenue over time")
        if date_col and rev_col:
            trend = df.groupby(date_col)[rev_col].sum()
            st.line_chart(trend)
        else:
            st.info("No date/revenue columns detected for this chart.")

    with c2:
        st.subheader("Breakdown by category")
        if cat_col and rev_col:
            breakdown = df.groupby(cat_col)[rev_col].sum()
            st.bar_chart(breakdown)
        else:
            st.info("No category/revenue columns detected for this chart.")

    st.subheader("Raw data preview")
    st.dataframe(df.head(15), use_container_width=True)

    st.markdown("---")
    st.subheader("🧭 AI Strategic Read")

    if not api_key:
        st.warning("Add your Anthropic API key in the sidebar to generate strategic recommendations.")
    else:
        if st.button("Generate strategic insights", type="primary"):
            with st.spinner("Analyzing patterns..."):
                sample_rows = df.head(30).to_dict(orient="records")
                prompt = f"""You are a strategy analyst. Dataset columns: {list(df.columns)}.
Summary: total revenue {total_revenue}, total cost {total_cost}, margin {margin}.
Sample rows (JSON): {json.dumps(sample_rows, default=str)}

Return ONLY a JSON array (no markdown, no preamble) of exactly 3 objects, each with:
- "tag": a short 2-4 word label (e.g. "Cost Risk", "Growth Opportunity", "Underperforming Segment")
- "insight": one specific, data-grounded strategic recommendation in 2-3 sentences, referencing actual patterns from the data."""

                client = Anthropic(api_key=api_key)
                response = client.messages.create(
                    model="claude-sonnet-4-6",
                    max_tokens=1000,
                    messages=[{"role": "user", "content": prompt}],
                )
                text = "".join(block.text for block in response.content if block.type == "text").strip()
                text = text.replace("```json", "").replace("```", "").strip()

                try:
                    recs = json.loads(text)
                    for r in recs:
                        with st.container(border=True):
                            st.markdown(f"**{r['tag']}**")
                            st.write(r["insight"])
                except json.JSONDecodeError:
                    st.error("Could not parse AI response. Raw output:")
                    st.code(text)
else:
    st.info("Upload a CSV or click **Use sample dataset** to get started.")
