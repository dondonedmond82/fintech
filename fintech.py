import panel as pn
import pandas as pd
import hvplot.pandas
import warnings
import numpy as np

warnings.filterwarnings("ignore")
pn.extension('bokeh', 'echarts')

# =================== Load Data ===================
df_fintech = pd.read_csv("./data/AFRM.csv")

# Convert Date column safely
if "Date" in df_fintech.columns:
    df_fintech["Date"] = pd.to_datetime(df_fintech["Date"], errors='coerce')  # invalid parsing becomes NaT

# =================== Widgets ===================
chart_selector = pn.widgets.Select(
    name="Choose Visualization",
    options=["Line", "Area", "Bar", "Scatter", "Histogram", "Heatmap", "Boxplot"],
    value="Line",
    sizing_mode="stretch_width"
)

y_selector = pn.widgets.Select(
    name="Y-axis (Numeric Column)",
    options=[c for c in df_fintech.columns if pd.api.types.is_numeric_dtype(df_fintech[c])],
    value=[c for c in df_fintech.columns if pd.api.types.is_numeric_dtype(df_fintech[c])][0],
    sizing_mode="stretch_width"
)

x_selector = pn.widgets.Select(
    name="X-axis",
    options=list(df_fintech.columns),
    value="Date" if "Date" in df_fintech.columns else df_fintech.columns[0],
    sizing_mode="stretch_width"
)

# Date slider if date column exists
if "Date" in df_fintech.columns:
    date_slider = pn.widgets.DateRangeSlider(
        name="Date Range",
        start=df_fintech["Date"].min(),
        end=df_fintech["Date"].max(),
        value=(df_fintech["Date"].min(), df_fintech["Date"].max()),
        sizing_mode="stretch_width"
    )
else:
    date_slider = None

# =================== KPI Panel ===================
def create_kpis(df):
    numeric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    kpi_values = {col: df[col].sum() for col in numeric_cols[:3]}  # Take first 3 numeric columns for demo

    kpi_panes = []
    for col, val in kpi_values.items():
        kpi = pn.Card(
            pn.pane.Markdown(f"### {val:,.2f}\n**{col}**", style={"text-align": "center"}),
            width=200, height=100, background="lightgray"
        )
        kpi_panes.append(kpi)
    return pn.Row(*kpi_panes, sizing_mode="stretch_width")

# =================== Plot Function ===================
def get_plot(chart_type, x_col, y_col, date_range=None):
    df_filtered = df_fintech.copy()

    # Filter by date range if applicable
    if "Date" in df_filtered.columns and date_range:
        start, end = date_range
        df_filtered = df_filtered[(df_filtered["Date"] >= start) & (df_filtered["Date"] <= end)]

    if df_filtered.empty:
        return pn.pane.Markdown("⚠️ No data available in the selected range")

    plot_height = 480  # Height for full-page visibility

    # Regular charts
    if chart_type == "Line":
        return df_filtered.hvplot.line(x=x_col, y=y_col, height=plot_height, responsive=True,
                                       line_width=2, color="navy", title=f"Line Chart of {y_col}")

    if chart_type == "Area":
        return df_filtered.hvplot.area(x=x_col, y=y_col, height=plot_height, responsive=True,
                                       alpha=0.6, color="skyblue", title=f"Area Chart of {y_col}")

    if chart_type == "Bar":
        return df_filtered.hvplot.bar(x=x_col, y=y_col, height=plot_height, responsive=True,
                                      color="teal", title=f"Bar Chart of {y_col}")

    if chart_type == "Scatter":
        return df_filtered.hvplot.scatter(x=x_col, y=y_col, height=plot_height, responsive=True,
                                          color="darkorange", size=6, title=f"Scatter Plot of {y_col}")

    if chart_type == "Histogram":
        return df_filtered[y_col].hvplot.hist(bins=30, color="purple", alpha=0.7, height=plot_height,
                                              responsive=True, title=f"Histogram of {y_col}")

    if chart_type == "Heatmap":
        if "Date" in df_filtered.columns:
            df_heat = df_filtered[df_filtered["Date"].notna()].copy()
            if df_heat.empty:
                return pn.pane.Markdown("⚠️ No valid datetime data for Heatmap")
            df_heat["Month"] = df_heat["Date"].dt.to_period("M").astype(str)
            return df_heat.hvplot.heatmap(x="Month", y=y_col, C=y_col, reduce_function="mean", cmap="Viridis",
                                          height=plot_height, responsive=True, title=f"Heatmap of {y_col} by Month")
        else:
            return pn.pane.Markdown("⚠️ Heatmap requires a Date column")

    if chart_type == "Boxplot":
        return df_filtered.hvplot.box(y=y_col, by=x_col if x_col != y_col else None,
                                      height=plot_height, responsive=True,
                                      title=f"Boxplot of {y_col} by {x_col}")

    return pn.pane.Markdown("⚠️ Select a valid visualization")

# =================== Reactive Bindings ===================
if date_slider:
    plot_panel = pn.bind(get_plot, chart_selector, x_selector, y_selector, date_slider)
else:
    plot_panel = pn.bind(get_plot, chart_selector, x_selector, y_selector)

# =================== Dashboard Page ===================
def create_dashboard():
    widgets_row = pn.Row(chart_selector, x_selector, y_selector, sizing_mode="stretch_width")
    kpi_panel = create_kpis(df_fintech)

    if date_slider:
        return pn.Column(
            pn.pane.Markdown("### 📊 Fintech Dashboard", style={"font-weight": "bold"}),
            kpi_panel,
            widgets_row,
            date_slider,
            plot_panel,
            sizing_mode='stretch_width'
        )
    else:
        return pn.Column(
            pn.pane.Markdown("### 📊 Fintech Dashboard", style={"font-weight": "bold"}),
            kpi_panel,
            widgets_row,
            plot_panel,
            sizing_mode='stretch_width'
        )

# =================== Sidebar & Navigation ===================
mapping = {"Dashboard": create_dashboard()}

btn_dashboard = pn.widgets.Button(name="Dashboard", button_type="primary", icon="dashboard", styles={"width": "100%"})
logout = pn.widgets.Button(name="Logout", button_type="danger", icon="sign-out-alt", styles={"width": "100%"})
logout.js_on_click(code="window.location.href = './logout'")

main_area = pn.Column(mapping['Dashboard'], sizing_mode='stretch_width')

def show_page(page_key):
    main_area.clear()
    main_area.append(mapping[page_key])

btn_dashboard.on_click(lambda event: show_page("Dashboard"))

sidebar = pn.Column(
    pn.pane.Markdown("## Menu", style={"font-weight": "bold", "font-size": "18px"}), 
    btn_dashboard, logout,
    styles={"width": "100%", "padding": "15px"}
)

# =================== Template ===================
template = pn.template.BootstrapTemplate(
    title="My Fintech Dashboard",
    sidebar=[sidebar],
    main=[main_area],
    header_background="black",
    sidebar_width=200
)

template.servable()