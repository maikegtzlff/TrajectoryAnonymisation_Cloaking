#%% import packages and set working directory
import os
import pandas as pd 
import geopandas as gpd
import matplotlib.pyplot as plt

#import maskmypy


# set working directory
os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.getcwd()

# %% load data
r_trajectory_sig = pd.read_csv('Output/Clustering/SensitivePoints/trajectory_significant_A_20_28_04.csv') 
r_trajectory_noisefiltered = pd.read_csv('Output/Clustering/NoiseFiltering/A_20_28_04_descriptivestatistics_binstimedifference_top250_ftdf_150kmh.csv') 


# df to gdf
gdf_sig = gpd.GeoDataFrame(
    #r_trajectory_sig, geometry=gpd.points_from_xy(r_trajectory_sig.centroid_lng, r_trajectory_sig.centroid_lat))
    r_trajectory_sig, geometry=gpd.points_from_xy(r_trajectory_sig.lng, r_trajectory_sig.lat))

gdf_sig = gdf_sig.set_crs(4167, allow_override=True)
print(gdf_sig.crs)


gdf_nf = gpd.GeoDataFrame(
    r_trajectory_noisefiltered, geometry=gpd.points_from_xy(r_trajectory_noisefiltered.lng, r_trajectory_noisefiltered.lat))

gdf_nf = gdf_nf.set_crs(4167, allow_override=True)
print(gdf_nf.crs)
gdf_nf.head()

#%% look at ranking
gdf_sig.rank_5050.unique().astype(str)# '1.0', '2.0', '1.5', '2.5', '3.5', '4.5', '3.0', '4.0', '5.0', '0.5', '999.0' - 999 when both reranks are 0, nan when both reranks are nan
#%% frequency of ranks
print('number of users with clustered points:', gdf_sig.uid.nunique()) # 1,140 users

gdf_sig.groupby(['rank_5050', 'uid']).count().reset_index().groupby('rank_5050').count().sum() # 1,142 users?
gdf_sig.groupby(['rank_5050', 'uid']).count().reset_index().groupby('rank_5050').count()


#%% prep data: need for point_ids
# need for point_id
gdf_sig['point_id'] = gdf_sig['uid'] + '_' + gdf_sig['unix_timestamp'].astype(str)
gdf_nf['point_id'] = gdf_nf['uid'] + '_' + gdf_nf['unix_timestamp'].astype(str)

# list of points to remove
list_all_clustered_points = gdf_sig['point_id'].values.tolist() 
print('number of points in list: ', len(list_all_clustered_points)) # 21,486


#%%
gdf_nf.head()
#%% CLOAKING: all points

#%%
# 1) number of points by trajectory before masking
gdf_nf_pts_count = gdf_nf.groupby(['tid']).size().reset_index(name='pts_nf')
gdf_nf_pts_count


#%%
# 2) cloaking
print('number of points before cloaking: ', gdf_nf.shape[0] )
gdf_nf_cloaked_all = gdf_nf[~gdf_nf.point_id.isin(list_all_clustered_points)]
print('number of points after cloaking: ', gdf_nf_cloaked_all.shape[0])
print('total number of points lost: ', gdf_nf.shape[0] - gdf_nf_cloaked_all.shape[0])
#%%
# 3) number of points by trajectory after cloaking
gdf_cloaking_a_pts_count = gdf_nf_cloaked_all.groupby(['tid']).size().reset_index(name='pts_cloaking_a')
gdf_cloaking_a_pts_count

#%% 4) merge df and calculate number of points lost
gdf_cloaked = pd.merge(gdf_nf_pts_count, gdf_cloaking_a_pts_count, on = ['tid', 'tid'], how = 'outer')
gdf_cloaked['lst_pts_cloaking_a'] = gdf_cloaked.pts_nf - gdf_cloaked.pts_cloaking_a
gdf_cloaked['per_lst_pts_cloaking_a'] = 100-(gdf_cloaked.pts_cloaking_a / gdf_cloaked.pts_nf *100)

gdf_cloaked 
#%% 5) descriptive statistics of number of points lost
gdf_cloaked.describe()

#%%
nf_df = pd.DataFrame(
    {'method': ['noise filtered trajectories'], 
    'min_t_n_pts': [gdf_nf_pts_count.pts_nf.min()],
    'max_t_n_pts': [gdf_nf_pts_count.pts_nf.max()],
    'mean_t_n_pts': [gdf_nf_pts_count.pts_nf.mean()], 
    'median_t_n_pts': [gdf_nf_pts_count.pts_nf.median()], 
    'stdv_t_n_pts': [gdf_nf_pts_count.pts_nf.std()]}
    )

c_a_df = pd.DataFrame(
    {'method': ['cloaked all'], 
    # total number of points
    'min_t_n_pts': [gdf_cloaking_a_pts_count.pts_cloaking_a.min()],
    'max_t_n_pts': [gdf_cloaking_a_pts_count.pts_cloaking_a.max()],
    'mean_t_n_pts': [gdf_cloaking_a_pts_count.pts_cloaking_a.mean()], 
    'median_t_n_pts': [gdf_cloaking_a_pts_count.pts_cloaking_a.median()], 
    'stdv_t_n_pts': [gdf_cloaking_a_pts_count.pts_cloaking_a.std()],
    # number of points lost
    'min_n_pts_lst': [gdf_cloaked.lst_pts_cloaking_a.min()],
    'max_n_pts_lst': [gdf_cloaked.lst_pts_cloaking_a.max()],
    'mean_n_pts_lst': [gdf_cloaked.lst_pts_cloaking_a.mean()], 
    'median_n_pts_lst': [gdf_cloaked.lst_pts_cloaking_a.median()], 
    'stdv_n_pts_lst': [gdf_cloaked.lst_pts_cloaking_a.std()],
    # percentage of points lost
    'min_per_pts_lst': [gdf_cloaked.per_lst_pts_cloaking_a.min()],
    'max_per_pts_lst': [gdf_cloaked.per_lst_pts_cloaking_a.max()],
    'mean_per_pts_lst': [gdf_cloaked.per_lst_pts_cloaking_a.mean()], 
    'median_per_pts_lst': [gdf_cloaked.per_lst_pts_cloaking_a.median()], 
    'stdv_per_pts_lst': [gdf_cloaked.per_lst_pts_cloaking_a.std()]
    }
    )



df_metrics = pd.concat([nf_df, c_a_df])
df_metrics



#%% CLOAKING: top 5

#%% CLOAKING: top 2