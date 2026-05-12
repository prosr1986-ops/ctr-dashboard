import streamlit as st
import pandas as pd
import re
import io
import plotly.express as px

# =====================================================
# PAGE CONFIG
# =====================================================

st.set_page_config(
    page_title="Advanced CTR Simulator",
    layout="wide"
)

st.title("📊 Advanced Campaign CTR Simulator")

# =====================================================
# FILE UPLOAD
# =====================================================

uploaded_file = st.file_uploader(
    "Upload CSV or Excel File",
    type=["csv", "xlsx", "xls"]
)

# =====================================================
# MAIN PROCESS
# =====================================================

if uploaded_file:

    # =================================================
    # LOAD FILE
    # =================================================

    try:

        if uploaded_file.name.endswith(".csv"):
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)

    except Exception as e:

        st.error(f"Error loading file:\n{e}")
        st.stop()

    # =================================================
    # CLEAN COLUMN NAMES
    # =================================================

    df.columns = df.columns.str.strip()

    # =================================================
    # REQUIRED COLUMNS
    # =================================================

    required_cols = [
        "Campaign",
        "Domestic Unique Actions",
        "Domestic Delivered"
    ]

    missing = [
        c for c in required_cols
        if c not in df.columns
    ]

    if missing:

        st.error(f"Missing columns: {missing}")
        st.stop()

    # =================================================
    # PRODUCT EXTRACTION
    # =================================================

    def extract_product(campaign):

        campaign = str(campaign)

        match = re.search(
            r'_([A-Za-z0-9]+)_\d{1,2}[A-Za-z]{3}_\d+$',
            campaign
        )

        if match:
            return match.group(1)

        return "Unknown"

    # =================================================
    # DATE EXTRACTION
    # =================================================

    def extract_date(campaign):

        campaign = str(campaign)

        match = re.search(
            r'(\d{1,2})(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)',
            campaign
        )

        if match:
            return f"{match.group(1)}-{match.group(2)}"

        return "Unknown"

    # =================================================
    # APPLY EXTRACTIONS
    # =================================================

    df["Product"] = df["Campaign"].apply(
        extract_product
    )

    df["Date"] = df["Campaign"].apply(
        extract_date
    )

    # =================================================
    # NUMERIC CLEANUP
    # =================================================

    numeric_cols = [
        "Domestic Unique Actions",
        "Domestic Delivered"
    ]

    for col in numeric_cols:

        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        ).fillna(0)

    # =================================================
    # PRODUCT SUMMARY
    # =================================================

    summary = df.groupby("Product").agg({

        "Domestic Unique Actions": "sum",

        "Domestic Delivered": "sum"

    }).reset_index()

    # =================================================
    # ACTUAL CTR
    # =================================================

    summary["Actual CTR %"] = (

        summary["Domestic Unique Actions"]

        / summary["Domestic Delivered"]

    ) * 100

    summary["Actual CTR %"] = (
        summary["Actual CTR %"]
        .round(3)
    )

    # =================================================
    # DEFAULT DESIRED CTR
    # =================================================

    summary["Desired CTR %"] = (
        summary["Actual CTR %"]
    )

    # =================================================
    # SIDEBAR
    # =================================================

    st.sidebar.header("🎯 Scenario Simulator")

    overall_target_ctr = st.sidebar.number_input(

        "Overall Target CTR %",

        value=float(
            summary["Actual CTR %"].mean()
        ),

        step=0.1
    )

    max_reduction = st.sidebar.slider(

        "Max Delivery Reduction %",

        0,
        80,
        30
    )

    # =================================================
    # EDITABLE TABLE
    # =================================================

    st.subheader("✏ Editable Product Table")

    edited_df = st.data_editor(

        summary,

        use_container_width=True,

        num_rows="dynamic"

    )

    # =================================================
    # CALCULATE REPORTED DELIVERED
    # =================================================

    edited_df["Reported Delivered"] = (

        edited_df["Domestic Unique Actions"] * 100

    ) / edited_df["Desired CTR %"]

    edited_df["Reported Delivered"] = (

        edited_df["Reported Delivered"]

        .round()

        .astype(int)

    )

    # =================================================
    # REDUCTION %
    # =================================================

    edited_df["Reduction %"] = (

        (

            edited_df["Domestic Delivered"]

            - edited_df["Reported Delivered"]

        )

        /

        edited_df["Domestic Delivered"]

    ) * 100

    edited_df["Reduction %"] = (

        edited_df["Reduction %"]

        .round(2)

    )

    # =================================================
    # VALIDATIONS
    # =================================================

    warnings = []

    for idx, row in edited_df.iterrows():

        if row["Desired CTR %"] > 8:

            warnings.append(

                f"⚠ {row['Product']} Desired CTR unusually high"

            )

        if row["Reduction %"] > max_reduction:

            warnings.append(

                f"⚠ {row['Product']} Reduction exceeds limit"

            )

    if warnings:

        st.warning("\n".join(warnings))

    else:

        st.success(
            "All products within realistic range"
        )

    # =================================================
    # KPI METRICS
    # =================================================

    col1, col2, col3, col4 = st.columns(4)

    total_delivered = edited_df[
        "Domestic Delivered"
    ].sum()

    total_clicks = edited_df[
        "Domestic Unique Actions"
    ].sum()

    total_reported = edited_df[
        "Reported Delivered"
    ].sum()

    overall_ctr = (
        total_clicks / total_reported
    ) * 100

    col1.metric(
        "Actual Delivered",
        f"{int(total_delivered):,}"
    )

    col2.metric(
        "Reported Delivered",
        f"{int(total_reported):,}"
    )

    col3.metric(
        "Total Clicks",
        f"{int(total_clicks):,}"
    )

    col4.metric(
        "Overall CTR",
        f"{overall_ctr:.2f}%"
    )

    # =================================================
    # CTR COMPARISON CHART
    # =================================================

    st.subheader("📈 Actual vs Desired CTR")

    chart_df = edited_df[[

        "Product",

        "Actual CTR %",

        "Desired CTR %"

    ]]

    chart_long = chart_df.melt(

        id_vars="Product",

        var_name="Type",

        value_name="CTR"

    )

    fig = px.bar(

        chart_long,

        x="Product",

        y="CTR",

        color="Type",

        barmode="group",

        height=500

    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    # =================================================
    # DELIVERY REDUCTION CHART
    # =================================================

    st.subheader("📉 Delivery Reduction %")

    reduction_fig = px.bar(

        edited_df,

        x="Product",

        y="Reduction %",

        height=400

    )

    st.plotly_chart(
        reduction_fig,
        use_container_width=True
    )

    # =================================================
    # DATEWISE CALCULATION
    # =================================================

    actual_total_delivered = edited_df[
        "Domestic Delivered"
    ].sum()

    reported_total_delivered = edited_df[
        "Reported Delivered"
    ].sum()

    scaling_factor = (
        reported_total_delivered
        / actual_total_delivered
    )

    datewise = df.groupby("Date").agg({

        "Domestic Delivered": "sum",

        "Domestic Unique Actions": "sum"

    }).reset_index()

    # =================================================
    # OVERALL SHARABLE REPORT
    # =================================================

    sharable = pd.DataFrame()

    sharable["Date"] = (
        datewise["Date"]
    )

    sharable["Delivered"] = (

        datewise["Domestic Delivered"]

        * scaling_factor

    ).round().astype(int)

    sharable["Read"] = (

        sharable["Delivered"]

        * 0.35

    ).round().astype(int)

    sharable["Read%"] = (

        (

            sharable["Read"]

            / sharable["Delivered"]

        ) * 100

    ).round(2).astype(str) + "%"

    sharable["Click"] = (

        datewise["Domestic Unique Actions"]

        .astype(int)

    )

    sharable["CTR"] = (

        (

            sharable["Click"]

            / sharable["Delivered"]

        ) * 100

    ).round(2).astype(str) + "%"

    # =================================================
    # DISPLAY OVERALL REPORT
    # =================================================

    st.subheader("📋 Overall Sharable_Report")

    st.dataframe(

        sharable,

        use_container_width=True

    )

    # =================================================
    # COMBINED PRODUCT WISE SHARABLE REPORT
    # =================================================

    st.subheader("📦 Combined Sharable_Report")

    combined_reports = []

    for product in sorted(df["Product"].unique()):

        # =============================================
        # FILTER PRODUCT DATA
        # =============================================

        product_df = df[
            df["Product"] == product
        ]

        # =============================================
        # DATEWISE GROUPING
        # =============================================

        product_datewise = product_df.groupby(
            "Date"
        ).agg({

            "Domestic Delivered": "sum",

            "Domestic Unique Actions": "sum"

        }).reset_index()

        # =============================================
        # PRODUCT TOTALS
        # =============================================

        product_actual_delivered = (
            product_df["Domestic Delivered"].sum()
        )

        product_clicks = (
            product_df["Domestic Unique Actions"].sum()
        )

        # =============================================
        # GET DESIRED CTR
        # =============================================

        desired_ctr = edited_df.loc[

            edited_df["Product"] == product,

            "Desired CTR %"

        ].values[0]

        # =============================================
        # REPORTED DELIVERED
        # =============================================

        reported_delivered_total = (
            product_clicks * 100
        ) / desired_ctr

        # =============================================
        # SCALING FACTOR
        # =============================================

        product_scaling = (
            reported_delivered_total
            / product_actual_delivered
        )

        # =============================================
        # TEMP REPORT
        # =============================================

        temp_report = pd.DataFrame()

        temp_report["Date"] = (
            product_datewise["Date"]
        )

        temp_report["Product"] = product

        # =============================================
        # DELIVERED
        # =============================================

        temp_report["Delivered"] = (

            product_datewise["Domestic Delivered"]

            * product_scaling

        ).round().astype(int)

        # =============================================
        # READ
        # =============================================

        temp_report["Read"] = (

            temp_report["Delivered"]

            * 0.35

        ).round().astype(int)

        # =============================================
        # READ %
        # =============================================

        temp_report["Read%"] = (

            (

                temp_report["Read"]

                / temp_report["Delivered"]

            ) * 100

        ).round(2).astype(str) + "%"

        # =============================================
        # CLICK
        # =============================================

        temp_report["Click"] = (

            product_datewise[
                "Domestic Unique Actions"
            ].astype(int)

        )

        # =============================================
        # CTR
        # =============================================

        temp_report["CTR"] = (

            (

                temp_report["Click"]

                / temp_report["Delivered"]

            ) * 100

        ).round(2).astype(str) + "%"

        # =============================================
        # APPEND
        # =============================================

        combined_reports.append(temp_report)

    # =================================================
    # FINAL COMBINED REPORT
    # =================================================

    final_combined_report = pd.concat(
        combined_reports,
        ignore_index=True
    )

    # =================================================
    # SORTING
    # =================================================

    final_combined_report = final_combined_report.sort_values(
        by=["Date", "Product"]
    )

    # =================================================
    # DISPLAY
    # =================================================

    st.dataframe(

        final_combined_report,

        use_container_width=True

    )

    # =================================================
    # DAILY TREND CHART
    # =================================================

    st.subheader("📊 Overall Daily CTR Trend")

    trend_df = sharable.copy()

    trend_df["CTR Numeric"] = (

        trend_df["CTR"]

        .str.replace("%", "")

        .astype(float)

    )

    trend_fig = px.line(

        trend_df,

        x="Date",

        y="CTR Numeric",

        markers=True,

        title="Daily CTR Trend"

    )

    st.plotly_chart(

        trend_fig,

        use_container_width=True

    )

    # =================================================
    # EXCEL EXPORT
    # =================================================

    output = io.BytesIO()

    with pd.ExcelWriter(

        output,

        engine="xlsxwriter"

    ) as writer:

        # =============================================
        # PRODUCT SUMMARY
        # =============================================

        edited_df.to_excel(

            writer,

            sheet_name="Product Summary",

            index=False

        )

        # =============================================
        # SHARABLE REPORT
        # =============================================

        final_combined_report.to_excel(

            writer,

            sheet_name="Sharable_Report",

            index=False

        )

        workbook = writer.book

        header_format = workbook.add_format({

            'bold': True,

            'bg_color': '#002060',

            'font_color': 'white',

            'align': 'center',

            'border': 1

        })

        # =============================================
        # FORMAT ALL SHEETS
        # =============================================

        for sheet_name in writer.sheets:

            worksheet = writer.sheets[sheet_name]

            if sheet_name == "Product Summary":
                data_df = edited_df

            elif sheet_name == "Sharable_Report":
                data_df = final_combined_report

            for col_num, value in enumerate(
                data_df.columns.values
            ):

                worksheet.write(
                    0,
                    col_num,
                    value,
                    header_format
                )

            for i, col in enumerate(
                data_df.columns
            ):

                column_len = max(

                    data_df[col]
                    .astype(str)
                    .map(len)
                    .max(),

                    len(col)

                ) + 5

                worksheet.set_column(
                    i,
                    i,
                    column_len
                )

            worksheet.freeze_panes(1, 0)

    # =================================================
    # DOWNLOAD BUTTON
    # =================================================

    st.download_button(

        label="📥 Download Formatted Excel Report",

        data=output.getvalue(),

        file_name="Advanced_CTR_Report.xlsx",

        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    )

# =====================================================
# NO FILE
# =====================================================

else:

    st.info(
        "Upload a CSV or Excel file to begin."
    )