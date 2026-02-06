import streamlit as st
import pandas as pd
import psycopg2
import io
from dotenv import load_dotenv

# Load Config
load_dotenv("/opt/coc-scraper/.env")
DB_HOST = "localhost"
DB_NAME = "coc_data"
DB_USER = "postgres"
DB_PASS = "password"

@st.cache_resource(ttl=5, validate=lambda conn: conn.closed == 0)
def get_connection():
    return psycopg2.connect(host=DB_HOST, database=DB_NAME, user=DB_USER, password=DB_PASS)

st.set_page_config(page_title="CoC Master Data", layout="wide", page_icon="🛡️")

try:
    conn = get_connection()
    st.title("🛡️ Clash of Clans: Master Data Hub")

    # --- METRICS ---
    col1, col2, col3 = st.columns(3)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM validated_clans")
    total_clans = cur.fetchone()[0]
    col1.metric("Total Clans", f"{total_clans:,}")
    
    cur.execute("SELECT COUNT(*) FROM validated_clans WHERE th_distribution IS NOT NULL")
    col2.metric("Deep Scanned (TH Data)", f"{cur.fetchone()[0]:,}")
    
    cur.execute("SELECT COUNT(*) FROM cwl_standings")
    col3.metric("CWL Entries", f"{cur.fetchone()[0]:,}")

    if st.button("🔄 Refresh View"):
        st.cache_resource.clear()
        st.rerun()
    
    st.divider()

    # --- PREVIEW SECTION (Limited to 1000 for Speed) ---
    st.subheader("📊 Live Data Preview (Last 1000 Records)")
    
    preview_query = """
        SELECT 
            c.tag, c.name, c.members, c.level,
            c.th_distribution::text AS th_stats,
            s.season, s.rank, s.stars, s.destruction
        FROM validated_clans c
        LEFT JOIN cwl_standings s ON c.tag = s.clan_tag
        ORDER BY c.updated_at DESC LIMIT 1000;
    """
    df_preview = pd.read_sql(preview_query, conn)
    st.dataframe(df_preview, use_container_width=True, hide_index=True)

    st.divider()

    # --- FULL EXPORT SECTION ---
    st.subheader("📥 Export Full Database")
    st.info(f"Ready to export all {total_clans:,} records. This may take a few seconds.")

    # We use a button to trigger the heavy query only when requested
    if st.button("Generate Full CSV Export"):
        with st.spinner("Fetching full dataset from database..."):
            # NO LIMIT Query
            full_query = """
                SELECT 
                    c.tag, c.name, c.members, c.level, c.war_league_id, 
                    c.location_id, c.th_distribution::text,
                    s.season, s.rank, s.stars, s.destruction
                FROM validated_clans c
                LEFT JOIN cwl_standings s ON c.tag = s.clan_tag;
            """
            
            # Read SQL in chunks to prevent memory overflow if DB is huge
            # For now, pandas read_sql is fine for < 2GB data
            df_full = pd.read_sql(full_query, conn)
            
            # Convert to CSV
            csv_buffer = df_full.to_csv(index=False).encode('utf-8')
            
            st.success(f"Generated CSV with {len(df_full):,} rows!")
            
            # Show Download Button
            st.download_button(
                label="⬇️ Click to Download Full Database CSV",
                data=csv_buffer,
                file_name="coc_full_database_export.csv",
                mime="text/csv"
            )

except Exception as e:
    st.error(f"System Error: {e}")
