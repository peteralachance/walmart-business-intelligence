"""Walmart Business Intelligence analytical presentation layer.

Architecture:
    AWS S3 -> Snowflake Bronze/Silver/Gold -> Python/pandas -> Plotly

Run from the project root after activating the virtual environment:
    source .venv/bin/activate

Required environment variables:
    export WALMART_SNOWFLAKE_USER='your_username'
    export WALMART_SNOWFLAKE_ACCOUNT='your_account_identifier'
    export WALMART_SNOWFLAKE_KEY_PASSPHRASE='your_private_key_passphrase'

Optional environment variables:
    WALMART_SNOWFLAKE_KEY_PATH   default: ~/.snowflake/walmart_dbt_rsa_key.p8
    WALMART_SNOWFLAKE_WAREHOUSE default: WALMART_BI_WH
    WALMART_SNOWFLAKE_DATABASE  default: WALMART_BI_DB
    WALMART_SNOWFLAKE_SCHEMA    default: GOLD
    WALMART_SNOWFLAKE_ROLE      omitted unless explicitly set

Run all reports:
    python analysis/walmart_bi_analysis.py

Run one report:
    python analysis/walmart_bi_analysis.py 6

Run several reports:
    python analysis/walmart_bi_analysis.py 1 4 7

Valid report numbers are 1 through 7. If no report number is supplied, all
reports run. This avoids requiring users to edit the source code simply to
select an analysis.

IMPORTANT:
    Never store Snowflake credentials, private keys, or passphrases directly
    in this source file or commit them to version control.
"""

from pathlib import Path
import argparse
import os

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import snowflake.connector
from cryptography.hazmat.primitives import serialization


# -----------------------------------------------------------------------------
# Runtime configuration
# -----------------------------------------------------------------------------
DEFAULT_REPORTS = tuple(range(1, 8))
SHOW_FIGURES = True
SAVE_HTML = False
SAVE_PNG = False

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FIGURE_DIR = PROJECT_ROOT / "outputs" / "figures"
FIGURE_DIR.mkdir(parents=True, exist_ok=True)


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(
            f"Missing required environment variable: {name}. "
            "See the instructions at the top of this file."
        )
    return value


def get_connection():
    """Create a Snowflake connection using encrypted key-pair authentication."""
    key_path = Path(
        os.path.expanduser(
            os.getenv(
                "WALMART_SNOWFLAKE_KEY_PATH",
                "~/.snowflake/walmart_dbt_rsa_key.p8",
            )
        )
    )

    with key_path.open("rb") as key_file:
        private_key = serialization.load_pem_private_key(
            key_file.read(),
            password=require_env("WALMART_SNOWFLAKE_KEY_PASSPHRASE").encode(),
        )

    private_key_bytes = private_key.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )

    connection_args = {
        "user": require_env("WALMART_SNOWFLAKE_USER"),
        "account": require_env("WALMART_SNOWFLAKE_ACCOUNT"),
        "private_key": private_key_bytes,
        "warehouse": os.getenv("WALMART_SNOWFLAKE_WAREHOUSE", "WALMART_BI_WH"),
        "database": os.getenv("WALMART_SNOWFLAKE_DATABASE", "WALMART_BI_DB"),
        "schema": os.getenv("WALMART_SNOWFLAKE_SCHEMA", "GOLD"),
    }

    role = os.getenv("WALMART_SNOWFLAKE_ROLE")
    if role:
        connection_args["role"] = role

    return snowflake.connector.connect(**connection_args)


def run_query(conn, query: str) -> pd.DataFrame:
    """Execute SQL in Snowflake and return the result as a pandas DataFrame."""
    cursor = conn.cursor()
    try:
        cursor.execute(query)
        return cursor.fetch_pandas_all()
    finally:
        cursor.close()


def present_figure(fig, filename_stem: str, *, width=1600, height=900):
    """Show and optionally export a Plotly figure."""
    if SHOW_FIGURES:
        fig.show()
    if SAVE_HTML:
        fig.write_html(FIGURE_DIR / f"{filename_stem}.html")
    if SAVE_PNG:
        fig.write_image(
            FIGURE_DIR / f"{filename_stem}.png",
            width=width,
            height=height,
            scale=2,
        )


def report_1(conn):
    """Holiday sales performance and store-level holiday uplift."""
    report1_query = """
    WITH store_week_sales AS (
        SELECT
            f.STORE_ID,
            f.DATE_ID,
            d.STORE_DATE,
            d.IS_HOLIDAY,
            SUM(f.STORE_WEEKLY_SALES) AS WEEKLY_STORE_SALES
        FROM GOLD.FACT_SALES f
        JOIN GOLD.DIM_DATE d
            ON f.DATE_ID = d.DATE_ID
        WHERE f.VRSN_END_DATE IS NULL
        GROUP BY f.STORE_ID, f.DATE_ID, d.STORE_DATE, d.IS_HOLIDAY
    )
    SELECT
        STORE_ID,
        IS_HOLIDAY,
        COUNT(*) AS NUMBER_OF_WEEKS,
        AVG(WEEKLY_STORE_SALES) AS AVG_WEEKLY_SALES,
        SUM(WEEKLY_STORE_SALES) AS TOTAL_SALES
    FROM store_week_sales
    GROUP BY STORE_ID, IS_HOLIDAY
    ORDER BY STORE_ID, IS_HOLIDAY
    """
    report1 = run_query(conn, report1_query)
    report1["AVG_WEEKLY_SALES"] = report1["AVG_WEEKLY_SALES"].astype(float)
    report1["TOTAL_SALES"] = report1["TOTAL_SALES"].astype(float)
    report1["HOLIDAY_STATUS"] = report1["IS_HOLIDAY"].map(
        {True: "Holiday Week", False: "Non-Holiday Week"}
    )

    print("\nREPORT 1 — Weekly Sales by Store and Holiday")
    print(report1.head(10))
    print(f"\nRows returned from Snowflake: {len(report1)}")

    fig1a = px.bar(
        report1,
        x="STORE_ID",
        y="AVG_WEEKLY_SALES",
        color="HOLIDAY_STATUS",
        barmode="group",
        title="Average Weekly Sales by Store: Holiday vs. Non-Holiday Weeks",
        labels={
            "STORE_ID": "Store",
            "AVG_WEEKLY_SALES": "Average Weekly Sales ($)",
            "HOLIDAY_STATUS": "Week Type",
        },
        custom_data=["NUMBER_OF_WEEKS", "TOTAL_SALES"],
    )
    fig1a.update_traces(
        hovertemplate=(
            "Store %{x}<br>"
            "Average Weekly Sales: $%{y:,.0f}<br>"
            "Number of Weeks: %{customdata[0]}<br>"
            "Total Sales: $%{customdata[1]:,.0f}<extra></extra>"
        )
    )
    fig1a.update_layout(
        xaxis=dict(tickmode="linear", dtick=1),
        yaxis_tickprefix="$",
        yaxis_tickformat=",",
        legend_title_text="Week Type",
    )
    present_figure(fig1a, "Fig_1A_Holiday_vs_NonHoliday_Weekly_Sales")

    holiday_comparison = (
        report1.pivot(
            index="STORE_ID",
            columns="HOLIDAY_STATUS",
            values="AVG_WEEKLY_SALES",
        )
        .reset_index()
    )
    holiday_comparison["HOLIDAY_UPLIFT_PCT"] = (
        (holiday_comparison["Holiday Week"] - holiday_comparison["Non-Holiday Week"])
        / holiday_comparison["Non-Holiday Week"]
        * 100
    )

    print("\nHoliday Sales Uplift by Store:")
    print(
        holiday_comparison[["STORE_ID", "HOLIDAY_UPLIFT_PCT"]]
        .sort_values("HOLIDAY_UPLIFT_PCT", ascending=False)
        .to_string(index=False)
    )
    print(
        "\nStores with higher holiday-week average sales:",
        (holiday_comparison["HOLIDAY_UPLIFT_PCT"] > 0).sum(),
        "of",
        len(holiday_comparison),
    )
    print(
        "Median holiday uplift:",
        f"{holiday_comparison['HOLIDAY_UPLIFT_PCT'].median():.2f}%",
    )

    holiday_uplift = holiday_comparison.sort_values(
        "HOLIDAY_UPLIFT_PCT", ascending=True
    ).copy()
    holiday_uplift["STORE_LABEL"] = "Store " + holiday_uplift["STORE_ID"].astype(str)

    fig1b = px.bar(
        holiday_uplift,
        x="HOLIDAY_UPLIFT_PCT",
        y="STORE_LABEL",
        orientation="h",
        title="Holiday Sales Uplift by Store",
        labels={
            "HOLIDAY_UPLIFT_PCT": "Holiday Sales Uplift (%)",
            "STORE_LABEL": "Store",
        },
        text="HOLIDAY_UPLIFT_PCT",
    )
    fig1b.update_traces(
        texttemplate="%{text:.1f}%",
        textposition="outside",
        hovertemplate=(
            "%{y}<br>Holiday Sales Uplift: %{x:.2f}%<extra></extra>"
        ),
    )
    fig1b.add_vline(x=0, line_width=1)
    fig1b.update_layout(height=950, xaxis_ticksuffix="%", showlegend=False)
    present_figure(fig1b, "Fig_1B_Holiday_Sales_Uplift_by_Store", height=950)


def report_2(conn):
    """Temperature relationships, holiday control, and temperature bands."""
    report2_query = """
    WITH store_week_sales AS (
        SELECT
            f.STORE_ID,
            f.DATE_ID,
            d.STORE_DATE,
            d.IS_HOLIDAY,
            SUM(f.STORE_WEEKLY_SALES) AS WEEKLY_STORE_SALES,
            AVG(f.STORE_TEMPERATURE) AS TEMPERATURE
        FROM GOLD.FACT_SALES f
        JOIN GOLD.DIM_DATE d
            ON f.DATE_ID = d.DATE_ID
        WHERE f.VRSN_END_DATE IS NULL
        GROUP BY f.STORE_ID, f.DATE_ID, d.STORE_DATE, d.IS_HOLIDAY
    )
    SELECT STORE_ID, STORE_DATE, IS_HOLIDAY, TEMPERATURE, WEEKLY_STORE_SALES
    FROM store_week_sales
    WHERE TEMPERATURE IS NOT NULL
    ORDER BY STORE_ID, STORE_DATE
    """
    report2 = run_query(conn, report2_query)
    report2["TEMPERATURE"] = report2["TEMPERATURE"].astype(float)
    report2["WEEKLY_STORE_SALES"] = report2["WEEKLY_STORE_SALES"].astype(float)

    print("\nREPORT 2 — Temperature and Weekly Sales")
    print(report2.head(10))
    print(f"\nStore-week observations returned from Snowflake: {len(report2)}")

    overall_temp_corr = report2[["TEMPERATURE", "WEEKLY_STORE_SALES"]].corr().iloc[0, 1]
    store_temp_corr = (
        report2.groupby("STORE_ID")
        .apply(
            lambda x: x["TEMPERATURE"].corr(x["WEEKLY_STORE_SALES"]),
            include_groups=False,
        )
        .reset_index(name="TEMP_SALES_CORRELATION")
    )
    print(f"\nOverall correlation between temperature and weekly sales: {overall_temp_corr:.3f}")
    print("\nTemperature/Sales Correlation by Store:")
    print(store_temp_corr.sort_values("TEMP_SALES_CORRELATION").to_string(index=False))
    print(f"\nMedian store-level correlation: {store_temp_corr['TEMP_SALES_CORRELATION'].median():.3f}")

    nonholiday_report2 = report2[report2["IS_HOLIDAY"] == False].copy()  # noqa: E712
    overall_nonholiday_corr = nonholiday_report2[["TEMPERATURE", "WEEKLY_STORE_SALES"]].corr().iloc[0, 1]
    nonholiday_store_corr = (
        nonholiday_report2.groupby("STORE_ID")
        .apply(
            lambda x: x["TEMPERATURE"].corr(x["WEEKLY_STORE_SALES"]),
            include_groups=False,
        )
        .reset_index(name="TEMP_SALES_CORRELATION")
    )
    print(f"\nOverall non-holiday temperature/sales correlation: {overall_nonholiday_corr:.3f}")
    print(f"Median non-holiday store-level correlation: {nonholiday_store_corr['TEMP_SALES_CORRELATION'].median():.3f}")
    print(
        "Stores with negative non-holiday correlation:",
        (nonholiday_store_corr["TEMP_SALES_CORRELATION"] < 0).sum(),
        "of",
        len(nonholiday_store_corr),
    )

    report2["STORE_AVG_WEEKLY_SALES"] = report2.groupby("STORE_ID")["WEEKLY_STORE_SALES"].transform("mean")
    report2["SALES_INDEX"] = report2["WEEKLY_STORE_SALES"] / report2["STORE_AVG_WEEKLY_SALES"] * 100
    temp_bins = [float("-inf"), 30, 40, 50, 60, 70, 80, 90, float("inf")]
    temp_labels = ["<30°F", "30–39°F", "40–49°F", "50–59°F", "60–69°F", "70–79°F", "80–89°F", "90°F+"]
    report2["TEMP_BAND"] = pd.cut(
        report2["TEMPERATURE"], bins=temp_bins, labels=temp_labels, right=False
    )
    temp_band_summary = (
        report2.groupby("TEMP_BAND", observed=True)
        .agg(
            AVG_SALES_INDEX=("SALES_INDEX", "mean"),
            STORE_WEEKS=("SALES_INDEX", "size"),
            STORES=("STORE_ID", "nunique"),
        )
        .reset_index()
    )
    print("\nSales Index by Temperature Band:")
    print(temp_band_summary.to_string(index=False))

    temp_band_summary["BAR_LABEL"] = (
        temp_band_summary["AVG_SALES_INDEX"].map(lambda x: f"Index: {x:.1f}")
        + "<br>"
        + temp_band_summary["STORE_WEEKS"].map(lambda x: f"{x:,} store-weeks")
        + "<br>"
        + temp_band_summary["STORES"].map(lambda x: f"{x} stores")
    )
    fig2a = px.bar(
        temp_band_summary,
        x="TEMP_BAND",
        y="AVG_SALES_INDEX",
        title="Weekly Sales Performance by Temperature Band",
        labels={
            "TEMP_BAND": "Temperature Band",
            "AVG_SALES_INDEX": "Average Weekly Sales Index",
        },
        custom_data=["STORE_WEEKS", "STORES"],
        text="BAR_LABEL",
    )
    fig2a.update_traces(
        texttemplate="%{text}",
        textposition="inside",
        insidetextanchor="middle",
        hovertemplate=(
            "Temperature: %{x}<br>"
            "Average Sales Index: %{y:.1f}<br>"
            "Store-Weeks: %{customdata[0]:,}<br>"
            "Stores Represented: %{customdata[1]}<extra></extra>"
        ),
    )
    fig2a.add_hline(y=100, line_width=1, line_dash="dash")
    fig2a.update_layout(
        yaxis_title="Average Weekly Sales Index (100 = Store Average)",
        xaxis_title="Temperature Band",
        showlegend=False,
        height=750,
    )
    present_figure(fig2a, "Fig_2A_Sales_Index_by_Temperature_Band", height=750)

    # Static-friendly store-level correlation view (non-holiday analysis).
    temp_corr_plot = nonholiday_store_corr.sort_values(
        "TEMP_SALES_CORRELATION", ascending=True
    ).copy()
    temp_corr_plot["STORE_LABEL"] = "Store " + temp_corr_plot["STORE_ID"].astype(str)
    fig2b = px.bar(
        temp_corr_plot,
        x="TEMP_SALES_CORRELATION",
        y="STORE_LABEL",
        orientation="h",
        title="Temperature and Weekly Sales Correlation by Store",
        labels={
            "TEMP_SALES_CORRELATION": "Correlation Coefficient",
            "STORE_LABEL": "Store",
        },
        text="TEMP_SALES_CORRELATION",
    )
    fig2b.update_traces(
        texttemplate="%{text:.2f}",
        textposition="outside",
        hovertemplate="%{y}<br>Temperature/Sales Correlation: %{x:.3f}<extra></extra>",
    )
    fig2b.add_vline(x=0, line_width=1)
    fig2b.update_layout(height=950, showlegend=False)
    present_figure(fig2b, "Fig_2B_Temperature_Sales_Correlation_by_Store", height=950)


def report_3(conn):
    """Monthly fuel-price relationships and store-level correlations."""
    report3_query = """
    WITH store_week_sales AS (
        SELECT
            f.STORE_ID,
            d.STORE_DATE,
            SUM(f.STORE_WEEKLY_SALES) AS WEEKLY_STORE_SALES,
            AVG(f.FUEL_PRICE) AS FUEL_PRICE
        FROM GOLD.FACT_SALES f
        JOIN GOLD.DIM_DATE d
            ON f.DATE_ID = d.DATE_ID
        WHERE f.VRSN_END_DATE IS NULL
          AND f.FUEL_PRICE IS NOT NULL
        GROUP BY f.STORE_ID, d.STORE_DATE
    ),
    monthly_store_sales AS (
        SELECT
            STORE_ID,
            DATE_TRUNC('MONTH', STORE_DATE) AS SALES_MONTH,
            AVG(WEEKLY_STORE_SALES) AS AVG_WEEKLY_SALES,
            AVG(FUEL_PRICE) AS AVG_FUEL_PRICE,
            COUNT(*) AS STORE_WEEKS
        FROM store_week_sales
        GROUP BY STORE_ID, DATE_TRUNC('MONTH', STORE_DATE)
    )
    SELECT STORE_ID, SALES_MONTH, AVG_WEEKLY_SALES, AVG_FUEL_PRICE, STORE_WEEKS
    FROM monthly_store_sales
    ORDER BY SALES_MONTH, STORE_ID
    """
    report3 = run_query(conn, report3_query)
    report3["AVG_WEEKLY_SALES"] = report3["AVG_WEEKLY_SALES"].astype(float)
    report3["AVG_FUEL_PRICE"] = report3["AVG_FUEL_PRICE"].astype(float)

    print("\nREPORT 3 — Monthly Fuel Price and Sales")
    print(report3.head(10))
    print(f"\nMonthly store observations returned from Snowflake: {len(report3)}")

    report3["STORE_AVG_SALES"] = report3.groupby("STORE_ID")["AVG_WEEKLY_SALES"].transform("mean")
    report3["SALES_INDEX"] = report3["AVG_WEEKLY_SALES"] / report3["STORE_AVG_SALES"] * 100
    monthly_fuel_sales = (
        report3.groupby("SALES_MONTH")
        .agg(
            AVG_FUEL_PRICE=("AVG_FUEL_PRICE", "mean"),
            AVG_SALES_INDEX=("SALES_INDEX", "mean"),
            STORES=("STORE_ID", "nunique"),
            STORE_WEEKS=("STORE_WEEKS", "sum"),
        )
        .reset_index()
    )
    print("\nMonthly Fuel Price and Normalized Sales:")
    print(monthly_fuel_sales.to_string(index=False))

    fig3a = make_subplots(specs=[[{"secondary_y": True}]])
    fig3a.add_trace(
        go.Scatter(
            x=monthly_fuel_sales["SALES_MONTH"],
            y=monthly_fuel_sales["AVG_SALES_INDEX"],
            name="Sales Index",
            mode="lines+markers",
            customdata=monthly_fuel_sales[["STORES", "STORE_WEEKS"]],
            hovertemplate=(
                "%{x|%b %Y}<br>Sales Index: %{y:.1f}<br>"
                "Stores: %{customdata[0]}<br>Store-Weeks: %{customdata[1]:,}<extra></extra>"
            ),
        ),
        secondary_y=False,
    )
    fig3a.add_trace(
        go.Scatter(
            x=monthly_fuel_sales["SALES_MONTH"],
            y=monthly_fuel_sales["AVG_FUEL_PRICE"],
            name="Average Fuel Price",
            mode="lines+markers",
            hovertemplate="%{x|%b %Y}<br>Average Fuel Price: $%{y:.2f}<extra></extra>",
        ),
        secondary_y=True,
    )
    fig3a.update_layout(
        title="Monthly Fuel Price and Weekly Sales Performance",
        xaxis_title="Month",
        height=700,
        hovermode="x unified",
    )
    fig3a.update_yaxes(
        title_text="Weekly Sales Index (100 = Store Average)", secondary_y=False
    )
    fig3a.update_yaxes(
        title_text="Average Fuel Price ($)",
        tickprefix="$",
        tickformat=".2f",
        secondary_y=True,
    )
    fig3a.add_hline(y=100, line_width=1, line_dash="dash", secondary_y=False)
    present_figure(fig3a, "Fig_3A_Monthly_Fuel_Price_and_Sales", height=700)

    overall_fuel_corr = monthly_fuel_sales[["AVG_FUEL_PRICE", "AVG_SALES_INDEX"]].corr().iloc[0, 1]
    store_fuel_corr = (
        report3.groupby("STORE_ID")
        .apply(
            lambda x: x["AVG_FUEL_PRICE"].corr(x["SALES_INDEX"]),
            include_groups=False,
        )
        .reset_index(name="FUEL_SALES_CORRELATION")
    )
    print(f"\nOverall monthly fuel-price/sales correlation: {overall_fuel_corr:.3f}")
    print("\nFuel Price/Sales Correlation by Store:")
    print(store_fuel_corr.sort_values("FUEL_SALES_CORRELATION").to_string(index=False))
    print(f"\nMedian store-level fuel-price/sales correlation: {store_fuel_corr['FUEL_SALES_CORRELATION'].median():.3f}")
    print(
        "Stores with negative fuel-price/sales correlation:",
        (store_fuel_corr["FUEL_SALES_CORRELATION"] < 0).sum(),
        "of",
        len(store_fuel_corr),
    )

    store_fuel_corr_plot = store_fuel_corr.sort_values(
        "FUEL_SALES_CORRELATION", ascending=True
    ).copy()
    store_fuel_corr_plot["STORE_LABEL"] = "Store " + store_fuel_corr_plot["STORE_ID"].astype(str)
    fig3b = px.bar(
        store_fuel_corr_plot,
        x="FUEL_SALES_CORRELATION",
        y="STORE_LABEL",
        orientation="h",
        title="Fuel Price and Weekly Sales Correlation by Store",
        labels={
            "FUEL_SALES_CORRELATION": "Correlation Coefficient",
            "STORE_LABEL": "Store",
        },
        text="FUEL_SALES_CORRELATION",
    )
    fig3b.update_traces(
        texttemplate="%{text:.2f}",
        textposition="outside",
        hovertemplate="%{y}<br>Fuel Price/Sales Correlation: %{x:.3f}<extra></extra>",
    )
    fig3b.add_vline(x=0, line_width=1)
    fig3b.update_layout(height=950, showlegend=False, xaxis=dict(range=[-0.90, 0.95]))
    present_figure(fig3b, "Fig_3B_Fuel_Price_Sales_Correlation_by_Store", height=950)


def report_4(conn):
    """Store-associated CPI analysis with within-store YoY change."""
    report4_query = """
    WITH store_week_sales AS (
        SELECT
            f.STORE_ID,
            d.STORE_DATE,
            SUM(f.STORE_WEEKLY_SALES) AS WEEKLY_STORE_SALES,
            AVG(f.CPI) AS CPI
        FROM GOLD.FACT_SALES f
        JOIN GOLD.DIM_DATE d
            ON f.DATE_ID = d.DATE_ID
        WHERE f.VRSN_END_DATE IS NULL
          AND f.CPI IS NOT NULL
        GROUP BY f.STORE_ID, d.STORE_DATE
    ),
    monthly_store_sales AS (
        SELECT
            STORE_ID,
            DATE_TRUNC('MONTH', STORE_DATE) AS SALES_MONTH,
            AVG(WEEKLY_STORE_SALES) AS AVG_WEEKLY_SALES,
            AVG(CPI) AS AVG_CPI,
            COUNT(*) AS STORE_WEEKS
        FROM store_week_sales
        GROUP BY STORE_ID, DATE_TRUNC('MONTH', STORE_DATE)
    )
    SELECT STORE_ID, SALES_MONTH, AVG_WEEKLY_SALES, AVG_CPI, STORE_WEEKS
    FROM monthly_store_sales
    ORDER BY SALES_MONTH, STORE_ID
    """
    report4 = run_query(conn, report4_query)
    report4["AVG_WEEKLY_SALES"] = report4["AVG_WEEKLY_SALES"].astype(float)
    report4["AVG_CPI"] = report4["AVG_CPI"].astype(float)
    report4["STORE_AVG_SALES"] = report4.groupby("STORE_ID")["AVG_WEEKLY_SALES"].transform("mean")
    report4["SALES_INDEX"] = report4["AVG_WEEKLY_SALES"] / report4["STORE_AVG_SALES"] * 100

    monthly_cpi_sales = (
        report4.groupby("SALES_MONTH")
        .agg(
            AVG_CPI=("AVG_CPI", "mean"),
            AVG_SALES_INDEX=("SALES_INDEX", "mean"),
            STORES=("STORE_ID", "nunique"),
            STORE_WEEKS=("STORE_WEEKS", "sum"),
        )
        .reset_index()
    )
    overall_cpi_corr = monthly_cpi_sales[["AVG_CPI", "AVG_SALES_INDEX"]].corr().iloc[0, 1]
    store_cpi_corr = (
        report4.groupby("STORE_ID")
        .apply(lambda x: x["AVG_CPI"].corr(x["SALES_INDEX"]), include_groups=False)
        .reset_index(name="CPI_SALES_CORRELATION")
    )
    print("\nREPORT 4 — Monthly CPI and Sales")
    print(report4.head(10))
    print(f"\nMonthly store observations returned from Snowflake: {len(report4)}")
    print(f"\nOverall monthly CPI/sales correlation: {overall_cpi_corr:.3f}")
    print(f"Median store-level CPI/sales correlation: {store_cpi_corr['CPI_SALES_CORRELATION'].median():.3f}")

    report4 = report4.sort_values(["STORE_ID", "SALES_MONTH"]).copy()
    report4["CPI_PRIOR_YEAR"] = report4.groupby("STORE_ID")["AVG_CPI"].shift(12)
    report4["CPI_YOY_PCT"] = (report4["AVG_CPI"] / report4["CPI_PRIOR_YEAR"] - 1) * 100
    cpi_yoy = report4.dropna(subset=["CPI_YOY_PCT"]).copy()
    overall_cpi_yoy_corr = cpi_yoy[["CPI_YOY_PCT", "SALES_INDEX"]].corr().iloc[0, 1]
    store_cpi_yoy_corr = (
        cpi_yoy.groupby("STORE_ID")
        .apply(lambda x: x["CPI_YOY_PCT"].corr(x["SALES_INDEX"]), include_groups=False)
        .reset_index(name="CPI_YOY_SALES_CORRELATION")
    )
    print(f"\nOverall CPI YoY-change/sales correlation: {overall_cpi_yoy_corr:.3f}")
    print(f"Median store-level CPI YoY-change/sales correlation: {store_cpi_yoy_corr['CPI_YOY_SALES_CORRELATION'].median():.3f}")
    print(
        "Stores with negative CPI YoY-change/sales correlation:",
        (store_cpi_yoy_corr["CPI_YOY_SALES_CORRELATION"] < 0).sum(),
        "of",
        len(store_cpi_yoy_corr),
    )

    store_cpi_yoy_plot = store_cpi_yoy_corr.sort_values(
        "CPI_YOY_SALES_CORRELATION", ascending=True
    ).copy()
    store_cpi_yoy_plot["STORE_LABEL"] = "Store " + store_cpi_yoy_plot["STORE_ID"].astype(str)
    fig4 = px.bar(
        store_cpi_yoy_plot,
        x="CPI_YOY_SALES_CORRELATION",
        y="STORE_LABEL",
        orientation="h",
        title="CPI Change and Weekly Sales Correlation by Store",
        labels={
            "CPI_YOY_SALES_CORRELATION": "Correlation Coefficient",
            "STORE_LABEL": "Store",
        },
        text="CPI_YOY_SALES_CORRELATION",
    )
    fig4.update_traces(
        texttemplate="%{text:.2f}",
        textposition="outside",
        hovertemplate="%{y}<br>CPI YoY Change/Sales Correlation: %{x:.3f}<extra></extra>",
    )
    fig4.add_vline(x=0, line_width=1)
    fig4.update_layout(height=950, showlegend=False, xaxis=dict(range=[-0.90, 0.65]))
    present_figure(fig4, "Fig_4_CPI_YoY_Change_Sales_Correlation_by_Store", height=950)


def report_5(conn):
    """Store-associated unemployment level and YoY percentage-point change."""
    report5_query = """
    WITH store_week_sales AS (
        SELECT
            f.STORE_ID,
            d.STORE_DATE,
            SUM(f.STORE_WEEKLY_SALES) AS WEEKLY_STORE_SALES,
            AVG(f.UNEMPLOYMENT) AS UNEMPLOYMENT
        FROM GOLD.FACT_SALES f
        JOIN GOLD.DIM_DATE d
            ON f.DATE_ID = d.DATE_ID
        WHERE f.VRSN_END_DATE IS NULL
          AND f.UNEMPLOYMENT IS NOT NULL
        GROUP BY f.STORE_ID, d.STORE_DATE
    ),
    monthly_store_sales AS (
        SELECT
            STORE_ID,
            DATE_TRUNC('MONTH', STORE_DATE) AS SALES_MONTH,
            AVG(WEEKLY_STORE_SALES) AS AVG_WEEKLY_SALES,
            AVG(UNEMPLOYMENT) AS AVG_UNEMPLOYMENT,
            COUNT(*) AS STORE_WEEKS
        FROM store_week_sales
        GROUP BY STORE_ID, DATE_TRUNC('MONTH', STORE_DATE)
    )
    SELECT STORE_ID, SALES_MONTH, AVG_WEEKLY_SALES, AVG_UNEMPLOYMENT, STORE_WEEKS
    FROM monthly_store_sales
    ORDER BY SALES_MONTH, STORE_ID
    """
    report5 = run_query(conn, report5_query)
    report5["AVG_WEEKLY_SALES"] = report5["AVG_WEEKLY_SALES"].astype(float)
    report5["AVG_UNEMPLOYMENT"] = report5["AVG_UNEMPLOYMENT"].astype(float)
    report5["STORE_AVG_SALES"] = report5.groupby("STORE_ID")["AVG_WEEKLY_SALES"].transform("mean")
    report5["SALES_INDEX"] = report5["AVG_WEEKLY_SALES"] / report5["STORE_AVG_SALES"] * 100

    print("\nREPORT 5 — Monthly Unemployment and Sales")
    print(report5.head(10))
    print(f"\nMonthly store observations returned from Snowflake: {len(report5)}")
    print("\nUnemployment Measure — Overall Range:")
    print(f"Minimum: {report5['AVG_UNEMPLOYMENT'].min():.3f}")
    print(f"Maximum: {report5['AVG_UNEMPLOYMENT'].max():.3f}")
    print(f"Average: {report5['AVG_UNEMPLOYMENT'].mean():.3f}")

    overall_unemp_corr = report5[["AVG_UNEMPLOYMENT", "SALES_INDEX"]].corr().iloc[0, 1]
    store_unemp_corr = (
        report5.groupby("STORE_ID")
        .apply(lambda x: x["AVG_UNEMPLOYMENT"].corr(x["SALES_INDEX"]), include_groups=False)
        .reset_index(name="UNEMP_SALES_CORRELATION")
    )
    print(f"\nOverall unemployment-level/sales correlation: {overall_unemp_corr:.3f}")
    print(f"Median store-level unemployment/sales correlation: {store_unemp_corr['UNEMP_SALES_CORRELATION'].median():.3f}")

    report5 = report5.sort_values(["STORE_ID", "SALES_MONTH"]).copy()
    report5["UNEMP_PRIOR_YEAR"] = report5.groupby("STORE_ID")["AVG_UNEMPLOYMENT"].shift(12)
    report5["UNEMP_YOY_POINT_CHANGE"] = report5["AVG_UNEMPLOYMENT"] - report5["UNEMP_PRIOR_YEAR"]
    unemp_yoy_points = report5.dropna(subset=["UNEMP_YOY_POINT_CHANGE"]).copy()
    overall_unemp_point_corr = unemp_yoy_points[["UNEMP_YOY_POINT_CHANGE", "SALES_INDEX"]].corr().iloc[0, 1]
    store_unemp_point_corr = (
        unemp_yoy_points.groupby("STORE_ID")
        .apply(
            lambda x: x["UNEMP_YOY_POINT_CHANGE"].corr(x["SALES_INDEX"]),
            include_groups=False,
        )
        .reset_index(name="UNEMP_POINT_SALES_CORRELATION")
    )
    print(f"\nOverall unemployment YoY percentage-point-change/sales correlation: {overall_unemp_point_corr:.3f}")
    print(f"Median store-level percentage-point-change/sales correlation: {store_unemp_point_corr['UNEMP_POINT_SALES_CORRELATION'].median():.3f}")
    print(
        "Stores with negative percentage-point-change/sales correlation:",
        (store_unemp_point_corr["UNEMP_POINT_SALES_CORRELATION"] < 0).sum(),
        "of",
        len(store_unemp_point_corr),
    )

    store_unemp_point_plot = store_unemp_point_corr.sort_values(
        "UNEMP_POINT_SALES_CORRELATION", ascending=True
    ).copy()
    store_unemp_point_plot["STORE_LABEL"] = "Store " + store_unemp_point_plot["STORE_ID"].astype(str)
    fig5 = px.bar(
        store_unemp_point_plot,
        x="UNEMP_POINT_SALES_CORRELATION",
        y="STORE_LABEL",
        orientation="h",
        title="Unemployment Percentage-Point Change and Weekly Sales Correlation by Store",
        labels={
            "UNEMP_POINT_SALES_CORRELATION": "Correlation Coefficient",
            "STORE_LABEL": "Store",
        },
        text="UNEMP_POINT_SALES_CORRELATION",
    )
    fig5.update_traces(
        texttemplate="%{text:.2f}",
        textposition="outside",
        hovertemplate=(
            "%{y}<br>YoY Unemployment Percentage-Point Change/Sales Correlation: "
            "%{x:.3f}<extra></extra>"
        ),
    )
    fig5.add_vline(x=0, line_width=1)
    fig5.update_layout(height=950, showlegend=False, xaxis=dict(range=[-1.0, 1.0]))
    present_figure(fig5, "Fig_5_Unemployment_YoY_Point_Change_Sales_Correlation_by_Store", height=950)


def report_6(conn):
    """Validated store-week aggregation, scale, and sales productivity."""
    report6_query = """
    WITH store_week AS (
        SELECT
            STORE_ID,
            DATE_ID,
            MAX(STORE_SIZE) AS STORE_SIZE,
            SUM(STORE_WEEKLY_SALES) AS WEEKLY_STORE_SALES
        FROM GOLD.FACT_SALES
        WHERE VRSN_END_DATE IS NULL
        GROUP BY STORE_ID, DATE_ID
    ),
    store_type AS (
        SELECT STORE_ID, MAX(STORE_TYPE) AS STORE_TYPE
        FROM GOLD.DIM_STORE
        GROUP BY STORE_ID
    )
    SELECT
        sw.STORE_ID,
        st.STORE_TYPE,
        MAX(sw.STORE_SIZE) AS STORE_SIZE,
        COUNT(*) AS NUMBER_OF_WEEKS,
        AVG(sw.WEEKLY_STORE_SALES) AS AVG_WEEKLY_SALES,
        SUM(sw.WEEKLY_STORE_SALES) AS TOTAL_SALES,
        AVG(sw.WEEKLY_STORE_SALES) / MAX(sw.STORE_SIZE) AS WEEKLY_SALES_PER_SQ_FT
    FROM store_week sw
    LEFT JOIN store_type st ON sw.STORE_ID = st.STORE_ID
    GROUP BY sw.STORE_ID, st.STORE_TYPE
    ORDER BY sw.STORE_ID
    """
    report6 = run_query(conn, report6_query)
    for col in ["STORE_SIZE", "AVG_WEEKLY_SALES", "TOTAL_SALES", "WEEKLY_SALES_PER_SQ_FT"]:
        report6[col] = report6[col].astype(float)

    print("\nREPORT 6 — Store Size and Sales Productivity — VALIDATED")
    print(report6.to_string(index=False))
    print(f"\nStores returned from Snowflake: {len(report6)}")

    size_sales_corr = report6["STORE_SIZE"].corr(report6["AVG_WEEKLY_SALES"])
    size_productivity_corr = report6["STORE_SIZE"].corr(report6["WEEKLY_SALES_PER_SQ_FT"])
    print(f"\nCorrelation — Store Size vs. Average Weekly Sales: {size_sales_corr:.3f}")
    print(f"Correlation — Store Size vs. Weekly Sales per Sq. Ft.: {size_productivity_corr:.3f}")

    top10 = report6.sort_values("WEEKLY_SALES_PER_SQ_FT", ascending=False).head(10)
    bottom10 = report6.sort_values("WEEKLY_SALES_PER_SQ_FT", ascending=True).head(10)
    columns = ["STORE_ID", "STORE_TYPE", "STORE_SIZE", "AVG_WEEKLY_SALES", "WEEKLY_SALES_PER_SQ_FT"]
    print("\nTop 10 Stores — Weekly Sales per Square Foot:")
    print(top10[columns].to_string(index=False))
    print("\nBottom 10 Stores — Weekly Sales per Square Foot:")
    print(bottom10[columns].to_string(index=False))

    fig6a = px.scatter(
        report6,
        x="STORE_SIZE",
        y="AVG_WEEKLY_SALES",
        color="STORE_TYPE",
        hover_data={
            "STORE_ID": True,
            "STORE_TYPE": True,
            "STORE_SIZE": ":,.0f",
            "AVG_WEEKLY_SALES": ":$,.0f",
            "WEEKLY_SALES_PER_SQ_FT": ":$.2f",
        },
        trendline="ols",
        trendline_scope="overall",
        labels={
            "STORE_SIZE": "Store Size (Square Feet)",
            "AVG_WEEKLY_SALES": "Average Weekly Sales",
            "STORE_TYPE": "Store Type",
            "WEEKLY_SALES_PER_SQ_FT": "Weekly Sales per Sq. Ft.",
        },
        title="Store Size vs. Average Weekly Sales",
    )
    fig6a.update_yaxes(tickprefix="$", tickformat=",.0f")
    fig6a.update_layout(template="plotly_white", legend_title_text="Store Type")
    present_figure(fig6a, "Fig_6A_Store_Size_vs_Average_Weekly_Sales")

    report6_plot = report6.copy()
    report6_plot["STORE_TYPE"] = pd.Categorical(
        report6_plot["STORE_TYPE"], categories=["A", "B", "C"], ordered=True
    )
    report6_plot = report6_plot.sort_values(
        ["STORE_TYPE", "WEEKLY_SALES_PER_SQ_FT"], ascending=[True, False]
    )
    report6_plot["STORE_LABEL"] = "Store " + report6_plot["STORE_ID"].astype(str)
    fig6b = px.bar(
        report6_plot,
        x="STORE_LABEL",
        y="WEEKLY_SALES_PER_SQ_FT",
        color="STORE_TYPE",
        hover_data={
            "STORE_ID": False,
            "STORE_TYPE": True,
            "STORE_SIZE": ":,.0f",
            "AVG_WEEKLY_SALES": ":$,.0f",
            "WEEKLY_SALES_PER_SQ_FT": ":$.2f",
        },
        category_orders={"STORE_TYPE": ["A", "B", "C"]},
        labels={
            "STORE_LABEL": "Store",
            "WEEKLY_SALES_PER_SQ_FT": "Average Weekly Sales per Sq. Ft.",
            "STORE_TYPE": "Store Type",
            "STORE_SIZE": "Store Size",
            "AVG_WEEKLY_SALES": "Average Weekly Sales",
        },
        title="Average Weekly Sales per Square Foot by Store",
    )
    fig6b.update_layout(
        template="plotly_white", xaxis_tickangle=-45, legend_title_text="Store Type"
    )
    fig6b.update_yaxes(tickprefix="$", tickformat=".2f")
    present_figure(fig6b, "Fig_6B_Weekly_Sales_per_Square_Foot_by_Store")

    fig6ab = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=(
            "Store Size vs. Average Weekly Sales",
            "Average Weekly Sales per Square Foot",
        ),
        horizontal_spacing=0.10,
    )
    store_type_colors = {"A": "#636EFA", "B": "#EF553B", "C": "#00CC96"}
    for store_type in ["A", "B", "C"]:
        subset = report6[report6["STORE_TYPE"] == store_type]
        fig6ab.add_trace(
            go.Scatter(
                x=subset["STORE_SIZE"],
                y=subset["AVG_WEEKLY_SALES"],
                mode="markers",
                name=f"Type {store_type}",
                legendgroup=store_type,
                marker=dict(color=store_type_colors[store_type], size=8),
                customdata=subset[["STORE_ID", "STORE_TYPE", "WEEKLY_SALES_PER_SQ_FT"]],
                hovertemplate=(
                    "<b>Store %{customdata[0]}</b><br>"
                    "Store Type: %{customdata[1]}<br>"
                    "Store Size: %{x:,.0f} sq. ft.<br>"
                    "Average Weekly Sales: $%{y:,.0f}<br>"
                    "Sales per Sq. Ft.: $%{customdata[2]:.2f}<extra></extra>"
                ),
            ),
            row=1,
            col=1,
        )

    x = report6["STORE_SIZE"].astype(float)
    y = report6["AVG_WEEKLY_SALES"].astype(float)
    slope, intercept = np.polyfit(x, y, 1)
    x_line = np.linspace(x.min(), x.max(), 100)
    y_line = slope * x_line + intercept
    fig6ab.add_trace(
        go.Scatter(
            x=x_line,
            y=y_line,
            mode="lines",
            name="Overall Trendline",
            line=dict(color="#AB63FA", width=2),
            hoverinfo="skip",
        ),
        row=1,
        col=1,
    )

    report6_bar = report6.copy()
    report6_bar["STORE_TYPE"] = pd.Categorical(
        report6_bar["STORE_TYPE"], categories=["A", "B", "C"], ordered=True
    )
    report6_bar = report6_bar.sort_values(
        ["STORE_TYPE", "WEEKLY_SALES_PER_SQ_FT"], ascending=[True, False]
    )
    for store_type in ["A", "B", "C"]:
        subset = report6_bar[report6_bar["STORE_TYPE"] == store_type]
        fig6ab.add_trace(
            go.Bar(
                x=subset["STORE_ID"].astype(str),
                y=subset["WEEKLY_SALES_PER_SQ_FT"],
                name=f"Type {store_type}",
                legendgroup=store_type,
                showlegend=False,
                marker_color=store_type_colors[store_type],
                customdata=subset[["STORE_TYPE", "STORE_SIZE", "AVG_WEEKLY_SALES"]],
                hovertemplate=(
                    "<b>Store %{x}</b><br>"
                    "Store Type: %{customdata[0]}<br>"
                    "Store Size: %{customdata[1]:,.0f} sq. ft.<br>"
                    "Average Weekly Sales: $%{customdata[2]:,.0f}<br>"
                    "Sales per Sq. Ft.: $%{y:.2f}<extra></extra>"
                ),
            ),
            row=1,
            col=2,
        )

    fig6ab.update_layout(
        title=dict(text="Store Scale and Sales Productivity", x=0.5, xanchor="center"),
        height=700,
        width=1800,
        legend_title_text="Store Type",
        bargap=0.15,
    )
    fig6ab.update_xaxes(title_text="Store Size (Square Feet)", tickformat=",", row=1, col=1)
    fig6ab.update_yaxes(title_text="Average Weekly Sales ($)", tickprefix="$", tickformat=",", row=1, col=1)
    fig6ab.update_xaxes(title_text="Store", tickangle=-45, row=1, col=2)
    fig6ab.update_yaxes(title_text="Average Weekly Sales per Sq. Ft. ($)", tickprefix="$", tickformat=".2f", row=1, col=2)
    present_figure(
        fig6ab,
        "Fig_6AB_Store_Scale_and_Sales_Productivity",
        width=1800,
        height=700,
    )


def report_7(conn):
    """Department sales contribution and cross-store consistency."""
    report7_query = """
    WITH dept_store_sales AS (
        SELECT
            f.DEPT_ID,
            f.STORE_ID,
            COUNT(DISTINCT d.STORE_DATE) AS NUMBER_OF_WEEKS,
            SUM(f.STORE_WEEKLY_SALES) AS TOTAL_SALES,
            AVG(f.STORE_WEEKLY_SALES) AS AVG_WEEKLY_SALES
        FROM GOLD.FACT_SALES f
        JOIN GOLD.DIM_DATE d ON f.DATE_ID = d.DATE_ID
        WHERE f.VRSN_END_DATE IS NULL
        GROUP BY f.DEPT_ID, f.STORE_ID
    )
    SELECT DEPT_ID, STORE_ID, NUMBER_OF_WEEKS, TOTAL_SALES, AVG_WEEKLY_SALES
    FROM dept_store_sales
    ORDER BY DEPT_ID, STORE_ID
    """
    report7 = run_query(conn, report7_query)
    report7["TOTAL_SALES"] = report7["TOTAL_SALES"].astype(float)
    report7["AVG_WEEKLY_SALES"] = report7["AVG_WEEKLY_SALES"].astype(float)

    print("\nREPORT 7 — Department Sales Performance and Consistency")
    print(report7.head(20).to_string(index=False))
    print(f"\nDepartment-store observations returned from Snowflake: {len(report7)}")
    print(f"Unique departments: {report7['DEPT_ID'].nunique()}")
    print(f"Unique stores: {report7['STORE_ID'].nunique()}")

    dept_summary = (
        report7.groupby("DEPT_ID")
        .agg(
            STORES=("STORE_ID", "nunique"),
            TOTAL_SALES=("TOTAL_SALES", "sum"),
            AVG_STORE_WEEKLY_SALES=("AVG_WEEKLY_SALES", "mean"),
            STD_STORE_WEEKLY_SALES=("AVG_WEEKLY_SALES", "std"),
        )
        .reset_index()
    )
    dept_summary["SALES_CV"] = dept_summary["STD_STORE_WEEKLY_SALES"] / dept_summary["AVG_STORE_WEEKLY_SALES"]
    dept_summary["SALES_SHARE_PCT"] = dept_summary["TOTAL_SALES"] / dept_summary["TOTAL_SALES"].sum() * 100
    dept_summary = dept_summary.sort_values("TOTAL_SALES", ascending=False)

    summary_columns = [
        "DEPT_ID",
        "STORES",
        "TOTAL_SALES",
        "SALES_SHARE_PCT",
        "AVG_STORE_WEEKLY_SALES",
        "SALES_CV",
    ]
    print("\nDepartment Performance Summary:")
    print(dept_summary[summary_columns].to_string(index=False))
    print("\nTop 15 Departments by Total Sales:")
    print(dept_summary[summary_columns].head(15).to_string(index=False))

    dept_chainwide = dept_summary[dept_summary["STORES"] >= 40].copy()
    fig7 = px.scatter(
        dept_chainwide,
        x="SALES_SHARE_PCT",
        y="SALES_CV",
        size="AVG_STORE_WEEKLY_SALES",
        text="DEPT_ID",
        title="Department Sales Contribution and Performance Consistency",
        labels={
            "SALES_SHARE_PCT": "Share of Total Sales (%)",
            "SALES_CV": "Store-to-Store Sales Variability (CV)",
            "AVG_STORE_WEEKLY_SALES": "Avg. Weekly Sales",
            "STORES": "Stores",
        },
        hover_data={
            "DEPT_ID": True,
            "STORES": True,
            "TOTAL_SALES": ":$,.0f",
            "SALES_SHARE_PCT": ":.2f",
            "AVG_STORE_WEEKLY_SALES": ":$,.0f",
            "SALES_CV": ":.2f",
        },
        size_max=45,
    )
    fig7.update_traces(textposition="top center")
    fig7.update_layout(height=800, xaxis_ticksuffix="%", showlegend=False)
    present_figure(
        fig7,
        "Fig_7_Department_Sales_Contribution_and_Consistency",
        height=800,
    )


def parse_report_selection():
    """Return the report numbers requested on the command line."""
    parser = argparse.ArgumentParser(
        description=(
            "Run Walmart BI analytical reports. With no report numbers, "
            "all reports (1-7) execute."
        )
    )
    parser.add_argument(
        "reports",
        nargs="*",
        type=int,
        metavar="REPORT",
        help="report number(s) to run; valid values are 1 through 7",
    )
    args = parser.parse_args()

    selected = tuple(args.reports) if args.reports else DEFAULT_REPORTS
    invalid = sorted(set(selected) - set(DEFAULT_REPORTS))
    if invalid:
        parser.error(
            "invalid report number(s): "
            + ", ".join(map(str, invalid))
            + "; valid report numbers are 1 through 7"
        )

    # Remove duplicates while preserving the user's requested order.
    return tuple(dict.fromkeys(selected))


def main():
    selected_reports = parse_report_selection()

    report_functions = {
        1: report_1,
        2: report_2,
        3: report_3,
        4: report_4,
        5: report_5,
        6: report_6,
        7: report_7,
    }

    print(
        "Running report" + ("s" if len(selected_reports) != 1 else "")
        + ": "
        + ", ".join(map(str, selected_reports))
    )

    conn = get_connection()
    try:
        for report_number in selected_reports:
            report_functions[report_number](conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
