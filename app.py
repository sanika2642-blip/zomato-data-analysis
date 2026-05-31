import streamlit as st
import pandas as pd
import plotly.express as px
import sys
import os

sys.path.append(os.path.abspath("."))
from src.data_cleaning import DataCleaner

# -----------------------
# Page Config & Futuristic Theme
# -----------------------
st.set_page_config(
    layout="wide",
    page_title="Zomato Analytics | Interactive Dashboard",
    page_icon="🍔",
    initial_sidebar_state="expanded"
)

# Inject custom CSS for glassmorphism, dark theme & smooth animations
st.markdown("""
<style>
    :root {
        --bg-dark: #0b0f19;
        --card-bg: rgba(255, 255, 255, 0.04);
        --card-border: rgba(255, 255, 255, 0.08);
        --accent: #00d4ff;
        --accent-glow: rgba(0, 212, 255, 0.25);
        --text-main: #e2e8f0;
        --text-muted: #94a3b8;
    }
    body, .stApp { background: var(--bg-dark); }
    .stMarkdown, .stSelectbox, .stSlider, .stButton { color: var(--text-main); }
    .stSidebar { background: rgba(11, 15, 25, 0.85); backdrop-filter: blur(12px); }
    
    /* Glass Cards */
    .glass-card {
        background: var(--card-bg);
        backdrop-filter: blur(14px);
        border: 1px solid var(--card-border);
        border-radius: 16px;
        padding: 20px;
        margin-bottom: 24px;
        box-shadow: 0 8px 32px rgba(0,0,0,0.3);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .glass-card:hover { transform: translateY(-2px); box-shadow: 0 12px 40px rgba(0,0,0,0.4); }
    
    /* Metric Cards */
    .metric-box {
        background: linear-gradient(135deg, rgba(0,212,255,0.08), rgba(168,85,247,0.08));
        border: 1px solid rgba(0,212,255,0.2);
        border-radius: 14px;
        padding: 18px 24px;
        text-align: center;
        box-shadow: 0 0 15px var(--accent-glow);
    }
    .metric-value { font-size: 2.4rem; font-weight: 700; color: var(--accent); margin: 4px 0; }
    .metric-label { font-size: 0.95rem; color: var(--text-muted); text-transform: uppercase; letter-spacing: 1.5px; }
    
    /* Plotly Dark Theme Overrides */
    .js-plotly-plot .plotly .modebar { top: 12px !important; right: 12px !important; }
    
    /* Scrollbar & Typography */
    ::-webkit-scrollbar { width: 6px; }
    ::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.15); border-radius: 4px; }
    body { font-family: 'Inter', system-ui, -apple-system, sans-serif; }
</style>
""", unsafe_allow_html=True)

# -----------------------
# Data Loading (Cached for Performance)
# -----------------------
@st.cache_data(ttl=3600)
def load_and_clean_data():
    df = pd.read_csv("data/zomato.csv")
    cleaner = DataCleaner(df)
    return (cleaner
            .standardize_columns()
            .drop_duplicates()
            .clean_rate_column()
            .clean_cost_column()
            .handle_missing()
            .get_data())

df_clean = load_and_clean_data()

# -----------------------
# Sidebar Filters
# -----------------------
st.sidebar.title("🔍 Filters")
locations = sorted(df_clean['location'].dropna().unique())
cost_min = int(df_clean['approx_costfor_two_people'].min())
cost_max = int(df_clean['approx_costfor_two_people'].max())

loc_filter = st.sidebar.multiselect(
    "📍 Location",
    options=locations,
    default=locations[:6]
)

cost_filter = st.sidebar.slider(
    "💰 Cost for Two",
    min_value=cost_min,
    max_value=cost_max,
    value=(150, 1800),
    step=50
)

if st.sidebar.button("🔄 Reset Filters", use_container_width=True):
    st.session_state.reset = True

# Apply Filters
filtered_df = df_clean[
    (df_clean['location'].isin(loc_filter)) &
    (df_clean['approx_costfor_two_people'].between(cost_filter[0], cost_filter[1]))
].copy()

# Handle empty state gracefully
if filtered_df.empty:
    st.warning("⚠️ No restaurants match your filters. Try adjusting the range or location.")
    st.stop()

# -----------------------
# Main Dashboard
# -----------------------
st.title("🍔 Zomato Analytics Dashboard")
st.caption("Real-time insights into restaurant performance, pricing trends, and customer satisfaction across locations.")

# KPIs Row
col1, col2, col3 = st.columns(3)
avg_rating = round(filtered_df['rate'].mean(), 2)
avg_cost = int(filtered_df['approx_costfor_two_people'].mean())
total_rest = len(filtered_df)

with col1:
    st.markdown(f"""
    <div class="metric-box">
        <div class="metric-label">Average Rating</div>
        <div class="metric-value">⭐ {avg_rating}</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div class="metric-box">
        <div class="metric-label">Avg Cost for Two</div>
        <div class="metric-value">💰 ₹{avg_cost:,}</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div class="metric-box">
        <div class="metric-label">Restaurants Found</div>
        <div class="metric-value">🍽️ {total_rest:,}</div>
    </div>
    """, unsafe_allow_html=True)

st.divider()

# Charts Row
chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.subheader("📊 Rating Distribution")
    fig_hist = px.histogram(
        filtered_df, x='rate', nbins=40,
        color_discrete_sequence=['#00d4ff'],
        template='plotly_dark',
        labels={'rate': 'Customer Rating'},
        opacity=0.8
    )
    fig_hist.update_layout(margin=dict(l=10, r=10, t=30, b=10), plot_bgcolor='rgba(0,0,0,0)')
    st.plotly_chart(fig_hist, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

with chart_col2:
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.subheader("💡 Cost vs Rating (Bubble Size = Popularity)")
    # Add a dummy popularity metric if not present, else use count
    fig_scatter = px.scatter(
        filtered_df, 
        x='approx_costfor_two_people', 
        y='rate',
        color='rate',
color_continuous_scale='Electric',  # or 'Teal', 'Cividis', 'Viridis'        template='plotly_dark',
        labels={'approx_costfor_two_people': 'Cost for Two (₹)', 'rate': 'Rating'},
        hover_data=['name', 'location']
    )
    fig_scatter.update_layout(margin=dict(l=10, r=10, t=30, b=10), plot_bgcolor='rgba(0,0,0,0)')
    st.plotly_chart(fig_scatter, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

st.subheader("🏙️ Top 10 Locations by Restaurant Count")
top_locs = filtered_df['location'].value_counts().head(10).reset_index()
top_locs.columns = ['Location', 'Count']

fig_bar = px.bar(
    top_locs, 
    x='Count', 
    y='Location', 
    orientation='h',
    color='Count', 
    color_continuous_scale='Electric',  # ✅ Fixed
    template='plotly_dark',
    text_auto=True
)
fig_bar.update_traces(texttemplate='%{text}', textposition='outside')
fig_bar.update_layout(
    margin=dict(l=10, r=10, t=30, b=10), 
    plot_bgcolor='rgba(0,0,0,0)', 
    yaxis={'categoryorder':'total ascending'}
)
st.plotly_chart(fig_bar, use_container_width=True)
# Data Preview
st.subheader("📄 Filtered Data Preview")
st.dataframe(
    filtered_df[['name', 'location', 'rate', 'approx_costfor_two_people', 'votes']].head(30),
    use_container_width=True,
    hide_index=True,
    column_config={
        "name": "🏪 Restaurant",
        "location": "📍 Area",
        "rate": "⭐ Rating",
        "approx_costfor_two_people": "💰 Cost (₹)",
        "votes": "📊 Votes"
    }
)

# Footer
st.markdown("---")
st.caption("Built with Streamlit • Plotly • Pandas | Designed for Data Analytics Portfolio")