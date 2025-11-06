# meters/meter_reconcile.py
import pandas as pd
from io import BytesIO

def process_meter_files(assets, service_points, location_hierarchy, avr_data):
    """
    Process meter reconciliation files and return full and missing meter dataframes
    """
    # Read Excel or CSV files
    def read_file(file):
        if file.name.lower().endswith('.csv'):
            return pd.read_csv(file)
        else:
            return pd.read_excel(file)
    
    df_assets = read_file(assets)
    df_service = read_file(service_points)
    df_location = read_file(location_hierarchy)
    df_avr = read_file(avr_data)

    # 2. Split 'Asset Name' to get Account_Number and Meter_Number
    df_assets['Account_Number'] = df_assets['Asset Name'].astype(str).str[:9]
    df_assets['Meter_Number'] = df_assets['Asset Name'].astype(str).str[10:]

    # 3. Split 'Service Point Name' to get Account_Number
    df_service['Account_Number'] = df_service['Service Point Name'].astype(str).str[:9]

    # 4. Remove duplicates
    df_assets = df_assets.drop_duplicates(subset=['Account_Number'])
    df_service = df_service.drop_duplicates(subset=['Account_Number'])

    # 5. Join Asset and Service Point tables
    merged_df = pd.merge(df_assets, df_service, on='Account_Number', how='outer')

    # 6. Join with Location Hierarchy
    df_location['Account_Number'] = df_location['Level 4 Name'].astype(str).str[:9]
    merged_LH_df = pd.merge(merged_df, df_location, on='Account_Number', how='outer')

    # 7. Join with AVR data
    df_avr['Account_Number'] = df_avr['Account #'].astype(str).str[:9]
    df_avr = df_avr.rename(columns={'Meter #': 'AVR_Meter_Number'})
    AVR_merged_df = pd.merge(merged_LH_df, df_avr, on='Account_Number', how='outer')

    # 8. Select and rename columns
    AVR_merged_filtered_df = AVR_merged_df[[
        'Customer Name','Service Address #','Service Address Street', 'Service Address City',
        'Service Address State', 'Service Address ZIP', 'Account #', 'Account Status','Account Type',
        'AVR_Meter_Number', 'Meter_Number', 'Service Point Number_y', 'Level 4 Name', 'Asset Name',
        'Category', 'Service Point Address', 'Service Type_x']]
    
    AVR_merged_filtered_df = AVR_merged_filtered_df.rename(columns = {
        'Service Point Number_y': 'KG Service Point Number',
        'Asset Name' : 'KG_Asset_Name',
        'Meter_Number': 'KG_Meter_Num',
        'AVR_Meter_Number' : 'AVR_Meter_Num',
        'Level 4 Name' : 'KG Hierarchy',
        'Account #' : 'Account_Number',
        'Service Type_x' : 'Service Type'})

    # 9. Fill 'Missing' in key columns
    columns_to_fill = ['KG_Meter_Num', 'AVR_Meter_Num', 'KG Service Point Number']
    for column in columns_to_fill:
        AVR_merged_filtered_df[column] = AVR_merged_filtered_df[column].fillna('Missing')

    # Only keep rows where KG_Meter_Num == 'Missing' (i.e., missing in KG)
    missing_meters = AVR_merged_filtered_df[AVR_merged_filtered_df['KG_Meter_Num'] == 'Missing']

    return AVR_merged_filtered_df, missing_meters

def run_meter_reconciliation(assets, service_points, location_hierarchy, avr_data):
    """
    Main function to run meter reconciliation
    Returns tuple: (full_reconciliation_df, missing_meters_df)
    """
    return process_meter_files(assets, service_points, location_hierarchy, avr_data)

def to_excel_meters(full, missing):
    """
    Convert meter reconciliation results to Excel format
    """
    output = BytesIO()
    try:
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            missing.to_excel(writer, sheet_name='Missing Meters', index=False)
            full.to_excel(writer, sheet_name='Full Reconciliation', index=False)
    except ImportError:
        # Fallback to openpyxl if xlsxwriter is not available
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            missing.to_excel(writer, sheet_name='Missing Meters', index=False)
            full.to_excel(writer, sheet_name='Full Reconciliation', index=False)
    output.seek(0)
    return output
