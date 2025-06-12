#%%
import os
os.chdir('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj')

import geopandas as gpd
import pandas as pd
#%% load data - noise filtered trajectories
%%time
traj_df_nf_a = pd.read_csv('D:/DataProcessing/CloakingTrajectories/output/UberNear/preprocessing/280824_230524_150524_maike_test_all_noisefiltered_droppedDuplicatesUidLatLngUnix.csv')
traj_gdf_nf_a = gpd.GeoDataFrame(traj_df_nf_a, geometry = gpd.points_from_xy(traj_df_nf_a.lng, traj_df_nf_a.lat), crs='EPSG:4326') 
traj_gdf_nf_a_2193 = traj_gdf_nf_a.to_crs(2193)
traj_gdf_nf_a_2193.crs

del traj_df_nf_a
del traj_gdf_nf_a
# columns to remove to reduce memory usage?
traj_gdf_nf_a_2193.head()
traj_gdf_nf_a_2193.drop(['date', 'hour', 's_to_previous_point'], axis=1, inplace=True)



#%% number of trajectory points (by user?) associated with health poi
#print(traj_gdf_nf_a_2193.proxy_poi.unique())
# 999 as string, 999 as integer, and  'POI health'
traj_gdf_nf_a_2193['proxy_poi'] = traj_gdf_nf_a_2193['proxy_poi'].replace('999', 999)
# interested in proportion of POI health
n_pts = traj_gdf_nf_a_2193['proxy_poi'].value_counts()
pts_poi = pd.DataFrame({
    'nf_n': n_pts,
    'nf_percentage': (n_pts / (n_pts.sum()) * 100)
}).reset_index()
pts_poi




#%% read all csv in folder to list, concat list to df
def get_clked_traj(folder_path):
    l = []
    # Loop through each file in the folder
    for filename in os.listdir(folder_path):
        if filename.endswith('.csv'):
            # Construct the full file path
            file_path = os.path.join(folder_path, filename)
        
            # Read the CSV file
            t_c_df = pd.read_csv(file_path)
            l.append(t_c_df)
    l_df = pd.concat(l)
    l_df['proxy_poi'] = l_df['proxy_poi'].replace('999', 999)
    return(l_df)


#%% 
def get_n_poi(df):
    # get number of health related poi in data sample
    n_grouped = df.groupby(['cloaking_method', 'proxy_poi']).size().reset_index(name='n')
    n_grouped['total'] = n_grouped.groupby('cloaking_method')['n'].transform('sum')
    n_grouped['percentage'] = (n_grouped['n'] / n_grouped['total']) * 100
    n_grouped.drop(columns={'total'}, inplace=True)
    return(n_grouped)

#%%
%%time
clked_r100150 = get_clked_traj('after10r/range100150/CloakedTrajectories_cr100150_r10')
clked_r100150_poi = get_n_poi(clked_r100150)
clked_r100150_poi
#%%
%%time
clked_r200300 = get_clked_traj('after50r/CloakedTrajectories_50r_range200300')
clked_r200300_poi = get_n_poi(clked_r200300)
clked_r200300_poi

#%%
%%time
clked_r400500 = get_clked_traj('after10r/range400500/cloaked_traj/r10_cloaked_t_2024-09-20-11-22-08')
clked_r400500_poi = get_n_poi(clked_r400500)
clked_r400500_poi

# %% merge based on proxy-poi
# pts_poi for noise filtered
pts_poi['cloaking_method'] = 'not cloaked'
pts_poi.rename(columns={'nf_n':'n', 'nf_percentage':'percentage'}, inplace=True)
pts_poi
# clked_r100150_poi 
# clked_r200300_poi
# clked_r400500_poi

