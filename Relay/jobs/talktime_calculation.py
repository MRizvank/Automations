import pandas as pd
import datetime
import os
import sys

def time_to_timedelta(t):
    """Converts various time formats to timedelta."""
    if isinstance(t, datetime.time):
        return datetime.timedelta(hours=t.hour, minutes=t.minute, seconds=t.second)
    if pd.isna(t) or t == "":
        return pd.Timedelta(0)
    try:
        # Attempt to convert strings like 'HH:MM:SS'
        return pd.to_timedelta(str(t))
    except:
        try:
            # Handle cases like "1:2:3" where leading zeros are missing
            parts = str(t).split(':')
            h = int(parts[0]) if len(parts) > 0 else 0
            m = int(parts[1]) if len(parts) > 1 else 0
            s = int(parts[2]) if len(parts) > 2 else 0
            return pd.Timedelta(hours=h, minutes=m, seconds=s)
        except:
            return pd.Timedelta(0)

def format_duration(td):
    """Formats timedelta to HH:MM:SS."""
    if pd.isnull(td):
        return "00:00:00"
    if isinstance(td, (pd.Timedelta, datetime.timedelta)):
        total_seconds = int(td.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    return str(td)

def process_talktime_report(file_path, output_file):
    """Processes the raw talktime report and generates a formatted aggregate."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Source file not found: {file_path}")

    try:
        excel_data = pd.ExcelFile(file_path)
        sheet_df = excel_data.parse(excel_data.sheet_names[0])
    except Exception as e:
        raise ValueError(f"Failed to load Excel file: {e}")

    # Standardize column naming/cleaning
    if 'Agent Name' in sheet_df.columns:
        sheet_df['Agent Name'] = sheet_df['Agent Name'].str.strip()
    else:
        print("Warning: 'Agent Name' column not found.")

    if 'Total In-Call Duration' in sheet_df.columns:
        sheet_df['Total In-Call Duration'] = sheet_df['Total In-Call Duration'].apply(time_to_timedelta)

    # Aggregation
    agg_dict = {}
    for col in ['Total Calls', 'Total Answered Call', 'Total In-Call Duration']:
        if col in sheet_df.columns:
            agg_dict[col] = 'sum'
    
    if 'TEAM NAME' in sheet_df.columns:
        agg_dict['TEAM NAME'] = 'first'

    if 'Agent Name' in sheet_df.columns and agg_dict:
        grouped_df = sheet_df.groupby('Agent Name', as_index=False).agg(agg_dict)
    else:
        grouped_df = sheet_df

    # Add TOTAL row
    if 'Agent Name' in grouped_df.columns:
        total_row = {'Agent Name': 'TOTAL'}
        
        if 'Total Calls' in grouped_df.columns:
            total_row['Total Calls'] = grouped_df['Total Calls'].sum()
        if 'Total Answered Call' in grouped_df.columns:
            total_row['Total Answered Call'] = grouped_df['Total Answered Call'].sum()
        if 'Total In-Call Duration' in grouped_df.columns:
            total_row['Total In-Call Duration'] = grouped_df['Total In-Call Duration'].sum()
        if 'TEAM NAME' in grouped_df.columns:
            total_row['TEAM NAME'] = ''

        total_df = pd.DataFrame([total_row])
        grouped_df = pd.concat([grouped_df, total_df], ignore_index=True)

    # Sorting (excluding TOTAL)
    if 'Total In-Call Duration' in grouped_df.columns:
        sorted_mask = grouped_df['Agent Name'] != 'TOTAL'
        sorted_part = grouped_df[sorted_mask].copy()
        totals_part = grouped_df[~sorted_mask].copy()

        sorted_part['Total In-Call Duration'] = pd.to_timedelta(sorted_part['Total In-Call Duration'], errors='coerce').fillna(pd.Timedelta(0))
        sorted_part = sorted_part.sort_values(by='Total In-Call Duration', ascending=False)
        
        grouped_df = pd.concat([sorted_part, totals_part], ignore_index=True)

    # Formatting Duration
    if 'Total In-Call Duration' in grouped_df.columns:
        grouped_df['Total In-Call Duration'] = grouped_df['Total In-Call Duration'].apply(format_duration)

    # Move TEAM NAME to end
    if 'TEAM NAME' in grouped_df.columns:
        cols = [col for col in grouped_df.columns if col != 'TEAM NAME'] + ['TEAM NAME']
        grouped_df = grouped_df[cols]

    # Save
    try:
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            grouped_df.to_excel(writer, sheet_name='MergedData', index=False)
        print(f"✅ Report saved: {output_file}")
    except Exception as e:
        raise IOError(f"Failed to save report: {e}")

if __name__ == "__main__":
    # Support for CLI invocation as before
    input_f = sys.argv[1] if len(sys.argv) > 1 else './talktimereports/report.xlsx'
    output_f = './talktimereports/talktimereport.xlsx'
    try:
        process_talktime_report(input_f, output_f)
    except Exception as err:
        print(f"Error: {err}")
        sys.exit(1)
