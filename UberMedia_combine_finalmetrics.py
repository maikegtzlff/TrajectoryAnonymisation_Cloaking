#%% combine change-based and updated JSD metrics
import pandas as pd

#%% function to load metrics df to one
import glob
import pandas as pd
import os
import re

def get_data(folder_path, datasample):
    parquet_files = glob.glob(f"{folder_path}/**/*.parquet", recursive=True)
    
    df_list = []
    
    for file in parquet_files:
        # (a) read df
        df = pd.read_parquet(file)
        
        # (b) add iteration column if needed
        if 'iteration' not in df.columns:
            # get file name to extract information on iteration
            file_name = os.path.basename(file)
            extracted_value = re.search(r'_(\d+)\.parquet$', file_name)
            if extracted_value:
                df['iteration'] = extracted_value.group(1)
                df['iteration'] = df['iteration'].astype('int64')
                df['iteration'] = df['iteration']+ 1 # match iteration count with jsd, i.e., start at one
            else:
                print(f"could not extract number from file name: {file_name}")
        # (c) append to list
        df_list.append(df)
    
    final_df = pd.concat(df_list, ignore_index=True)

     
    # add info on data sample 
    final_df['og_cloaking_range'] = final_df['og_cloaking_range'].replace('range(100, 150)', 'range(100, 151)')

    if 'cloaking_method' in final_df.columns:
        final_df['cloaking_method_sample'] = final_df['cloaking_method'] + '_' + datasample
    else:
        # str.replace(' ', '', regex=True)
        if 'siglevel' in df.columns:
            final_df['cloaking_method'] = final_df['og_cloaking_range'] + '_sigloc_' + final_df['siglevel'].astype('str')
            final_df['cloaking_method_sample'] = final_df['cloaking_method'] + '_' + datasample
        elif 'siglvl' in df.columns:
            final_df['cloaking_method'] = final_df['og_cloaking_range'] + '_sigloc_' + final_df['siglvl'].astype('str')
            final_df['cloaking_method_sample'] = final_df['cloaking_method'] + '_' + datasample
        else:
            print("neither 'siglevel' nor 'siglvl' columns found.")
    
   

    return final_df

#%%
um_metrics_i = get_data('R:/AdvancedCloaking/output/UberMedia/metrics/metrics/byUser', 'UberMedia')
# drop columns that have been miscalculated
um_metrics_i.drop(columns=['jsd_duration', 'jsd_LocNum', 'jsd_irank_sametop10', 'jsd_irank_newtop10', 'repeated_cloaking'], inplace=True)
um_metrics_i.head()

#%% one method has one itertaion less
um_metrics_i.groupby('cloaking_method')['iteration'].nunique().reset_index # only range(100, 151)_sigloc_2 is missing one

#%% fix missing iteration for range(100, 151)_sigloc_2 
# iteration 11 is missing, make 101 to 11
# Replace '101' with '11' in the 'iteration' column where 'cloaking_method' is 'range(100, 151)_sigloc_2'
um_metrics_i['iteration'] = um_metrics_i['iteration'].where(
    ~((um_metrics_i['cloaking_method'] == 'range(100, 151)_sigloc_2') & (um_metrics_i['iteration'] == 101)), 11
)
# drop all other 101
um_metrics_i = um_metrics_i[um_metrics_i['iteration']!=101]


#%% load JSD metrics
um_jsd_i = get_data('R:/AdvancedCloaking/output/UberMedia/metrics/metrics/jsd', 'UberMedia') 
um_jsd_i


#%% join change-based and jsd metrics
print(len(um_metrics_i) == len(um_jsd_i)) # 89100- should be the same length?!

#%%
um_metrics_i.rename(columns={'siglevel': 'siglvl'}, inplace=True)
um_metrics = um_metrics_i.merge(um_jsd_i, on=['iteration', 'uid', 'cloaking_method', 'cloaking_method_sample', 'og_cloaking_range', 'siglvl'])

print(len(um_metrics))
um_metrics.head() 

#%%
print(um_metrics.cloaking_method.nunique())
um_metrics.groupby('uid')['iteration'].nunique().reset_index().iteration.unique()

#%% export final metrics df
um_metrics.to_parquet('R:/AdvancedCloaking/output/UberMedia/metrics/metrics/final/UberMedia_metrics_100iterations_final.parquet')
