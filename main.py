#%% load libraries and data
import os
import pandas as pd
import geopandas as gpd
import datetime

import skmob # for noise filtering

import warnings
warnings.filterwarnings('ignore')

# set wd
os.chdir('D:/DataProcessing/CloakingTrajectories/substeps_exported')

#%% ##### loading and preprocessing data #####
import preprocessing as pp
#%% noise filtering data and making sure users are active on at least 14 days
%%time
df_nf_a, df_rsts = pp.preprocess_traj('D:/RawData/MobilePhoneData/top100users_alltime/maike_test_all.csv', 'UberMediaNear100', 
                 'hashed_id', 'unix_timestamp', 'longitude', 'latitude', 
                 maxspeedkmh=150, ndaysactive=14, aminhour=8, amaxhour=20, npointsactive=12)

df_nf_a
#%%
df_rsts.head()
#%%
#%% saving as csv
df_nf_a.to_csv('output/UberNear/preprocessing/240524_maike_test_all_noisefiltered.csv', index=False)
df_rsts.to_csv('output/UberNear/preprocessing/240524_maike_test_all_noisefiltered_rsts.csv', index=False)


#%% get stop points
%%time
import movingpandas as mpd
import s_stopdetection_2 as stpdt

from importlib import reload
reload(stpdt)

# split this into two tasks: 1st stop detection, 2nd clustered stops with centroid and rank
t_stop_points = stpdt.get_mpd_stop_points(df=df_nf_a, stay_lenght_s=180, stay_diameter_m=65)
#%% saving stops as csv
%%time
t_stop_points.to_csv('output/UberNear/stoppoints/250524_maike_test_all_t_stoppoints_1802_65m.csv', index=False)


#%%cluster stop points, and ranking clusters for cloaking
%%time 
#import s_clustering_final as clst
#from importlib import reload
reload(clst)
rank_clustered_stppts, ranks = clst.get_ranked_clusters(t_stop_points, 0.06, 4)

#%% find cluster centroid and max distance of any stop point within cluster to centroid
#%% cloaking and displacement = find centroid
cluster_c = clst.get_cluster_centroid(rank_clustered_stppts, 2193)
# add info on rank to centroid
cluster_c_ranked = cluster_c.merge(ranks, on=['uid', 'cluster_id'])
cluster_c_ranked

#%% find max distance to centroid
#import c_displacement as dicplcmt
reload(dicplcmt)
c_dist_stp = dicplcmt.get_max_dist_to_centroid_test(rank_clustered_stppts, cluster_c, 2193)
c_dist_stp

#%% look at median maximum distance between a cluster stop point and the cluster centroid 
c_dist_stp_max = c_dist_stp.loc[c_dist_stp['max_dist_centroid_m'] == True]
c_dist_stp_max['distance_stpc_m'].agg(['median','min', 'max', 'std'])







#%% load data
#%%time
#df_nf_a_df = pd.read_csv('output/UberNear/preprocessing/230524_150524_maike_test_all_noisefiltered.csv')
#df_nf_a = gpd.GeoDataFrame(df_nf_a_df, geometry=gpd.points_from_xy(df_nf_a_df.lng, df_nf_a_df.lat), crs='EPSG:4326')
#clusters_bsed_stoppoints_df = pd.read_csv('output/UberNear/stoppoints/200524_maike_test_all_stoppoints_clustered_r.csv')
#clusters_bsed_stoppoints = gpd.GeoDataFrame(clusters_bsed_stoppoints_df, geometry=gpd.points_from_xy(clusters_bsed_stoppoints_df.centroid_lng, clusters_bsed_stoppoints_df.centroid_lat), crs='EPSG:4326')
#%% cloaking - based on randomly displaced centroid, at different parameters
#from importlib import reload
#reload(clkng)
#import cloakingtraj as clkng
#%%
#%%time
#CPU times: total: 13min 47s
#Wall time: 14min 24s
#sigl = [2, 4, 5, 10]
#cdist = [100, 200, 500]
#cloaked_list = []

#for i_sigl in sigl:
#    for c_dist in cdist:
#        print('significance level:', i_sigl)
#        print('cloaking distance: ', c_dist)

#        cloaked = clkng.get_cloakedtraj(i_sigl, clusters_bsed_stoppoints, df_nf_a, c_dist, 60, 30)
        # need something on cloaking method and data sample
#        cloaked['dataset'] = 'UberMediaNear_top100'
#        cloaked['cloaking_parameters'] = f'cloaking_top{i_sigl}_b{c_dist}m_minmaxd3060m'
#        cloaked_list.append(cloaked)

#%% exporting cloaked trajectories
#%%time
#cloaked_df = pd.concat(cloaked_list)
#cloaked_df.to_csv('output/UberNear/cloaking/230524_maike_test_all_stoppoints_cloaked.csv', index=False)


#%%
