#%% import libraries
import pandas as pd
pd.set_option('display.max_columns', None)


#%% function to load data
import glob

def get_data(folder_path, datasample):
    # get all parquet file paths in the folder and its subfolders
    parquet_files = glob.glob(f"{folder_path}/**/*.parquet", recursive=True)
    # read data into one df
    df = pd.concat([pd.read_parquet(file) for file in parquet_files], ignore_index=True)
    # add info on data sample 
    if df.get('cloaking_method') is not None:
        df['cloaking_method_sample'] = df['cloaking_method'] + '_' + datasample
    else:
        print("column 'cloaking_method' is missing.")
    return(df)


#%% Geolife data - has the raw metrics in final output --> saves memory by not loading the full df
#%% get geolife data
gl_df = get_data('R:/AdvancedCloaking/output/Geolife/metrics_final/Geolife_jsd_sigloc2_crange(100,151)/jsd_sigloc2_crange(100,151)', 'Geolife')
gl_df.head()
#%% drop duplicates, only interetsed in raw for each user
gl_df = gl_df.drop_duplicates(subset='uid')
print(len(gl_df))
gl_df.head()
#%% only keep columns of interest - raw values
gl_df = gl_df[['uid', 'u_dist_km_raw', 'u_mcp_area_m2_raw', 'uid_n_point_id_raw', 'rog_km_raw']].reset_index(drop=True)
gl_df


#%% distributions
import seaborn as sns
sns.set_style('darkgrid')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

def get_m_histogram(df, column, metricname, loc, xlabel, outliers = True, numbers = True):
    if outliers:
        sns.histplot(df[column], kde=True)  

        
    else: # ignore outliers
        # calculate interquartile range
        Q1 = df[column].quantile(0.25)
        Q3 = df[column].quantile(0.75)
        IQR = Q3 - Q1
        print(round(IQR,2))

        # define  lower and upper bounds for non-outlier data
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR

        df_filtered = df[(df[column] >= lower_bound) & (df[column] <= upper_bound)]

        sns.histplot(df_filtered[column], kde=True)
        plt.suptitle('*outliers removed') 


    plt.title(f'{loc}: distribution of {metricname}')
    plt.ylabel('frequency')
    plt.xlabel(f'{xlabel} by user')
    plt.xticks(rotation=45)
    if numbers:
        formatter = FuncFormatter(lambda x, _: f'{int(x):,}')
        plt.gca().xaxis.set_major_formatter(formatter)
    plt.show


#%% metrics
gl_df.columns
# ['uid', 'u_dist_km_raw', 'u_mcp_area_m2', 'uid_n_point_id_raw', 'rog_km_raw']
#%% total distance by user
get_m_histogram(gl_df, 'u_dist_km_raw', 'distance', 'Beijing', 'total distance (km) recorded', False)
#%%
#%% get min, max etc values
print('median', gl_df.u_dist_km_raw.median().round(2))
gl_df.u_dist_km_raw.describe().round(2)

#%% MCP area of user
gl_df['u_mcp_area_km2_raw'] = gl_df['u_mcp_area_m2_raw'] / 1_000_000
get_m_histogram(gl_df, 'u_mcp_area_km2_raw', 'MCP', 'Beijing', 'MCP area (km2)', False)
#%%
print('median', gl_df.u_mcp_area_km2_raw.median().round(2))
gl_df.u_mcp_area_km2_raw.describe().round(2)

#%% information loss
get_m_histogram(gl_df, 'uid_n_point_id_raw', 'trajectory points', 'Beijing', 'number of trajectory points', False)
#%%
print('median', gl_df.uid_n_point_id_raw.median().round(2))
gl_df.uid_n_point_id_raw.describe().round(2)
#%%
get_m_histogram(gl_df, 'rog_km_raw', 'Radius of Gyration', 'Beijing', 'RoG (km)', False)
#%%
print('median', gl_df.rog_km_raw.median().round(2))
gl_df.rog_km_raw.describe().round(2)


#%%
############### UberMedia ###############
#%% 
#%%
um_raw = pd.read_parquet('R:/AdvancedCloaking/data/UberMedia/traj_gdf_nf_active_desc_stps_senpts_rmvd.parquet')
um_raw.head()

#%% no need for duplicate uid, as metrics are calculated by user
um_raw = um_raw.drop_duplicates(subset='uid')
#%% only keep columns of interest
um_raw = um_raw[['uid', 'u_dist_km_raw', 'u_mcp_area_m2_raw', 'uid_n_point_id_raw', 'rog_km_raw']].reset_index(drop=True)

#%% look at distributions
#%% total distance by user
get_m_histogram(um_raw, 'u_dist_km_raw', 'distance', 'Auckland', 'total distance (km) recorded', False)
#%% get min, max etc values
print('median', um_raw.u_dist_km_raw.median().round(2))
um_raw.u_dist_km_raw.describe().round(2)

#%% MCP area of user
um_raw['u_mcp_area_km2_raw'] = um_raw['u_mcp_area_m2_raw'] / 1_000_000
get_m_histogram(um_raw, 'u_mcp_area_km2_raw', 'MCP', 'Auckland', 'MCP area (km2)', False)

#%% m2 instead of km2
get_m_histogram(um_raw, 'u_mcp_area_m2_raw', 'MCP', 'Auckland', 'MCP area (m2)', outliers =False, numbers=False)
#%% get min, max etc values
print('median', um_raw.u_mcp_area_m2_raw.median().round(2))
um_raw.u_mcp_area_m2_raw.describe().round(2)
#%% information loss
get_m_histogram(um_raw, 'uid_n_point_id_raw', 'trajectory points', 'Auckland', 'number of trajectory points', False)
#%% get min, max etc values
print('median', um_raw.uid_n_point_id_raw.median().round(2))
um_raw.uid_n_point_id_raw.describe().round(2)
#%%
get_m_histogram(um_raw, 'rog_km_raw', 'Radius of Gyration', 'Auckland', 'RoG (km)', False)
#%%
#%% get min, max etc values
print('median', um_raw.rog_km_raw.median().round(2))
um_raw.rog_km_raw.describe().round(2)