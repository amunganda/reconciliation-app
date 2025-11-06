# reconcile_utils.py
import pandas as pd
import numpy as np
import re

# small utility: try a permissive file read supporting both CSV and Excel
def load_csv_with_guess_encoding(uploaded_file_or_path):
    # uploaded_file_or_path may be a path (str) or a Streamlit UploadedFile-like
    if isinstance(uploaded_file_or_path, str):
        # File path - determine if CSV or Excel
        if uploaded_file_or_path.lower().endswith(('.xlsx', '.xls')):
            return pd.read_excel(uploaded_file_or_path)
        else:
            return pd.read_csv(uploaded_file_or_path, encoding='utf-8', engine='python')
    else:
        # Streamlit uploaded file
        if uploaded_file_or_path.name.lower().endswith(('.xlsx', '.xls')):
            uploaded_file_or_path.seek(0)
            return pd.read_excel(uploaded_file_or_path)
        else:
            try:
                uploaded_file_or_path.seek(0)
                # Try unicode_escape first (like your script), then fallback to latin1
                return pd.read_csv(uploaded_file_or_path, encoding='unicode_escape', engine='python')
            except Exception:
                uploaded_file_or_path.seek(0)
                return pd.read_csv(uploaded_file_or_path, encoding='latin1', engine='python')


def find_best_column(df, candidates):
    """Return the first column name in df that matches any candidate (case-insensitive).
    candidates: list of strings or simple patterns.
    """
    cols = {c.lower().strip(): c for c in df.columns}
    for cand in candidates:
        cand_low = cand.lower().strip()
        # exact match
        if cand_low in cols:
            return cols[cand_low]
        # substring match
        for c in cols:
            if cand_low in c:
                return cols[c]
    return None


def normalize_key_series(s):
    # turn NaNs into empty string, strip spaces, remove common non-alnum characters
    out = s.fillna("").astype(str).str.strip()
    out = out.str.replace(r"[^0-9A-Za-z]", "", regex=True)
    out = out.str.upper()
    out = out.replace({'': None})
    return out


def reconcile_work_orders(df_avr, df_kg):
    """
    Work Order reconciliation logic based on your exact business requirements:
    - Merge on Order No (AVR) and Customer Reference Number (KG)
    - Create filtered datasets based on status and billing conditions
    - Generate summary statistics by District Name
    Returns: Dictionary containing all filtered dataframes and summaries
    """
    # Make copies to avoid modifying original data
    AVR_WO_df = df_avr.copy()
    KG_WO_df = df_kg.copy()
    
    # Rename KG columns to avoid conflicts
    KG_WO_df = KG_WO_df.rename(columns={
        'Work Order Number': 'KG Work Order Number', 
        'Work Order Status': 'KG Work Order Status', 
        'Work Order Sub Status': 'KG Work Order Sub Status'
    })

    # Perform the main merge (outer join)
    merged_raw_df = pd.merge(AVR_WO_df, KG_WO_df, how='outer', 
                            left_on='Order No', right_on='Customer Reference Number')

    # Rename columns to match your exact naming
    merged_raw_df = merged_raw_df.rename(columns={
        'Invoice Number_x': 'Invoice Number_AVR', 
        'Invoice Number_y': 'Invoice Number_KG',
        'Order No': 'AVR_Order No',
        'Solution Description': 'Job_Description'
    })

    # Select specific columns as per your script - with error handling
    expected_columns = ['District', 'District Name', 'Account', 'AVR_Order No', 'KG Work Order Number', 
                       'KG Work Order Status', 'KG Work Order Sub Status', 'OrderStatus', 'Invoice Number_AVR', 
                       'Department Name', 'Job Code', 'Job_Description', 'Received Date', 'Scheduled Date', 
                       'Completion Date', 'Priority', 'Billing Status', 'Repair Description', 'Activity Class', 
                       'Asset Name', 'Assigned Crew Name', 'Billing Type', 'Customer Name', 'Field SOP', 
                       'Invoice Number_KG', 'Invoice Status', 'Original Due Date', 'Override Zone', 
                       'Source Activity Type Code', 'Account Type', 'Service Address', 'Prepared By Name', 
                       'Dispatched To Name']
    
    # Filter to only columns that exist in the merged dataframe
    available_columns = [col for col in expected_columns if col in merged_raw_df.columns]
    merged_df = merged_raw_df[available_columns].copy()

    # Ensure required columns exist with defaults
    if 'KG Work Order Number' not in merged_df.columns:
        merged_df['KG Work Order Number'] = None
    if 'Invoice Number_AVR' not in merged_df.columns:
        merged_df['Invoice Number_AVR'] = 0
    if 'OrderStatus' not in merged_df.columns:
        merged_df['OrderStatus'] = 'UNKNOWN'

    # Replace null values in 'KG Work Order Number' with 'not in KG'
    merged_df['KG Work Order Number'].fillna('not in KG', inplace=True)

    # Create filtered datasets based on your business logic with correct boolean syntax
    
    # 1. Closed & Billed in KG - FIXED BOOLEAN OPERATION (parentheses are crucial!)
    closed_billed_in_KG_df = merged_df[
        (merged_df['Invoice Number_AVR'] != 0) & 
        (merged_df['KG Work Order Number'] != 'not in KG')
    ]

    # 2. Closed Not Billed (all - for summary)
    closed_not_billed_df = merged_df[
        (merged_df['Invoice Number_AVR'] == 0) & 
        (merged_df['OrderStatus'] == 'CLOSED')
    ]

    # 3. Closed Not Billed in KG
    closed_not_billed_in_KG_df = merged_df[
        (merged_df['Invoice Number_AVR'] == 0) & 
        (merged_df['OrderStatus'] == 'CLOSED') & 
        (merged_df['KG Work Order Number'] != 'not in KG')
    ]

    # 4. Closed Not Billed not in KG
    closed_not_billed_notin_KG_df = merged_df[
        (merged_df['Invoice Number_AVR'] == 0) & 
        (merged_df['OrderStatus'] == 'CLOSED') & 
        (merged_df['KG Work Order Number'] == 'not in KG')
    ]

    # 5. Open in AVR (all - for summary)
    open_in_AVR_df = merged_df[merged_df['OrderStatus'] == 'OPEN']

    # 6. Open in AVR in KG
    open_in_AVR_in_KG_df = merged_df[
        (merged_df['OrderStatus'] == 'OPEN') & 
        (merged_df['KG Work Order Number'] != 'not in KG')
    ]

    # 7. Open in AVR not in KG
    open_in_AVR_not_in_KG_df = merged_df[
        (merged_df['OrderStatus'] == 'OPEN') & 
        (merged_df['KG Work Order Number'] == 'not in KG')
    ]

    # 8. Common records (inner join for duplicates check)
    common_df = pd.merge(AVR_WO_df, KG_WO_df, how='inner', 
                        left_on='Order No', right_on='Customer Reference Number')
    
    # Check for duplicates
    duplicate_customers = common_df[common_df['Customer Reference Number'].duplicated(keep=False)]
    if len(duplicate_customers) > 0:
        common_df_subset_duplicates = duplicate_customers[['Order No', 'Customer Reference Number', 'KG Work Order Number']]
    else:
        common_df_subset_duplicates = pd.DataFrame(columns=['Order No', 'Customer Reference Number', 'KG Work Order Number'])

    # Generate summary statistics exactly like your script
    def create_summary(df, status_name):
        if 'District Name' not in df.columns or len(df) == 0:
            # Fallback if District Name doesn't exist or empty dataframe
            summary = pd.DataFrame({
                'District Name': ['Total'],
                'WO_in_KG': [(df['KG Work Order Number'] != 'not in KG').sum() if 'KG Work Order Number' in df.columns else 0],
                'WO_not_in_KG': [(df['KG Work Order Number'] == 'not in KG').sum() if 'KG Work Order Number' in df.columns else 0],
                'Status': [status_name]
            })
            return summary
        
        try:
            # Define a function to count work orders by location (exactly like your script)
            def count_wo(group):
                return pd.Series({
                    'WO_in_KG': (group['KG Work Order Number'] != 'not in KG').sum(),
                    'WO_not_in_KG': (group['KG Work Order Number'] == 'not in KG').sum(),
                    'Status': status_name
                })

            # Group by 'District Name' and apply the counting function (exactly like your script)
            result = df.groupby('District Name').apply(count_wo).reset_index()
            
            # Create a sum row (exactly like your script)
            sum_row = result[['WO_in_KG', 'WO_not_in_KG']].sum()
            sum_row['District Name'] = 'Total'
            sum_row['Status'] = status_name
            
            # Convert the sum row to a DataFrame and concat to the result (exactly like your script)
            sum_row_df = pd.DataFrame([sum_row])
            
            # Concatenate the sum row to the result DataFrame (exactly like your script)
            result = pd.concat([result, sum_row_df], ignore_index=True)
            
            return result
            
        except Exception as e:
            # If there's any error, return a simple summary
            print(f"Warning in create_summary: {e}")
            total_in_kg = (df['KG Work Order Number'] != 'not in KG').sum() if 'KG Work Order Number' in df.columns else 0
            total_not_in_kg = (df['KG Work Order Number'] == 'not in KG').sum() if 'KG Work Order Number' in df.columns else 0
            
            return pd.DataFrame({
                'District Name': ['Total'],
                'WO_in_KG': [total_in_kg],
                'WO_not_in_KG': [total_not_in_kg],
                'Status': [status_name]
            })

    # Create summaries exactly matching your script
    try:
        result_CB = create_summary(closed_billed_in_KG_df, 'Closed & Billed')
    except Exception as e:
        print(f"Error creating closed billed summary: {e}")
        result_CB = pd.DataFrame({'District Name': ['Error'], 'WO_in_KG': [0], 'WO_not_in_KG': [0], 'Status': ['Closed & Billed']})
    
    try:
        result_C_NB = create_summary(closed_not_billed_df, 'Closed not Billed')
    except Exception as e:
        print(f"Error creating closed not billed summary: {e}")
        result_C_NB = pd.DataFrame({'District Name': ['Error'], 'WO_in_KG': [0], 'WO_not_in_KG': [0], 'Status': ['Closed not Billed']})
    
    try:
        result_AVR = create_summary(open_in_AVR_df, 'Open in AVR')
    except Exception as e:
        print(f"Error creating open AVR summary: {e}")
        result_AVR = pd.DataFrame({'District Name': ['Error'], 'WO_in_KG': [0], 'WO_not_in_KG': [0], 'Status': ['Open in AVR']})

    return {
        'merged_df': merged_df,
        'closed_billed_in_KG': closed_billed_in_KG_df,
        'closed_not_billed_in_KG': closed_not_billed_in_KG_df,
        'closed_not_billed_notin_KG': closed_not_billed_notin_KG_df,
        'open_in_AVR_in_KG': open_in_AVR_in_KG_df,
        'open_in_AVR_not_in_KG': open_in_AVR_not_in_KG_df,
        'duplicates': common_df_subset_duplicates,
        'summary_closed_billed': result_CB,
        'summary_closed_not_billed': result_C_NB,
        'summary_open_avr': result_AVR
    }


def to_excel_work_orders(result_dict):
    """
    Convert work order reconciliation results to Excel format with exact sheet structure
    matching your original script
    """
    from io import BytesIO
    
    output = BytesIO()
    try:
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            # Write each DataFrame to a separate sheet with exact names from your script
            result_dict['closed_billed_in_KG'].to_excel(writer, sheet_name='Closed Billed in KG', index=False)
            result_dict['closed_not_billed_in_KG'].to_excel(writer, sheet_name='Closed Not Billed in KG', index=False)
            result_dict['closed_not_billed_notin_KG'].to_excel(writer, sheet_name='Closed Not Billed not in KG', index=False)
            result_dict['open_in_AVR_in_KG'].to_excel(writer, sheet_name='Open in AVR in KG', index=False)
            result_dict['open_in_AVR_not_in_KG'].to_excel(writer, sheet_name='Open in AVR not in KG', index=False)
            result_dict['duplicates'].to_excel(writer, sheet_name='Duplicates', index=False)
            
            # Create the combined Summary sheet exactly like your script
            summary_cb = result_dict['summary_closed_billed']
            summary_cnb = result_dict['summary_closed_not_billed']
            summary_open = result_dict['summary_open_avr']
            
            # Calculate starting rows for each summary section
            start_row_cnb = len(summary_cb) + 2
            start_row_open = start_row_cnb + len(summary_cnb) + 2
            
            # Write summaries to the combined Summary sheet
            summary_cb.to_excel(writer, sheet_name='Summary', index=False, startrow=0)
            summary_cnb.to_excel(writer, sheet_name='Summary', index=False, startrow=start_row_cnb)
            summary_open.to_excel(writer, sheet_name='Summary', index=False, startrow=start_row_open)
                    
    except ImportError:
        # Fallback to openpyxl if xlsxwriter is not available
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            # Write each DataFrame to a separate sheet with exact names from your script
            result_dict['closed_billed_in_KG'].to_excel(writer, sheet_name='Closed Billed in KG', index=False)
            result_dict['closed_not_billed_in_KG'].to_excel(writer, sheet_name='Closed Not Billed in KG', index=False)
            result_dict['closed_not_billed_notin_KG'].to_excel(writer, sheet_name='Closed Not Billed not in KG', index=False)
            result_dict['open_in_AVR_in_KG'].to_excel(writer, sheet_name='Open in AVR in KG', index=False)
            result_dict['open_in_AVR_not_in_KG'].to_excel(writer, sheet_name='Open in AVR not in KG', index=False)
            result_dict['duplicates'].to_excel(writer, sheet_name='Duplicates', index=False)
            
            # Create the combined Summary sheet exactly like your script
            summary_cb = result_dict['summary_closed_billed']
            summary_cnb = result_dict['summary_closed_not_billed']
            summary_open = result_dict['summary_open_avr']
            
            # Calculate starting rows for each summary section
            start_row_cnb = len(summary_cb) + 2
            start_row_open = start_row_cnb + len(summary_cnb) + 2
            
            # Write summaries to the combined Summary sheet
            summary_cb.to_excel(writer, sheet_name='Summary', index=False, startrow=0)
            summary_cnb.to_excel(writer, sheet_name='Summary', index=False, startrow=start_row_cnb)
            summary_open.to_excel(writer, sheet_name='Summary', index=False, startrow=start_row_open)
    
    output.seek(0)
    return output
