#%% import packages and set working directory
import os
import pandas as pd 
import geopandas as gpd
#scikit-mobility 1.3.1 requires geopandas<0.11.0,>=0.10.2, but you have geopandas 0.13.2 which is incompatible.
import numpy as np

import seaborn as sns

import maskmypy
from maskmypy import Donut

import skmob
from skmob.measures.individual import radius_of_gyration




# set working directory
os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.getcwd()

# %% load data
r_trajectory_sig = pd.read_csv('Output/Clustering/SensitivePoints/trajectory_significant_A_20_28_04.csv') 
r_trajectory_noisefiltered = pd.read_csv('Output/Clustering/NoiseFiltering/A_20_28_04_descriptivestatistics_binstimedifference_top250_ftdf_150kmh.csv') 


# prep data: need for point_ids
# need for point_id
r_trajectory_sig['point_id'] = r_trajectory_sig['uid'] + '_' + r_trajectory_sig['unix_timestamp'].astype(str)
r_trajectory_noisefiltered['point_id'] = r_trajectory_noisefiltered['uid'] + '_' + r_trajectory_noisefiltered['unix_timestamp'].astype(str)

#%%
print('number of points in noise filtered sample: ', r_trajectory_noisefiltered.shape[0]) #2,754,119 
print('number of users in noise filtered sample: ', r_trajectory_noisefiltered.uid.nunique()) # 1,500

print('number of points in significant sample: ', r_trajectory_sig.shape[0])  #21,486  
print('number of users in signficant sample: ', r_trajectory_sig.uid.nunique()) # 1,500
#%%
#trajectories = pd.merge(r_trajectory_noisefiltered, r_trajectory_sig, how= 'outer')
#trajectories.head()
#%%
#print('number of points in sample: ', trajectories.shape[0])  #  2,775,407 - more points than in noise filted sample
#print('number of users in sample: ', trajectories.uid.nunique()) # 1,500
#trajectories.columns


#%% minimise both data frames to the most important columns
sig = r_trajectory_sig[['point_id', 'cluster', 'cluster_id', 'centroid', 'centroid_lng', 'centroid_lat', 'leaving_datetime_dt', 
        'day_night', 'rerank_points', 'rank_points', 'cluster_day_night_count', 'n_pntsclstr', 'night_points', 'stop_duration',
        'stop_duration_s', 'rerank_time', 'rank_time', 'cluster_day_night_time', 'stop_duration_s_cluster_time_rank', 'night_time', 'rank_5050']].copy()
trajectories = pd.merge(r_trajectory_noisefiltered, sig, on='point_id', how = 'outer')
print('number of points in sample: ', trajectories.shape[0])  #  2,754,119 - same number of points as in noise filtered sample
print('number of users in sample: ', trajectories.uid.nunique()) # 1,500
trajectories.head()


#%% create gdf
trajectories_gdf = gpd.GeoDataFrame(trajectories, geometry=gpd.points_from_xy(trajectories.lng, trajectories.lat))
trajectories_gdf = trajectories_gdf.set_crs(2193, allow_override=True) #2193 FOR METERS
print(trajectories_gdf.crs)
#%%
trajectories_gdf.head()

#%% 
trajectories_gdf['datetime_nz_dt'] = pd.to_datetime(trajectories_gdf['datetime'])
trajectories_gdf.dtypes

#%% crashes kernel
#trajectories_tdf = skmob.TrajDataFrame(trajectories, latitude='lat', longitude='lng', datetime='datetime_nz_dt', user_id='uid')





#%%
# Computes the distance (in kilometers) travelled straight line by a set of individuals in a TrajDataFrame.
# The input TrajDataFrame must be sorted in ascending order by datetime.
trajectories_gdf_dts = trajectories_gdf.sort_values(['uid','datetime_nz_dt'], ascending=True) 
trajectories_gdf_dts
#%%
trajectories_gdf_dts_length = skmob.measures.individual.distance_straight_line(trajectories_gdf_dts, show_progress=True)
trajectories_gdf_dts_length.head()
#%%
trajectories_gdf_dts_length=trajectories_gdf_dts_length.rename(columns={'distance_straight_line':'uid_distance_straight_line_km'})
trajectories_gdf_dts_length
#%%
print('max distance by a user in m: ', trajectories_gdf_dts_length['uid_distance_straight_line_km'].max()) # 2409 km
print('min distance by a user in m: ', trajectories_gdf_dts_length['uid_distance_straight_line_km'].min()) # 0.001 km = 1m
print('mean distance by a user in m: ', trajectories_gdf_dts_length['uid_distance_straight_line_km'].mean()) # 139 km
print('median distance by a user in m: ', trajectories_gdf_dts_length['uid_distance_straight_line_km'].median()) # 57 km
print('stdv distance by a user in m: ', trajectories_gdf_dts_length['uid_distance_straight_line_km'].std()) # 209 km
trajectories_gdf_dts_length.hist()

#%%
import matplotlib.pyplot as plt
from matplotlib import rcParams
#import seaborn as sns

plt.style.use("ggplot")
rcParams['figure.figsize'] = (12, 6)

#bins = [0, 9, 15, 60, 180, 300, 600, 900, 1800, 15000]
trajectories_gdf_dts_length['uid_distance_straight_line_km'].hist() #bins=bins)
plt.title("Distribution of Straight line distances by user")
plt.xlabel("distance in km")
#plt.xticks(bins)
plt.ylabel("Frequency")
#plt.xlim(0,600) # setting limits for counts / not including outliers
#plt.ylim(0,4000) # setting limits for counts / not including outliers
plt.show()

#%%
bins = [0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 75, 100, 250, 500, 1000, 1500, 2000, 2500]
trajectories_gdf_dts_length['uid_distance_straight_line_km'].hist(bins=bins)
plt.title("Distribution of Straight line distances by user")
plt.xlabel("distance in km")
plt.xticks(bins)
plt.ylabel("Frequency")
plt.xlim(0,50) # setting limits for counts / not including outliers
plt.show()

#%%
#%%
bins = [0,1,2,3,4,5,6,7,8,9,10, 2500]
trajectories_gdf_dts_length['uid_distance_straight_line_km'].hist(bins=bins)
plt.title("Distribution of Straight line distances by user")
plt.xlabel("distance in km")
plt.xticks(bins)
plt.ylabel("Frequency")
plt.xlim(0,10) # setting limits for counts / not including outliers
plt.ylim(0,50) # setting limits for counts / not including outliers
plt.show()

#%% join to df
trajectories_gdf_tdist = pd.merge(trajectories_gdf, trajectories_gdf_dts_length, on= 'uid')
trajectories_gdf_tdist
#%% df with info on user level only, not point level
trajectories_gdf_tdist_u = trajectories_gdf_tdist.drop_duplicates('uid')
trajectories_gdf_tdist_u

#%%
trajectories_gdf_tdist_u.median_time_diff_s_id

#%% scatterplot: time interval vs distance
#plt.scatter(x= trajectories_gdf_tdist_u['uid_distance_straight_line_km'], y= trajectories_gdf_tdist_u['median_time_diff_s_id'], alpha=0.5)
plt.scatter(x= trajectories_gdf_tdist_u['median_time_diff_s_id'], y= trajectories_gdf_tdist_u['uid_distance_straight_line_km'], alpha=0.5)
plt.title('median sampling rate vs straight line distane')
#plt.xlabel('straight line distance in km by user')
#plt.ylabel('median sampling rate in seconds by user')
plt.ylabel('straight line distance in km by user')
plt.xlabel('median sampling rate in seconds by user')
plt.show()
#%%
from scipy import stats
pr = stats.pearsonr(trajectories_gdf_tdist_u['median_time_diff_s_id'], trajectories_gdf_tdist_u['uid_distance_straight_line_km'])
print(pr)
format(float('4.268336442527812e-06'), 'f')



#%%
trajectories_gdf_tdist = pd.read_csv('Output/Filtering/Trajectories_AddintionalInfo_A_20_28_04.csv') 
print('minimum trajectory length in km', trajectories_gdf_tdist.uid_distance_straight_line_km.min())
trajectories_gdf_tdist.head()

#%% remove trajectories under 500m length
trajectories_gdf_tdist_o500m = trajectories_gdf_tdist.loc[trajectories_gdf_tdist['uid_distance_straight_line_km'] >= 0.5] # 2,740,888 trajectory points
print('minimum trajectory length in km', trajectories_gdf_tdist_o500m.uid_distance_straight_line_km.min()) # 0.5 km
print('maximum trajectory length in km', trajectories_gdf_tdist_o500m.uid_distance_straight_line_km.max()) # 2,410 km
print('mean trajectory length in km', trajectories_gdf_tdist_o500m.uid_distance_straight_line_km.mean()) # 175 km
print('median trajectory length in km', trajectories_gdf_tdist_o500m.uid_distance_straight_line_km.median()) # 77 km
print('number of users', trajectories_gdf_tdist_o500m.uid.nunique()) # 1,487 
print('number of users lost ', trajectories_gdf_tdist.uid.nunique() - trajectories_gdf_tdist_o500m.uid.nunique()) # 13
print('number of points lost ', trajectories_gdf_tdist.shape[0]-trajectories_gdf_tdist_o500m.shape[0]) # 13,231

trajectories_gdf_tdist_o500m.head()


#%% adding a column to distinguish between trajectories with a median sampling rate under/above 60 seconds
trajectories_gdf_tdist_o500m['median_sampling_rate_s'] = np.where(trajectories_gdf_tdist_o500m['median_time_diff_s_id'] <= 60, '<= 60 sec', '> 60 sec')
print(trajectories_gdf_tdist_o500m.median_sampling_rate_s.unique())
trajectories_gdf_tdist_o500m.head()



#%% identify origin and destination points
trajectories_gdf_tdist['origin'] = trajectories_gdf_tdist.duplicated(subset=['tid'], keep='first') # the first occurance of a value is unique, aka the first occurence is not duplicated = False
trajectories_gdf_tdist['destination'] = trajectories_gdf_tdist.duplicated(subset=['tid'], keep='last') # the last occurance of a value is unique, aka the last ocurence is not duplicated = False

# check if destination and origin are ranked as significant
trajectories_gdf_tdist['origin_destination'] = np.where(trajectories_gdf_tdist['origin'] == False, 'origin', 
                                                        np.where(trajectories_gdf_tdist['destination'] == False, 'destination', 
                                                        np.nan))

trajectories_gdf_tdist_ranked = trajectories_gdf_tdist[trajectories_gdf_tdist['rank_5050'].notnull()]
trajectories_gdf_tdist_ranked.origin_destination.unique()


#%%
trajectories_gdf_tdist = trajectories_gdf_tdist.drop(columns=['destination', 'origin'])
trajectories_gdf_tdist.head()

#%%
trajectories_gdf_tdist.to_csv('Output/Filtering/Trajectories_AddintionalInfo_A_20_28_04.csv', index=False)  

#%%
