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
#gdf_sig = gpd.GeoDataFrame(
    #r_trajectory_sig, geometry=gpd.points_from_xy(r_trajectory_sig.centroid_lng, r_trajectory_sig.centroid_lat))
#    r_trajectory_sig, geometry=gpd.points_from_xy(r_trajectory_sig.lng, r_trajectory_sig.lat))

#gdf_sig = gdf_sig.set_crs(4167, allow_override=True)
#print(gdf_sig.crs)


#gdf_nf = gpd.GeoDataFrame(
#    r_trajectory_noisefiltered, geometry=gpd.points_from_xy(r_trajectory_noisefiltered.lng, r_trajectory_noisefiltered.lat))

#gdf_nf = gdf_nf.set_crs(4167, allow_override=True)
#print(gdf_nf.crs)
#gdf_nf.head()

#%% look at ranking
r_trajectory_sig.rank_5050.unique().astype(str)# '1.0', '2.0', '1.5', '2.5', '3.5', '4.5', '3.0', '4.0', '5.0', '0.5', '999.0' - 999 when both reranks are 0, nan when both reranks are nan
#%% frequency of ranks
print('number of users with clustered points:', r_trajectory_sig.uid.nunique()) # 1,140 users

r_trajectory_sig.groupby(['rank_5050', 'uid']).count().reset_index().groupby('rank_5050').count().sum() # 1,142 users?
r_trajectory_sig.groupby(['rank_5050', 'uid']).count().reset_index().groupby('rank_5050').count()


#%% prep data: need for point_ids
# need for point_id
r_trajectory_sig['point_id'] = r_trajectory_sig['uid'] + '_' + r_trajectory_sig['unix_timestamp'].astype(str)
r_trajectory_noisefiltered['point_id'] = r_trajectory_noisefiltered['uid'] + '_' + r_trajectory_noisefiltered['unix_timestamp'].astype(str)

# list of points to remove
list_all_clustered_points = r_trajectory_sig['point_id'].values.tolist() 
print('number of points in list: ', len(list_all_clustered_points)) # 21,486


#%% CLOAKING: all points

#%%
# 1) number of points by user before masking
r_trajectory_noisefiltered_pts_count_u = r_trajectory_noisefiltered.groupby(['uid']).size().reset_index(name='pts_nf')
r_trajectory_noisefiltered_pts_count_u


#%%
# 1.1) radius of gyration before masking
import skmob
from skmob.measures.individual import radius_of_gyration

#%%
tdf = skmob.TrajDataFrame(r_trajectory_noisefiltered, latitude='lat', longitude='lng', datetime='datetime', user_id='uid')
rg_df = radius_of_gyration(tdf)
rg_df

#%%
# 2) cloaking the tdf
print('number of points before cloaking: ', tdf.shape[0] )
tdf_nf_cloaked_all = tdf[~tdf.point_id.isin(list_all_clustered_points)]
print('number of points after cloaking: ', tdf_nf_cloaked_all.shape[0])
print('total number of points lost: ', tdf.shape[0] - tdf_nf_cloaked_all.shape[0])

#%% 3.1) radius of gryation after cloaking
rg_cloaked_all_df = radius_of_gyration(tdf_nf_cloaked_all)
rg_cloaked_all_df

#%%
# 3.2) number of points by user after cloaking
df_cloaking_a_pts_count_u = tdf_nf_cloaked_all.groupby(['uid']).size().reset_index(name='pts_cloaking_a')
df_cloaking_a_pts_count_u

#%% 4) merge df and calculate number of points lost
df_cloaked = pd.merge(r_trajectory_noisefiltered_pts_count_u, df_cloaking_a_pts_count_u, on = ['uid', 'uid'], how = 'outer') # based on user
df_cloaked['lst_pts_cloaking_a'] = df_cloaked.pts_nf - df_cloaked.pts_cloaking_a
df_cloaked['per_lst_pts_cloaking_a'] = 100-(df_cloaked.pts_cloaking_a / df_cloaked.pts_nf *100)

df_cloaked 

#%% 5) descriptive statistics of number of points lost
# df of metrics
nf_df = pd.DataFrame(
    {'method': ['noise filtered trajectories'], 
    # total number of points (by user)
    'min_t_n_pts': [r_trajectory_noisefiltered_pts_count_u.pts_nf.min()],
    'max_t_n_pts': [r_trajectory_noisefiltered_pts_count_u.pts_nf.max()],
    'mean_t_n_pts': [r_trajectory_noisefiltered_pts_count_u.pts_nf.mean()], 
    'median_t_n_pts': [r_trajectory_noisefiltered_pts_count_u.pts_nf.median()], 
    'stdv_t_n_pts': [r_trajectory_noisefiltered_pts_count_u.pts_nf.std()],
    # radius of gyration (by user)
    'min_r_gyr': [rg_df.radius_of_gyration.min()],
    'max_r_gyr': [rg_df.radius_of_gyration.max()],
    'mean_r_gyr': [rg_df.radius_of_gyration.mean()], 
    'median_r_gyr': [rg_df.radius_of_gyration.median()], 
    'stdv_r_gyr': [rg_df.radius_of_gyration.std()]}
    )

c_a_df = pd.DataFrame(
    {'method': ['cloaked all'], 
    # total number of points
    'min_t_n_pts': [df_cloaking_a_pts_count_u.pts_cloaking_a.min()],
    'max_t_n_pts': [df_cloaking_a_pts_count_u.pts_cloaking_a.max()],
    'mean_t_n_pts': [df_cloaking_a_pts_count_u.pts_cloaking_a.mean()], 
    'median_t_n_pts': [df_cloaking_a_pts_count_u.pts_cloaking_a.median()], 
    'stdv_t_n_pts': [df_cloaking_a_pts_count_u.pts_cloaking_a.std()],
    # number of points lost
    'min_n_pts_lst': [df_cloaked.lst_pts_cloaking_a.min()],
    'max_n_pts_lst': [df_cloaked.lst_pts_cloaking_a.max()],
    'mean_n_pts_lst': [df_cloaked.lst_pts_cloaking_a.mean()], 
    'median_n_pts_lst': [df_cloaked.lst_pts_cloaking_a.median()], 
    'stdv_n_pts_lst': [df_cloaked.lst_pts_cloaking_a.std()],
    # percentage of points lost
    'min_per_pts_lst': [df_cloaked.per_lst_pts_cloaking_a.min()],
    'max_per_pts_lst': [df_cloaked.per_lst_pts_cloaking_a.max()],
    'mean_per_pts_lst': [df_cloaked.per_lst_pts_cloaking_a.mean()], 
    'median_per_pts_lst': [df_cloaked.per_lst_pts_cloaking_a.median()], 
    'stdv_per_pts_lst': [df_cloaked.per_lst_pts_cloaking_a.std()],
    # radius of gyration
    'min_r_gyr': [rg_cloaked_all_df.radius_of_gyration.min()],
    'max_r_gyr': [rg_cloaked_all_df.radius_of_gyration.max()],
    'mean_r_gyr': [rg_cloaked_all_df.radius_of_gyration.mean()], 
    'median_r_gyr': [rg_cloaked_all_df.radius_of_gyration.median()], 
    'stdv_r_gyr': [rg_cloaked_all_df.radius_of_gyration.std()]
    }
    )



df_metrics = pd.concat([nf_df, c_a_df])
df_metrics



#%% CLOAKING: top 5

r_trajectory_sig.rank_5050.unique()
#%%  create list of top 5 
# removing rank 999 
r_trajectory_sig_top5 = r_trajectory_sig.loc[r_trajectory_sig['rank_5050'] != 9.99e+02 ]
# list of points to remove
list_top5_clustered_points = r_trajectory_sig_top5['point_id'].values.tolist() 
print('number of points in list: ', len(list_top5_clustered_points)) # 21462, before: 21,486 = -24 points

#%% CLOAKING tdf of top5 
print('number of points before cloaking: ', tdf.shape[0] )
tdf_nf_cloaked_top5 = tdf[~tdf.point_id.isin(list_top5_clustered_points)]
print('number of points after cloaking top 5: ', tdf_nf_cloaked_top5.shape[0])
print('total number of points lost: ', tdf.shape[0] - tdf_nf_cloaked_top5.shape[0]) # 22377


#%% 3.1) radius of gryation after cloaking
rg_cloaked_top5_df = radius_of_gyration(tdf_nf_cloaked_top5)
rg_cloaked_top5_df

#%%
# 3.2) number of points by user after cloaking
df_cloaking_top5_pts_count_u = tdf_nf_cloaked_top5.groupby(['uid']).size().reset_index(name='pts_cloaking_top5')
df_cloaking_top5_pts_count_u

#%% 4) merge df and calculate number of points lost

df_cloaked = pd.merge(df_cloaked, df_cloaking_top5_pts_count_u, on = ['uid', 'uid'], how = 'outer') # based on user
df_cloaked['lst_pts_cloaking_top5'] = df_cloaked.pts_nf - df_cloaked.pts_cloaking_top5
df_cloaked['per_lst_pts_cloaking_top5'] = 100-(df_cloaked.pts_cloaking_top5 / df_cloaked.pts_nf *100)

df_cloaked 

#%%
c_top5_df = pd.DataFrame(
    {'method': ['cloaked top 5'], 
    # total number of points
    'min_t_n_pts': [df_cloaking_top5_pts_count_u.pts_cloaking_top5.min()],
    'max_t_n_pts': [df_cloaking_top5_pts_count_u.pts_cloaking_top5.max()],
    'mean_t_n_pts': [df_cloaking_top5_pts_count_u.pts_cloaking_top5.mean()], 
    'median_t_n_pts': [df_cloaking_top5_pts_count_u.pts_cloaking_top5.median()], 
    'stdv_t_n_pts': [df_cloaking_top5_pts_count_u.pts_cloaking_top5.std()],
    # number of points lost
    'min_n_pts_lst': [df_cloaked.lst_pts_cloaking_top5.min()],
    'max_n_pts_lst': [df_cloaked.lst_pts_cloaking_top5.max()],
    'mean_n_pts_lst': [df_cloaked.lst_pts_cloaking_top5.mean()], 
    'median_n_pts_lst': [df_cloaked.lst_pts_cloaking_top5.median()], 
    'stdv_n_pts_lst': [df_cloaked.lst_pts_cloaking_top5.std()],
    # percentage of points lost
    'min_per_pts_lst': [df_cloaked.per_lst_pts_cloaking_top5.min()],
    'max_per_pts_lst': [df_cloaked.per_lst_pts_cloaking_top5.max()],
    'mean_per_pts_lst': [df_cloaked.per_lst_pts_cloaking_top5.mean()], 
    'median_per_pts_lst': [df_cloaked.per_lst_pts_cloaking_top5.median()], 
    'stdv_per_pts_lst': [df_cloaked.per_lst_pts_cloaking_top5.std()],
    # radius of gyration
    'min_r_gyr': [rg_cloaked_top5_df.radius_of_gyration.min()],
    'max_r_gyr': [rg_cloaked_top5_df.radius_of_gyration.max()],
    'mean_r_gyr': [rg_cloaked_top5_df.radius_of_gyration.mean()], 
    'median_r_gyr': [rg_cloaked_top5_df.radius_of_gyration.median()], 
    'stdv_r_gyr': [rg_cloaked_top5_df.radius_of_gyration.std()]
    }
    )



df_metrics = pd.concat([nf_df, c_a_df, c_top5_df])
df_metrics




#%% CLOAKING: top 2
# keeping ranks <= 2
r_trajectory_sig_top2 = r_trajectory_sig.loc[r_trajectory_sig['rank_5050'] <= 2 ]
# list of points to remove
list_top2_clustered_points = r_trajectory_sig_top2['point_id'].values.tolist() 
print('number of points in list: ', len(list_top2_clustered_points)) # 20134, top5: 21462, before: 21,486 = -24 points, - 1352

#%% CLOAKING tdf of top2 
print('number of points before cloaking: ', tdf.shape[0] )
tdf_nf_cloaked_top2 = tdf[~tdf.point_id.isin(list_top2_clustered_points)]
print('number of points after cloaking top 5: ', tdf_nf_cloaked_top2.shape[0])
print('total number of points lost: ', tdf.shape[0] - tdf_nf_cloaked_top2.shape[0]) # 21036


#%% 3.1) radius of gryation after cloaking
rg_cloaked_top2_df = radius_of_gyration(tdf_nf_cloaked_top2)
rg_cloaked_top2_df

#%%
# 3.2) number of points by user after cloaking
df_cloaking_top2_pts_count_u = tdf_nf_cloaked_top2.groupby(['uid']).size().reset_index(name='pts_cloaking_top2')
df_cloaking_top2_pts_count_u

#%% 4) merge df and calculate number of points lost

df_cloaked = pd.merge(df_cloaked, df_cloaking_top2_pts_count_u, on = ['uid', 'uid'], how = 'outer') # based on user
df_cloaked['lst_pts_cloaking_top2'] = df_cloaked.pts_nf - df_cloaked.pts_cloaking_top2
df_cloaked['per_lst_pts_cloaking_top2'] = 100-(df_cloaked.pts_cloaking_top2 / df_cloaked.pts_nf *100)

df_cloaked 

#%%
c_top2_df = pd.DataFrame(
    {'method': ['cloaked top 2'], 
    # total number of points
    'min_t_n_pts': [df_cloaking_top2_pts_count_u.pts_cloaking_top2.min()],
    'max_t_n_pts': [df_cloaking_top2_pts_count_u.pts_cloaking_top2.max()],
    'mean_t_n_pts': [df_cloaking_top2_pts_count_u.pts_cloaking_top2.mean()], 
    'median_t_n_pts': [df_cloaking_top2_pts_count_u.pts_cloaking_top2.median()], 
    'stdv_t_n_pts': [df_cloaking_top2_pts_count_u.pts_cloaking_top2.std()],
    # number of points lost
    'min_n_pts_lst': [df_cloaked.lst_pts_cloaking_top2.min()],
    'max_n_pts_lst': [df_cloaked.lst_pts_cloaking_top2.max()],
    'mean_n_pts_lst': [df_cloaked.lst_pts_cloaking_top2.mean()], 
    'median_n_pts_lst': [df_cloaked.lst_pts_cloaking_top2.median()], 
    'stdv_n_pts_lst': [df_cloaked.lst_pts_cloaking_top2.std()],
    # percentage of points lost
    'min_per_pts_lst': [df_cloaked.lst_pts_cloaking_top2.min()],
    'max_per_pts_lst': [df_cloaked.lst_pts_cloaking_top2.max()],
    'mean_per_pts_lst': [df_cloaked.lst_pts_cloaking_top2.mean()], 
    'median_per_pts_lst': [df_cloaked.lst_pts_cloaking_top2.median()], 
    'stdv_per_pts_lst': [df_cloaked.lst_pts_cloaking_top2.std()],
    # radius of gyration
    'min_r_gyr': [rg_cloaked_top2_df.radius_of_gyration.min()],
    'max_r_gyr': [rg_cloaked_top2_df.radius_of_gyration.max()],
    'mean_r_gyr': [rg_cloaked_top2_df.radius_of_gyration.mean()], 
    'median_r_gyr': [rg_cloaked_top2_df.radius_of_gyration.median()], 
    'stdv_r_gyr': [rg_cloaked_top2_df.radius_of_gyration.std()]
    }
    )



df_metrics = pd.concat([nf_df, c_a_df, c_top5_df, c_top2_df])
df_metrics


#%%
df_metrics.to_csv('Output/Masking/Cloaking/Cloaking_metrics.csv', index=False)  






#%%% scatterplots
# radius of gyration before and after cloaking
# combine df for rg

rg_df_ = rg_df.rename(columns={'radius_of_gyration': 'nf_radius_of_gyration'})
rg_cloaked_all_df_ = rg_cloaked_all_df.rename(columns={'radius_of_gyration': 'all_radius_of_gyration'})
rg_cloaked_top5_df_ = rg_cloaked_top5_df.rename(columns={'radius_of_gyration': 'top5_radius_of_gyration'})
rg_cloaked_top2_df_ = rg_cloaked_top2_df.rename(columns={'radius_of_gyration': 'top2_radius_of_gyration'})

#%%
rg_cloaking = pd.merge(pd.merge(pd.merge(rg_df_, rg_cloaked_all_df_, on='uid'), rg_cloaked_top5_df_, on='uid'), rg_cloaked_top2_df_, on='uid')
rg_cloaking

#%%
plt.scatter(rg_cloaking.top2_radius_of_gyration, rg_cloaking.nf_radius_of_gyration)

plt.title('raidus of gyration before cloaking vs after cloaking')
plt.xlabel('radius of gyration after cloaking top 2')
plt.ylabel('radius of gyration')

plt.show()

#%%
plt.scatter(rg_cloaking.top5_radius_of_gyration, rg_cloaking.nf_radius_of_gyration)

plt.title('raidus of gyration before cloaking vs after cloaking')
plt.xlabel('radius of gyration after cloaking top 5')
plt.ylabel('radius of gyration')

plt.show()

#%%
plt.scatter(rg_cloaking.all_radius_of_gyration, rg_cloaking.nf_radius_of_gyration)

plt.title('raidus of gyration before cloaking vs after cloaking')
plt.xlabel('radius of gyration after cloaking all potentially significant points')
plt.ylabel('radius of gyration')

plt.show()


#%% radius of gyration vs information loss
# rg_cloaking # combined radius of gyration
# df_cloaked # % information loss
df_cloaked_rg = pd.merge(df_cloaked, rg_cloaking, on='uid')# merge dfs
df_cloaked_rg


#%%
plt.scatter(df_cloaked_rg.per_lst_pts_cloaking_top2, df_cloaked_rg.nf_radius_of_gyration)

plt.title('raidus of gyration before cloaking vs information loss')
plt.xlabel('information loss after cloaking top 2')
plt.ylabel('radius of gyration')

plt.show()

#%%
plt.scatter(df_cloaked_rg.per_lst_pts_cloaking_top5, df_cloaked_rg.nf_radius_of_gyration)

plt.title('raidus of gyration before cloaking vs information loss')
plt.xlabel('information loss after cloaking top 5')
plt.ylabel('radius of gyration')

plt.show()

#%%
plt.scatter(df_cloaked_rg.per_lst_pts_cloaking_a, df_cloaked_rg.nf_radius_of_gyration)

plt.title('raidus of gyration before cloaking vs information loss')
plt.xlabel('information loss after cloaking all potentially significant points')
plt.ylabel('radius of gyration')

plt.show()
