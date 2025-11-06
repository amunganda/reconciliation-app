# app.py
import streamlit as st
import pandas as pd
from io import BytesIO
from reconcile_utils import reconcile_work_orders, load_csv_with_guess_encoding, to_excel_work_orders
from meters.meter_reconcile import run_meter_reconciliation, to_excel_meters

# Custom CSS for Blue Theme
st.markdown("""
<style>
/* Main background - Azure 50 */
.stApp {
    background-color: #F2F6FC;
}

/* Sidebar background */
.css-1d391kg {
    background-color: #E2EBF7;
}

/* Main content area */
.main .block-container {
    background-color: #F2F6FC;
    padding-top: 2rem;
}

/* Tabs styling */
.stTabs [data-baseweb="tab-list"] {
    background-color: #E2EBF7;
    border-radius: 8px;
    padding: 4px;
}

.stTabs [data-baseweb="tab"] {
    background-color: transparent;
    color: #3B5192;
    font-weight: 600;
    border-radius: 6px;
    padding: 8px 16px;
}

.stTabs [aria-selected="true"] {
    background-color: #4C75C4 !important;
    color: white !important;
}

/* Headers styling */
h1, h2, h3 {
    color: #3D5BA6 !important;
    font-weight: 700;
}

/* Info boxes - Azure 100 */
.stAlert[data-baseweb="notification"] {
    background-color: #E2EBF7;
    border-left: 4px solid #4C75C4;
    color: #0A0A0A;
}

/* Success messages - Soft Green */
.stAlert[data-baseweb="notification"][kind="success"] {
    background-color: #DFF5E1;
    border-left: 4px solid #4CAF50;
}

/* Error messages - Soft Red */
.stAlert[data-baseweb="notification"][kind="error"] {
    background-color: #FDECEA;
    border-left: 4px solid #E53935;
}

/* Warning messages - Soft Yellow */
.stAlert[data-baseweb="notification"][kind="warning"] {
    background-color: #FFF4E5;
    border-left: 4px solid #FF9800;
}

/* Metrics styling */
.css-1xarl3l {
    background-color: #CBDDF2;
    border-radius: 8px;
    padding: 1rem;
    border: 1px solid #4C75C4;
}

.css-1xarl3l [data-testid="metric-container"] {
    background-color: transparent;
}

.css-1xarl3l [data-testid="metric-container"] > div {
    color: #3D5BA6 !important;
    font-weight: 600;
}

/* Button styling */
.stButton > button {
    background-color: #4C75C4;
    color: white;
    border: none;
    border-radius: 6px;
    font-weight: 600;
    transition: background-color 0.3s;
}

.stButton > button:hover {
    background-color: #3D5BA6;
    color: white;
}

/* Download button styling */
.stDownloadButton > button {
    background-color: #3D5BA6;
    color: white;
    border: none;
    border-radius: 6px;
    font-weight: 600;
}

.stDownloadButton > button:hover {
    background-color: #3B5192;
    color: white;
}

/* File uploader styling */
.stFileUploader > div {
    background-color: #E2EBF7;
    border: 2px dashed #4C75C4;
    border-radius: 8px;
}

/* DataFrame styling */
.stDataFrame {
    background-color: white;
    border-radius: 8px;
    border: 1px solid #CBDDF2;
}

/* Spinner styling */
.stSpinner > div {
    border-top-color: #4C75C4 !important;
}

/* Custom panel styling */
.blue-panel {
    background-color: #CBDDF2;
    padding: 1.5rem;
    border-radius: 10px;
    border: 1px solid #4C75C4;
    margin: 1rem 0;
}

.light-blue-panel {
    background-color: #E2EBF7;
    padding: 1rem;
    border-radius: 8px;
    border-left: 4px solid #4C75C4;
    margin: 0.5rem 0;
}
</style>
""", unsafe_allow_html=True)

st.set_page_config(page_title="Reconciliation App", layout='wide')

# Custom header with blue styling
st.markdown("""
<div class="blue-panel">
    <h1 style="margin-bottom: 0; text-align: center;">🔄 Reconciliation App</h1>
    <p style="text-align: center; color: #3B5192; font-size: 1.1em; margin-top: 0.5rem;">
        Professional Data Reconciliation & Analysis Platform
    </p>
</div>
""", unsafe_allow_html=True)

tabs = st.tabs(["📊 Meter Reconciliation", "📋 Work Order Reconciliation"])

# ----------------------
# Tab 1 - Meter Reconciliation
# ----------------------
with tabs[0]:
    st.markdown('<div class="light-blue-panel"><h2>📊 Meter Reconciliation</h2></div>', unsafe_allow_html=True)
    st.markdown("**Upload the 4 Excel/CSV files:** Assets, Service Points, Location Hierarchy, AVR Data")

    assets = st.file_uploader('📁 Upload Assets File', type=['xlsx', 'csv'], key='assets_meter')
    service_points = st.file_uploader('📁 Upload Service Points File', type=['xlsx', 'csv'], key='service_points_meter')
    location_hierarchy = st.file_uploader('📁 Upload Location Hierarchy File', type=['xlsx', 'csv'], key='location_hierarchy_meter')
    avr_data = st.file_uploader('📁 Upload AVR Data File', type=['xlsx', 'csv'], key='avr_data_meter')

    if assets and service_points and location_hierarchy and avr_data:
        if st.button('🚀 Process Meter Reconciliation', type="primary"):
            try:
                with st.spinner('⚙️ Processing meter reconciliation...'):
                    full, missing = run_meter_reconciliation(assets, service_points, location_hierarchy, avr_data)
                    st.session_state['meter_full'] = full
                    st.session_state['meter_missing'] = missing
                st.success('✅ Meter reconciliation completed successfully!')
            except Exception as e:
                st.error(f"❌ Error processing meter reconciliation: {str(e)}")

        # Show download and preview if data is available in session_state
        if 'meter_missing' in st.session_state and 'meter_full' in st.session_state:
            st.markdown('<div class="blue-panel">', unsafe_allow_html=True)
            st.subheader('📈 Summary Statistics')
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("📊 Total Records", len(st.session_state['meter_full']))
            with col2:
                st.metric("⚠️ Missing Meters", len(st.session_state['meter_missing']))
            with col3:
                missing_pct = (len(st.session_state['meter_missing']) / len(st.session_state['meter_full']) * 100) if len(st.session_state['meter_full']) > 0 else 0
                st.metric("📉 Missing %", f"{missing_pct:.1f}%")
            st.markdown('</div>', unsafe_allow_html=True)
            
            st.subheader('👁️ Preview: Missing Meters')
            st.dataframe(st.session_state['meter_missing'].head(100))
            
            # Download buttons
            def to_excel_single(df, sheet_name):
                output = BytesIO()
                try:
                    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                        df.to_excel(writer, sheet_name=sheet_name, index=False)
                except ImportError:
                    # Fallback to openpyxl if xlsxwriter is not available
                    with pd.ExcelWriter(output, engine='openpyxl') as writer:
                        df.to_excel(writer, sheet_name=sheet_name, index=False)
                output.seek(0)
                return output
            
            missing_excel = to_excel_single(st.session_state['meter_missing'], 'Missing Meters')
            full_excel = to_excel_single(st.session_state['meter_full'], 'Full Reconciliation')
            
            st.markdown('<div class="light-blue-panel">', unsafe_allow_html=True)
            st.subheader('📥 Download Results')
            col1, col2 = st.columns(2)
            with col1:
                st.download_button('📋 Download Missing Meters Excel', missing_excel, file_name='missing_meters.xlsx')
            with col2:
                st.download_button('📊 Download Full Reconciliation Excel', full_excel, file_name='full_reconciliation.xlsx')
            st.markdown('</div>', unsafe_allow_html=True)

# ----------------------
# Tab 2 - Work Order Reconciliation
# ----------------------
with tabs[1]:
    st.markdown('<div class="light-blue-panel"><h2>📋 Work Order Reconciliation</h2></div>', unsafe_allow_html=True)
    st.markdown("**Upload the AVR and KG Work Order files** (CSV or Excel). The app will process them according to your business logic.")

    avr_file = st.file_uploader("📁 Upload AVR Work Order File", type=['csv', 'xlsx', 'xls'], key='avr_wo')
    kg_file = st.file_uploader("📁 Upload KG Work Order File", type=['csv', 'xlsx', 'xls'], key='kg_wo')

    if avr_file and kg_file:
        try:
            df_avr = load_csv_with_guess_encoding(avr_file)
            df_kg = load_csv_with_guess_encoding(kg_file)

            st.info(f"✅ **AVR file loaded:** {len(df_avr)} records, {len(df_avr.columns)} columns")
            st.info(f"✅ **KG file loaded:** {len(df_kg)} records, {len(df_kg.columns)} columns")

            if st.button('🚀 Process Work Order Reconciliation', type="primary"):
                with st.spinner('⚙️ Running work order reconciliation — processing all business logic...'):
                    result_dict = reconcile_work_orders(df_avr, df_kg)
                    st.session_state['wo_result_dict'] = result_dict
                st.success('✅ Work order reconciliation completed successfully!')

            if 'wo_result_dict' in st.session_state:
                result_dict = st.session_state['wo_result_dict']
                
                st.markdown('<div class="blue-panel">', unsafe_allow_html=True)
                st.subheader("📈 Reconciliation Summary")
                
                # Display key metrics
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("📊 Total Records", len(result_dict['merged_df']))
                with col2:
                    st.metric("💰 Closed & Billed in KG", len(result_dict['closed_billed_in_KG']))
                with col3:
                    st.metric("📝 Open in AVR", len(result_dict['open_in_AVR_in_KG']) + len(result_dict['open_in_AVR_not_in_KG']))
                with col4:
                    st.metric("⚠️ Duplicates Found", len(result_dict['duplicates']))
                st.markdown('</div>', unsafe_allow_html=True)
                
                # Create tabs for different views
                preview_tabs = st.tabs([
                    "📊 Summary Stats", 
                    "💰 Closed Billed in KG", 
                    "📋 Closed Not Billed in KG", 
                    "📝 Open in AVR in KG", 
                    "❌ Open in AVR not in KG",
                    "⚠️ Duplicates"
                ])
                
                with preview_tabs[0]:
                    st.markdown('<div class="light-blue-panel">', unsafe_allow_html=True)
                    st.write("**💰 Closed & Billed Summary:**")
                    st.dataframe(result_dict['summary_closed_billed'])
                    
                    st.write("**📋 Closed Not Billed Summary:**")
                    st.dataframe(result_dict['summary_closed_not_billed'])
                    
                    st.write("**📝 Open in AVR Summary:**")
                    st.dataframe(result_dict['summary_open_avr'])
                    st.markdown('</div>', unsafe_allow_html=True)
                
                with preview_tabs[1]:
                    st.write(f"**📊 Records: {len(result_dict['closed_billed_in_KG'])}**")
                    st.dataframe(result_dict['closed_billed_in_KG'].head(100))
                
                with preview_tabs[2]:
                    st.write(f"**📊 Records: {len(result_dict['closed_not_billed_in_KG'])}**")
                    st.dataframe(result_dict['closed_not_billed_in_KG'].head(100))
                
                with preview_tabs[3]:
                    st.write(f"**📊 Records: {len(result_dict['open_in_AVR_in_KG'])}**")
                    st.dataframe(result_dict['open_in_AVR_in_KG'].head(100))
                
                with preview_tabs[4]:
                    st.write(f"**📊 Records: {len(result_dict['open_in_AVR_not_in_KG'])}**")
                    st.dataframe(result_dict['open_in_AVR_not_in_KG'].head(100))
                
                with preview_tabs[5]:
                    st.write(f"**⚠️ Duplicate Records: {len(result_dict['duplicates'])}**")
                    if len(result_dict['duplicates']) > 0:
                        st.dataframe(result_dict['duplicates'])
                    else:
                        st.info("✅ No duplicates found")

                # Excel download button
                st.markdown('<div class="light-blue-panel">', unsafe_allow_html=True)
                excel_bytes = to_excel_work_orders(result_dict)
                st.download_button(
                    "📥 Download Work Order Reconciliation Excel", 
                    excel_bytes, 
                    file_name='WO_Reconciliation_Result.xlsx', 
                    mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                )
                
                # Information about the Excel file structure
                st.info("""
                📊 **Excel File Structure (Matching Your Script):**
                - **💰 Closed Billed in KG**: Work orders that are closed and billed, present in both AVR and KG
                - **📋 Closed Not Billed in KG**: Work orders closed but not billed, present in KG
                - **❌ Closed Not Billed not in KG**: Work orders closed but not billed, missing from KG
                - **📝 Open in AVR in KG**: Work orders still open in AVR, present in KG
                - **❌ Open in AVR not in KG**: Work orders still open in AVR, missing from KG
                - **⚠️ Duplicates**: Records with duplicate Customer Reference Numbers
                - **📊 Summary**: Combined summary statistics by District Name for all categories
                """)
                st.markdown('</div>', unsafe_allow_html=True)

        except Exception as e:
            st.error(f"❌ Error processing work order files: {str(e)}")
            st.write("Please ensure your files are valid format and contain work order data.")

if __name__ == '__main__':
    pass
