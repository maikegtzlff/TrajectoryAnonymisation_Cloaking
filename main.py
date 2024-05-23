#%% load libraries and data
import os
import pandas as pd
import geopandas as gpd
import datetime

import skmob # for noise filtering

import warnings
warnings.filterwarnings('ignore')

# set wd
os.chdir('D:/DataProcessing/CloakingTrajectories')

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
#df_nf_a.to_csv('output/UberNear/preprocessing/230524_150524_maike_test_all_noisefiltered.csv', index=False)
#df_rsts.to_csv('output/UberNear/preprocessing/230524_150524_maike_test_all_noisefiltered_rsts.csv', index=False)


#%% get stop points, cluster stop points, and ranking clusters for cloaking
%%time
import movingpandas as mpd
import significantlocations as sigloc

clusters_bsed_stoppoints = sigloc.get_stops_rank_clusters(df=df_nf_a, stay_lenght_s=180, stay_diameter_m=65, cluster_km=0.06, cluster_minpts=4)
print(type(clusters_bsed_stoppoints)) # should be geopandas
#clusters_bsed_stoppoints.head()


#%% saving as csv
#clusters_bsed_stoppoints.to_csv('output/UberNear/stoppoints/200524_maike_test_all_stoppoints_clustered_r.csv', index=False)
#clusters_bsed_stoppoints.explore()

#%% load data
%%time
df_nf_a_df = pd.read_csv('output/UberNear/preprocessing/230524_150524_maike_test_all_noisefiltered.csv')
df_nf_a = gpd.GeoDataFrame(df_nf_a_df, geometry=gpd.points_from_xy(df_nf_a_df.lng, df_nf_a_df.lat), crs='EPSG:4326')
clusters_bsed_stoppoints_df = pd.read_csv('output/UberNear/stoppoints/200524_maike_test_all_stoppoints_clustered_r.csv')
clusters_bsed_stoppoints = gpd.GeoDataFrame(clusters_bsed_stoppoints_df, geometry=gpd.points_from_xy(clusters_bsed_stoppoints_df.centroid_lng, clusters_bsed_stoppoints_df.centroid_lat), crs='EPSG:4326')
#%% cloaking - based on randomly displaced centroid, at different parameters
#from importlib import reload
#reload(clkng)
import cloakingtraj as clkng
#%%
#%%time
#CPU times: total: 15min 6s
#Wall time: 15min 33s
sigl = [2, 4, 5, 10]
cdist = [100, 200, 500]
cloaked_list = []

for i_sigl in sigl:
    for c_dist in cdist:
        print('significance level:', i_sigl)
        print('cloaking distance: ', c_dist)

        cloaked = clkng.get_cloakedtraj(i_sigl, clusters_bsed_stoppoints, df_nf_a, c_dist, 60)
        # need something on cloaking method and data sample
        cloaked['dataset'] = 'UberMediaNear_top100'
        cloaked['cloaking_parameters'] = f'cloaking_top{i_sigl}_b{c_dist}m_min60md'
        cloaked_list.append(cloaked)

#%% exporting cloaked trajectories
#%%time
#CPU times: total: 45min 5s
#Wall time: 46min 54s
#for i in range(len(cloaked_list)):
#    print(i)
#    c_method = cloaked_list[i].cloaking_parameters.unique()[0]
#    print(c_method)
#    print(f'output/UberNear/cloaking/230524_maike_test_all_stoppoints_cloaked_{c_method}.csv')
#    cloaked_list[i].to_csv(f'output/UberNear/cloaking/230524_maike_test_all_stoppoints_cloaked_{c_method}.csv', index=False)

#%% concat crashes
#%%time
#cloaked_df = pd.concat(cloaked_list)
#cloaked_df.to_csv('output/UberNear/cloaking/230524_maike_test_all_stoppoints_cloaked.csv', index=False)


#%%
