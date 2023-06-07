#%% import packages and set working directory
import os
import pandas as pd 
import geopandas as gpd
import matplotlib.pyplot as plt

import maskmypy
from maskmypy import Donut


# set working directory
os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.getcwd()

# %% load data
r_trajectory_sig = pd.read_csv('Output/Clustering/SensitivePoints/trajectory_significant_A_20_28_04.csv') 
r_trajectory_noisefiltered = pd.read_csv('Output/Clustering/NoiseFiltering/A_20_28_04_descriptivestatistics_binstimedifference_top250_ftdf_150kmh.csv') 

#%%
df_metrics = pd.read_csv('Output/Masking/Cloaking/Cloaking_metrics.csv')  
df_metrics

#%% prep data: need for point_ids
# need for point_id
r_trajectory_sig['point_id'] = r_trajectory_sig['uid'] + '_' + r_trajectory_sig['unix_timestamp'].astype(str)
r_trajectory_noisefiltered['point_id'] = r_trajectory_noisefiltered['uid'] + '_' + r_trajectory_noisefiltered['unix_timestamp'].astype(str)

# list of points to remove
list_all_clustered_points = r_trajectory_sig['point_id'].values.tolist() 
print('number of points in list: ', len(list_all_clustered_points)) # 21,486

#  create list of top 5 
# removing rank 999 
r_trajectory_sig_top5 = r_trajectory_sig.loc[r_trajectory_sig['rank_5050'] != 9.99e+02 ]
# list of points to remove
list_top5_clustered_points = r_trajectory_sig_top5['point_id'].values.tolist() 
print('number of points in list: ', len(list_top5_clustered_points)) # 21462, before: 21,486 = -24 points

# keeping ranks <= 2
r_trajectory_sig_top2 = r_trajectory_sig.loc[r_trajectory_sig['rank_5050'] <= 2 ]
# list of points to remove
list_top2_clustered_points = r_trajectory_sig_top2['point_id'].values.tolist() 
print('number of points in list: ', len(list_top2_clustered_points)) # 20134, top5: 21462, before: 21,486 = -24 points, - 1352


# %%
r_trajectory_sig.dtypes
#%%
gdf = gpd.GeoDataFrame(
    r_trajectory_sig, geometry=gpd.points_from_xy(r_trajectory_sig.lng, r_trajectory_sig.lat))

gdf = gdf.set_crs(4167, allow_override=True)
print(gdf.crs)
gdf.head()



#%% 

#%%
#1∘ of latitude is 10,000/90=111 kilometers, and 0.001∘=0.111 kilometers or 111 meters
# 222 meters = 0.002

#%% all sensitive points
donutmask_200m = Donut(
    gdf, # Name of the sensitive geodataframe
    max_distance=0.002, # The maximum possible distance that points are displaced
    donut_ratio=0.5, # The ratio used to define the minimum distance points are displaced
    distribution='uniform', # The distribution to use when displacing points. Other options include 'gaussian' and 'areal'. 'Areal' distribution means points are more likely to be displaced further within the range.
    #container=container # Optional, a geodataframe used to ensure that points do not leave a particular area.
)

donutmask_200m.execute()
donutmask_200m = donutmask_200m.masked
donutmask_200m
#%%
donutmask_200m.geometry
#%%
donutmask_200m['donut_geom']= donutmask_200m['geometry']
donutmask_200m['lon_d'] = donutmask_200m.donut_geom.x
donutmask_200m['lat_d'] = donutmask_200m.donut_geom.y
donutmask_200m

#%%
gdf_geom = gdf[['point_id', 'geometry']].copy()
gdf_geom = gdf_geom.rename(columns={'geometry':'raw_geometry'})
gdf_geom['lon_r'] = gdf_geom.raw_geometry.x
gdf_geom['lat_r'] = gdf_geom.raw_geometry.y
gdf_geom.head()


#%% merge
donutmask_200m_geom = pd.merge(donutmask_200m, gdf_geom, on='point_id')
donutmask_200m_geom

#%% calculate distance between raw and masked points
#%% haversine distance
# https://stackoverflow.com/questions/66296081/how-to-pass-columns-in-two-data-frames-to-haversine-function
# Feb 20, 2021 j-i-l

#import pandas as pd
#import numpy as np

def haversine_array(lon1, lat1, lon2, lat2):
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees)
    """
    # convert decimal degrees to radians 
    lon1, lat1, lon2, lat2 = map(lambda x: x/360.*(2*np.pi), [lon1, lat1, lon2, lat2])
    # haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = np.sin(dlat/2)**2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon/2)**2
    c = 2 * np.arcsin(np.sqrt(a)) 
    km = 6367 * c
    return km

#%% calculate haversine distance
lon1 = donutmask_200m_geom['lon_d'].astype(float)
lat1 = donutmask_200m_geom['lat_d'].astype(float)
lon2 = donutmask_200m_geom['lon_r'].astype(float)
lat2 = donutmask_200m_geom['lat_r'].astype(float)

donutmask_200m_geom['haversine_dist_km'] = haversine_array(lon1, lat1, lon2, lat2)
donutmask_200m_geom['haversine_dist_m'] = donutmask_200m_geom['haversine_dist_km'] * 1000
donutmask_200m_geom.head()



#%% by user, get min, max etc of point difference
#%%
#donutmask_200m_geom.groupby(['uid']).min()
# TypeError: cannot perform min with type geometry
donutmask_200m_geom_metrics_ = donutmask_200m_geom[['uid', 'haversine_dist_m']].copy()
donutmask_200m_geom_metrics = donutmask_200m_geom_metrics_.groupby('uid').agg({'haversine_dist_m': ['min', 'max', 'mean', 'median', 'std']})

donutmask_200m_geom_metrics = donutmask_200m_geom_metrics.droplevel(0, axis=1) 
donutmask_200m_geom_metrics = donutmask_200m_geom_metrics.reset_index()
donutmask_200m_geom_metrics



#%% join displaced points back to df
# 1) remove significant points from df
# keep the points that are not in the list
r_trajectory_noisefiltered_i_sig = r_trajectory_noisefiltered
r_trajectory_noisefiltered_i_sig['significane_all'] = r_trajectory_noisefiltered_i_sig.point_id.isin(list_all_clustered_points) # False = not in list
r_trajectory_noisefiltered_no_sig = r_trajectory_noisefiltered_i_sig.loc[r_trajectory_noisefiltered_i_sig['significane_all'] == False]
print('number of trajectory points before donut masking', r_trajectory_noisefiltered.shape[0]) # 275,4119
print('number of points removed to be displaced: ', r_trajectory_noisefiltered.shape[0] - r_trajectory_noisefiltered_no_sig.shape[0]) # 22,401

# 2) add displaced significnat points to df/ add new geometry


#%%
donutmask_200m_geom # 21,486 - lost some points, probably clusters ranked 999 --> these points should not be removed from df // used unfiltered sig df to displace points

#%%
r_trajectory_noisefiltered_no_sig.head() # 21 columns
#%%
donutmask_200m_geom.head() # 53 columns

#%%
print(donutmask_200m_geom.dtypes)
print(r_trajectory_noisefiltered.dtypes)

#%%
r_trajectory_noisefiltered_displaced_200 = pd.concat([r_trajectory_noisefiltered_no_sig, donutmask_200m_geom]) 
print('total number of points of noise filtered data: ', r_trajectory_noisefiltered.shape[0]) # 2,754,119 points 
print('total number of points after donut masking: ', r_trajectory_noisefiltered_displaced_200.shape[0]) # 2,753,204 points 
print('unexpected difference: ', r_trajectory_noisefiltered.shape[0] - r_trajectory_noisefiltered_displaced_200.shape[0] ) # 915
r_trajectory_noisefiltered_displaced_200.head() 

#%% total number of points after donut masking
donutmask_200m_pts_count_u = r_trajectory_noisefiltered_displaced_200.groupby(['uid']).size().reset_index(name='pts_donut_a_200')
donutmask_200m_pts_count_u
#donutmask_200m_pts_count_u.pts_donut_a_200.min()

#%% total number of points before donut masking
r_trajectory_noisefiltered_count_u = r_trajectory_noisefiltered.groupby(['uid']).size().reset_index(name='pts_nf')
r_trajectory_noisefiltered_count_u
#%% merge counts before and after masking
donutmask_200m_pts_u_counts = pd.merge(r_trajectory_noisefiltered_count_u, donutmask_200m_pts_count_u, on='uid')
donutmask_200m_pts_u_counts
#%% calculate number of points lost
donutmask_200m_pts_u_counts['lst_pts_donut_a_200'] = donutmask_200m_pts_u_counts['pts_nf'] - donutmask_200m_pts_u_counts['pts_donut_a_200']
donutmask_200m_pts_u_counts.lst_pts_donut_a_200.unique() # SHOULD BE 0

#%% number of points lost in %
donutmask_200m_pts_u_counts['per_lst_ts_donut_a_200'] = 100 - (donutmask_200m_pts_u_counts['lst_pts_donut_a_200'] / donutmask_200m_pts_u_counts['pts_nf'] *100)
donutmask_200m_pts_u_counts






#%%
r_trajectory_noisefiltered_displaced_200.to_csv('Output/Masking/Donut/Donut_a_200m.csv', index=False)  

#%% radius of gyration in skmob
import os
import pandas as pd
import geopandas as gpd

import skmob
from skmob.measures.individual import radius_of_gyration

# set working directory
os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.getcwd()

r_trajectory_noisefiltered_displaced_200 = pd.read_csv('Output/Masking/Donut/Donut_a_200m.csv')
r_trajectory_noisefiltered = pd.read_csv('Output/Clustering/NoiseFiltering/A_20_28_04_descriptivestatistics_binstimedifference_top250_ftdf_150kmh.csv') 

#%% add point id
r_trajectory_noisefiltered_displaced_200['point_id'] = r_trajectory_noisefiltered_displaced_200['uid'] + '_' + r_trajectory_noisefiltered_displaced_200['unix_timestamp'].astype(str)
r_trajectory_noisefiltered['point_id'] = r_trajectory_noisefiltered['uid'] + '_' + r_trajectory_noisefiltered['unix_timestamp'].astype(str)

#%%
# 1.1) radius of gyration before masking
tdf = skmob.TrajDataFrame(r_trajectory_noisefiltered, latitude='lat', longitude='lng', datetime='datetime', user_id='uid')
rg_df = radius_of_gyration(tdf)
rg_df
#%%
# 1.1) radius of gyration after masking
# lat and lng columns must be the same for raw and displaced points
# keep displaced lat lng for dicplaced points
r_trajectory_noisefiltered_displaced_200['lat_c'] = r_trajectory_noisefiltered_displaced_200['lat_d']
r_trajectory_noisefiltered_displaced_200['lng_c'] = r_trajectory_noisefiltered_displaced_200['lon_d']
# keep raw lat lng for raw points
r_trajectory_noisefiltered_displaced_200['lat_c']  = r_trajectory_noisefiltered_displaced_200['lat_c'].fillna(r_trajectory_noisefiltered_displaced_200['lat'])
r_trajectory_noisefiltered_displaced_200['lng_c'] = r_trajectory_noisefiltered_displaced_200['lng_c'].fillna(r_trajectory_noisefiltered_displaced_200['lng'])
r_trajectory_noisefiltered_displaced_200

#%%
r_trajectory_noisefiltered_displaced_200.head()
#%% caclulate radius of gyration

#dtdf = skmob.TrajDataFrame(r_trajectory_noisefiltered_displaced_200, latitude='lat_c', longitude='lng_c', datetime='datetime_nz_dt', user_id='uid')
#dtdf # crashes kernel

# add lat_c and lng_c to tdf based on pointid
# short df 
r_trajectory_noisefiltered_displaced_200_latng = r_trajectory_noisefiltered_displaced_200[['uid','datetime_nz_dt', 'point_id', 'lat_c', 'lng_c']].copy()
r_trajectory_noisefiltered_displaced_200_latng
#%%
dtdf = skmob.TrajDataFrame(r_trajectory_noisefiltered_displaced_200_latng, latitude='lat_c', longitude='lng_c', datetime='datetime_nz_dt', user_id='uid')
#%%
d_rg_df = radius_of_gyration(dtdf)
d_rg_df



#%%
d_a_200_df = pd.DataFrame(
    {'method': ['donut 222m all'], 
    # total number of points
    'min_t_n_pts': [donutmask_200m_pts_u_counts.pts_donut_a_200.min()],
    'max_t_n_pts': [donutmask_200m_pts_u_counts.pts_donut_a_200.max()],
    'mean_t_n_pts': [donutmask_200m_pts_u_counts.pts_donut_a_200.mean()], 
    'median_t_n_pts': [donutmask_200m_pts_u_counts.pts_donut_a_200.median()], 
    'stdv_t_n_pts': [donutmask_200m_pts_u_counts.pts_donut_a_200.std()],
    # number of points lost - SHOULD BE 0
    'min_n_pts_lst': [donutmask_200m_pts_u_counts.lst_pts_donut_a_200.min()],
    'max_n_pts_lst': [donutmask_200m_pts_u_counts.lst_pts_donut_a_200.max()],
    'mean_n_pts_lst': [donutmask_200m_pts_u_counts.lst_pts_donut_a_200.mean()], 
    'median_n_pts_lst': [donutmask_200m_pts_u_counts.lst_pts_donut_a_200.median()], 
    'stdv_n_pts_lst': [donutmask_200m_pts_u_counts.lst_pts_donut_a_200.std()],
    # percentage of points remained in df (based on number of points, not displacement)
    'min_per_pts_lst': [donutmask_200m_pts_u_counts.per_lst_ts_donut_a_200.min()],
    'max_per_pts_lst': [donutmask_200m_pts_u_counts.per_lst_ts_donut_a_200.max()],
    'mean_per_pts_lst': [donutmask_200m_pts_u_counts.per_lst_ts_donut_a_200.mean()], 
    'median_per_pts_lst': [donutmask_200m_pts_u_counts.per_lst_ts_donut_a_200.median()], 
    'stdv_per_pts_lst': [donutmask_200m_pts_u_counts.per_lst_ts_donut_a_200.std()],
    # radius of gyration
    #'min_r_gyr': [d_rg_df.radius_of_gyration.min()],
    #'max_r_gyr': [d_rg_df.radius_of_gyration.max()],
    #'mean_r_gyr': [d_rg_df.radius_of_gyration.mean()], 
    #'median_r_gyr': [d_rg_df.radius_of_gyration.median()], 
    #'stdv_r_gyr': [d_rg_df.radius_of_gyration.std()],
    # haversince distance
    'min_h_dist_m': [donutmask_200m_geom_metrics['min'].min()],
    'max_h_dist_m': [donutmask_200m_geom_metrics['max'].max()],
    'mean_h_dist_m': [donutmask_200m_geom['haversine_dist_m'].mean()], 
    'median_h_dist_m': [donutmask_200m_geom['haversine_dist_m'].median()], 
    'stdv_h_dist_m': [donutmask_200m_geom['haversine_dist_m'].std()]
    }
    )
d_a_200_df
#%%

df_metrics_ = pd.concat([df_metrics, d_a_200_df])
df_metrics_ = df_metrics_.reset_index(drop=True)
#df_metrics = df_metrics.drop(index=4)
df_metrics_
#%%
df_metrics_.to_csv('Output/Masking/Cloaking/Donut_Cloaking_metrics.csv', index=False)  



#%%
d_a_200_rg_df = pd.DataFrame(
    {'method': ['donut 222m all'], 
     # radius of gyration
    'min_r_gyr': [d_rg_df.radius_of_gyration.min()],
    'max_r_gyr': [d_rg_df.radius_of_gyration.max()],
    'mean_r_gyr': [d_rg_df.radius_of_gyration.mean()], 
    'median_r_gyr': [d_rg_df.radius_of_gyration.median()], 
    'stdv_r_gyr': [d_rg_df.radius_of_gyration.std()]
    }
)
d_a_200_rg_df


#%%
df_metrics = pd.read_csv('Output/Masking/Cloaking/Donut_Cloaking_metrics.csv')
df_metrics_gr = pd.concat([df_metrics, d_a_200_rg_df])

df_metrics_gr = df_metrics_gr.fillna(method="ffill")

#df_metrics_gr = df_metrics_gr.drop(index=0)
df_metrics_gr

#%%
df_metrics_gr.to_csv('Output/Masking/Donut/Donut_rg_Cloaking_metrics.csv', index=False)  

