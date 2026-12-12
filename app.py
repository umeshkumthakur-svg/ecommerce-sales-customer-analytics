import streamlit as st
import pandas as pd
import plotly.express as px

# ------------------------------------------------------------
# Page setup
# ------------------------------------------------------------
st.set_page_config(
    page_title="E-Commerce Analytics Dashboard",
    page_icon="🛒",
    layout="wide"
)

# ------------------------------------------------------------
# Data loading and preprocessing
# ------------------------------------------------------------
@st.cache_data
def load_data():
    data = pd.read_csv("pro1.csv", sep="\t", encoding="ISO-8859-1")
    data = data.drop_duplicates().copy()
    data["Description"] = data["Description"].fillna("Unknown Product")
    data["InvoiceDate"] = pd.to_datetime(data["InvoiceDate"], errors="coerce")
    data["Quantity"] = pd.to_numeric(data["Quantity"], errors="coerce").fillna(0)
    data["UnitPrice"] = pd.to_numeric(data["UnitPrice"], errors="coerce").fillna(0)
    data["Sales"] = data["Quantity"] * data["UnitPrice"]
    data = data.dropna(subset=["InvoiceDate", "Country", "InvoiceNo"])
    return data

df_all = load_data()

# ------------------------------------------------------------
# Sidebar filters
# ------------------------------------------------------------
st.sidebar.title("🛒 E-Commerce Dashboard")
st.sidebar.markdown("---")
st.sidebar.subheader("📊 Dashboard Information")
st.sidebar.info(
    "This dashboard provides insights into sales performance, "
    "products, and customer behavior."
)

st.sidebar.markdown("---")
st.sidebar.subheader("🌍 Country Filter")
country_options = ["All Countries"] + sorted(df_all["Country"].dropna().unique().tolist())
selected_country = st.sidebar.selectbox("Select Country", country_options)

st.sidebar.markdown("---")
st.sidebar.subheader("📅 Date Filter")
min_date = df_all["InvoiceDate"].min().date()
max_date = df_all["InvoiceDate"].max().date()
selected_date_range = st.sidebar.date_input(
    "Select Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

df = df_all.copy()
if isinstance(selected_date_range, (tuple, list)) and len(selected_date_range) == 2:
    start_date, end_date = selected_date_range
    df = df[
        (df["InvoiceDate"].dt.date >= start_date) &
        (df["InvoiceDate"].dt.date <= end_date)
    ]
if selected_country != "All Countries":
    df = df[df["Country"] == selected_country]

st.sidebar.success("Filters Applied Successfully!")

# ------------------------------------------------------------
# Dashboard header
# ------------------------------------------------------------
st.title("🛒 E-Commerce Analytics Dashboard")
st.markdown("### Sales Performance | Customer Insights | Business Intelligence")
st.caption("Analyze revenue, orders, products, and customer behavior.")
st.divider()

# ------------------------------------------------------------
# Dataset overview and KPI metrics
# ------------------------------------------------------------
st.header("📁 Dataset Overview")
overview1, overview2, overview3 = st.columns(3)
overview1.metric("Total Records", f"{len(df):,}")
overview2.metric("Total Columns", f"{len(df.columns):,}")
overview3.metric("Total Sales", f"£{df['Sales'].sum():,.2f}")

# Exclude cancellation invoices for order count
valid_invoice_mask = ~df["InvoiceNo"].astype(str).str.startswith("C")
total_revenue = df["Sales"].sum()
total_orders = df.loc[valid_invoice_mask, "InvoiceNo"].nunique()
total_customers = df["CustomerID"].nunique()
average_order_value = total_revenue / total_orders if total_orders else 0

st.divider()
st.header("📁 Dataset Overview")
kpi1, kpi2, kpi3, kpi4 = st.columns(4)
kpi1.metric("💰 Total Revenue", f"£{total_revenue:,.2f}")
kpi2.metric("🛒 Total Orders", f"{total_orders:,}")
kpi3.metric("👥 Total Customers", f"{total_customers:,}")
kpi4.metric("📈 Average Order Value", f"£{average_order_value:,.2f}")

# ------------------------------------------------------------
# Monthly sales and country revenue: one row, two charts
# ------------------------------------------------------------
st.divider()
chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    st.header("📈 Monthly Sales Trend")
    monthly_data = df.copy()
    monthly_data["Month"] = monthly_data["InvoiceDate"].dt.to_period("M").astype(str)
    monthly_sales = monthly_data.groupby("Month", as_index=False)["Sales"].sum()

    fig_monthly = px.line(
        monthly_sales,
        x="Month",
        y="Sales",
        markers=True,
        title="Monthly Revenue Trend",
        template="plotly_dark",
        labels={"Month": "Month", "Sales": "Revenue (£)"}
    )
    fig_monthly.update_layout(
        title_x=0.5,
        xaxis_title="Month",
        yaxis_title="Revenue (£)",
        hovermode="x unified"
    )
    st.plotly_chart(fig_monthly, width="stretch", key="monthly_sales_chart")

with chart_col2:
    st.header("🌍 Top 10 Countries by Revenue")
    country_sales = (
        df.groupby("Country", as_index=False)["Sales"]
        .sum()
        .sort_values("Sales", ascending=False)
        .head(10)
    )
    fig_country = px.bar(
        country_sales,
        x="Country",
        y="Sales",
        color="Sales",
        title="Top 10 Countries by Revenue",
        template="plotly_dark",
        labels={"Country": "Country", "Sales": "Revenue (£)"},
        color_continuous_scale="Blues"
    )
    fig_country.update_layout(
        title_x=0.5,
        xaxis_title="Country",
        yaxis_title="Revenue (£)",
        showlegend=False
    )
    st.plotly_chart(fig_country, width="stretch", key="country_revenue_chart")

# ------------------------------------------------------------
# Top products by quantity
# ------------------------------------------------------------
st.divider()
st.header("📦 Top 10 Products by Quantity Sold")
quantity_sales = (
    df.groupby("Description", as_index=False)["Quantity"]
    .sum()
    .sort_values("Quantity", ascending=False)
    .head(10)
)
fig_quantity = px.bar(
    quantity_sales,
    x="Quantity",
    y="Description",
    orientation="h",
    title="Top 10 Products by Quantity Sold",
    color="Quantity",
    template="plotly_dark",
    labels={"Quantity": "Units Sold", "Description": "Product"},
    color_continuous_scale="Viridis"
)
fig_quantity.update_layout(
    title_x=0.5,
    xaxis_title="Units Sold",
    yaxis_title="Product",
    yaxis={"categoryorder": "total ascending"},
    showlegend=False
)
st.plotly_chart(fig_quantity, width="stretch", key="quantity_products_chart")

# ------------------------------------------------------------
# Customer purchase frequency
# ------------------------------------------------------------
st.divider()
st.header("👥 Customer Purchase Frequency")
customer_orders = (
    df.loc[
        (~df["InvoiceNo"].astype(str).str.startswith("C")) &
        (df["CustomerID"].notna())
    ]
    .groupby("CustomerID")["InvoiceNo"]
    .nunique()
    .reset_index(name="Total_Orders")
)
fig_frequency = px.histogram(
    customer_orders,
    x="Total_Orders",
    nbins=30,
    title="Customer Purchase Frequency Distribution",
    template="plotly_dark",
    color_discrete_sequence=["#00CC96"],
    labels={"Total_Orders": "Number of Orders", "count": "Number of Customers"}
)
fig_frequency.update_layout(
    title_x=0.5,
    xaxis_title="Number of Orders",
    yaxis_title="Number of Customers",
    bargap=0.15
)
st.plotly_chart(fig_frequency, width="stretch", key="customer_frequency_chart")

# ------------------------------------------------------------
# Top customers by revenue
# ------------------------------------------------------------
st.divider()
st.header("💰 Top 10 Customers by Revenue")
customer_revenue = (
    df.loc[
        (~df["InvoiceNo"].astype(str).str.startswith("C")) &
        (df["CustomerID"].notna()) &
        (df["Quantity"] > 0) &
        (df["UnitPrice"] > 0)
    ]
    .groupby("CustomerID", as_index=False)["Sales"]
    .sum()
    .sort_values("Sales", ascending=False)
    .head(10)
)
customer_revenue["CustomerID"] = customer_revenue["CustomerID"].astype(str)
fig_customer_revenue = px.bar(
    customer_revenue,
    x="CustomerID",
    y="Sales",
    color="Sales",
    title="Top 10 Customers by Revenue",
    template="plotly_dark",
    labels={"CustomerID": "Customer ID", "Sales": "Revenue (£)"},
    color_continuous_scale="Teal"
)
fig_customer_revenue.update_layout(
    title_x=0.5,
    xaxis_title="Customer ID",
    yaxis_title="Revenue (£)",
    showlegend=False
)
st.plotly_chart(fig_customer_revenue, width="stretch", key="top_customers_revenue_chart")

# ------------------------------------------------------------
# RFM customer segmentation
# ------------------------------------------------------------
st.divider()
st.header("🎯 Customer Segmentation (RFM)")
rfm_data = df.loc[
    (~df["InvoiceNo"].astype(str).str.startswith("C")) &
    (df["CustomerID"].notna()) &
    (df["Quantity"] > 0) &
    (df["UnitPrice"] > 0)
].copy()

if not rfm_data.empty:
    reference_date = rfm_data["InvoiceDate"].max() + pd.Timedelta(days=1)
    rfm_dashboard = (
        rfm_data.groupby("CustomerID")
        .agg(
            Recency=("InvoiceDate", lambda dates: (reference_date - dates.max()).days),
            Frequency=("InvoiceNo", "nunique"),
            Monetary=("Sales", "sum")
        )
        .reset_index()
    )

    # rank(method="first") avoids duplicate-edge issues in qcut
    rfm_dashboard["R_Score"] = pd.qcut(
        rfm_dashboard["Recency"].rank(method="first"),
        5, labels=[5, 4, 3, 2, 1]
    ).astype(int)
    rfm_dashboard["F_Score"] = pd.qcut(
        rfm_dashboard["Frequency"].rank(method="first"),
        5, labels=[1, 2, 3, 4, 5]
    ).astype(int)
    rfm_dashboard["M_Score"] = pd.qcut(
        rfm_dashboard["Monetary"].rank(method="first"),
        5, labels=[1, 2, 3, 4, 5]
    ).astype(int)

    rfm_dashboard["RFM_Score"] = (
        rfm_dashboard["R_Score"].astype(str) +
        rfm_dashboard["F_Score"].astype(str) +
        rfm_dashboard["M_Score"].astype(str)
    )

    def assign_segment(score):
        r, f, m = int(score[0]), int(score[1]), int(score[2])
        if score == "555":
            return "Champions"
        if f >= 4 and m >= 4:
            return "Loyal Customers"
        if r <= 2 and f >= 3:
            return "At Risk"
        if r >= 4 and f <= 3:
            return "Potential Loyalists"
        return "Others"

    rfm_dashboard["Customer_Segment"] = rfm_dashboard["RFM_Score"].apply(assign_segment)
    segment_counts = (
        rfm_dashboard["Customer_Segment"]
        .value_counts()
        .rename_axis("Customer_Segment")
        .reset_index(name="Total_Customers")
    )

    rfm_col1, rfm_col2 = st.columns([1, 1])
    with rfm_col1:
        fig_segments = px.pie(
            segment_counts,
            names="Customer_Segment",
            values="Total_Customers",
            title="Customer Segment Distribution",
            template="plotly_dark",
            hole=0.45
        )
        fig_segments.update_traces(textposition="inside", textinfo="percent+label", pull=0.03)
        fig_segments.update_layout(title_x=0.5, legend_title="Customer Segments")
        st.plotly_chart(fig_segments, width="stretch", key="rfm_segments_pie")
    with rfm_col2:
        st.subheader("RFM Segment Summary")
        st.dataframe(segment_counts, width="stretch", hide_index=True)
else:
    st.info("No eligible customer records are available for RFM segmentation in the selected filters.")

# ------------------------------------------------------------
# Explore sales by country
# ------------------------------------------------------------
st.divider()
st.header("🌍 Explore Sales by Country")
country_list = sorted(df["Country"].dropna().unique().tolist())
if country_list:
    chosen_country = st.selectbox("Select a Country", country_list, key="explore_country_select")
    country_filtered_df = df[df["Country"] == chosen_country]
    country_revenue_value = country_filtered_df["Sales"].sum()
    country_orders_value = country_filtered_df.loc[
        ~country_filtered_df["InvoiceNo"].astype(str).str.startswith("C"),
        "InvoiceNo"
    ].nunique()

    country_metric1, country_metric2 = st.columns(2)
    country_metric1.metric("Country Revenue", f"£{country_revenue_value:,.2f}")
    country_metric2.metric("Country Orders", f"{country_orders_value:,}")
    st.subheader("Selected Country Data")
    st.dataframe(country_filtered_df.head(20), width="stretch")
else:
    st.info("No countries found for the selected filters.")

# ------------------------------------------------------------
# Analyze sales by date range (detail section)
# ------------------------------------------------------------
st.divider()
st.header("📅 Analyze Sales by Date Range")
if not df.empty:
    detail_min_date = df["InvoiceDate"].min().date()
    detail_max_date = df["InvoiceDate"].max().date()
    selected_dates = st.date_input(
        "Select Date Range",
        value=(detail_min_date, detail_max_date),
        min_value=detail_min_date,
        max_value=detail_max_date,
        key="detail_date_range"
    )
    if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:
        detail_start, detail_end = selected_dates
        date_filtered_df = df[
            (df["InvoiceDate"].dt.date >= detail_start) &
            (df["InvoiceDate"].dt.date <= detail_end)
        ]
        date_revenue = date_filtered_df["Sales"].sum()
        date_orders = date_filtered_df.loc[
            ~date_filtered_df["InvoiceNo"].astype(str).str.startswith("C"),
            "InvoiceNo"
        ].nunique()

        date_metric1, date_metric2 = st.columns(2)
        date_metric1.metric("Revenue in Selected Period", f"£{date_revenue:,.2f}")
        date_metric2.metric("Orders in Selected Period", f"{date_orders:,}")
        st.subheader("Filtered Data")
        st.dataframe(date_filtered_df.head(20), width="stretch")
else:
    st.info("No records match the current sidebar filters.")

# ------------------------------------------------------------
# Sales by hour of day
# ------------------------------------------------------------
st.divider()
st.header("⏰ Sales by Hour of Day")
df_hourly = df.copy()
df_hourly["Hour"] = df_hourly["InvoiceDate"].dt.hour
hourly_sales = df_hourly.groupby("Hour", as_index=False)["Sales"].sum()

fig_hourly = px.line(
    hourly_sales,
    x="Hour",
    y="Sales",
    markers=True,
    title="Hourly Revenue Trend",
    template="plotly_dark",
    labels={"Hour": "Hour of Day", "Sales": "Revenue (£)"}
)
fig_hourly.update_traces(line=dict(width=3), marker=dict(size=7))
fig_hourly.update_layout(
    title_x=0.5,
    xaxis_title="Hour of Day",
    yaxis_title="Revenue (£)",
    hovermode="x unified"
)
st.plotly_chart(fig_hourly, width="stretch", key="hourly_sales_chart")

st.caption("Dashboard built with Python, Pandas, Streamlit, and Plotly.")


# ------------------------------------------------------------
# Business Insights & Recommendations
# ------------------------------------------------------------
st.divider()
st.header("💡 Business Insights & Recommendations")

st.markdown(
    "Understand business performance through key sales "
    "findings and actionable recommendations."
)

# Calculate key business insights from the filtered dataset
insight_country = (
    df.groupby("Country")["Sales"]
    .sum()
    .sort_values(ascending=False)
)

insight_monthly = (
    df.groupby(df["InvoiceDate"].dt.to_period("M"))["Sales"]
    .sum()
    .sort_values(ascending=False)
)

insight_product = (
    df.groupby("Description")["Sales"]
    .sum()
    .sort_values(ascending=False)
)

insight_customer = (
    df.groupby("CustomerID")["Sales"]
    .sum()
    .sort_values(ascending=False)
)

# Display key insights
if not df.empty:
    insight1, insight2 = st.columns(2)

    insight1.metric(
        "🏆 Highest Revenue Country",
        insight_country.index[0],
        f"£{insight_country.iloc[0]:,.2f}"
    )

    insight2.metric(
        "📅 Highest Sales Month",
        str(insight_monthly.index[0]),
        f"£{insight_monthly.iloc[0]:,.2f}"
    )

    insight3, insight4 = st.columns(2)

    insight3.metric(
        "🛍️ Top Revenue Product",
        str(insight_product.index[0])[:30],
        f"£{insight_product.iloc[0]:,.2f}"
    )

    insight4.metric(
        "👤 Top Revenue Customer",
        str(insight_customer.index[0]),
        f"£{insight_customer.iloc[0]:,.2f}"
    )

# Business recommendations
st.subheader("📌 Business Recommendations")

st.markdown("""
- **Customer Retention:** Focus on retaining high-value customers
  through loyalty programs and personalized offers.

- **Sales Growth:** Analyze high-performing months to understand
  seasonal demand and plan inventory accordingly.

- **Market Expansion:** Study customer demand in high-revenue
  countries and explore opportunities in other markets.

- **Product Strategy:** Identify popular and profitable products
  to improve product availability and sales planning.

- **Customer Engagement:** Re-engage inactive customers with
  suitable offers and targeted marketing campaigns.
""")
