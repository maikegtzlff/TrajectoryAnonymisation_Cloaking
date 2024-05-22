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

#%% cloaking - based on randomly displaced centroid
%%time
from importlib import reload
reload(clkng)
#import cloakingtraj as clkng
t_sig2_clkd_500m_60m = clkng.get_cloakedtraj(2, clusters_bsed_stoppoints, df_nf_a, 500, 60)
print(len(t_sig2_clkd_500m_60m))
t_sig2_clkd_500m_60m.head()

#%% cloaking at different parameters
%%time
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
        cloaked['cloaking_parameters'] = f'cloaking_top{i_sigl}b{c_dist}m_min60md'
        cloaked_list.append(cloaked)
#%%
for i in range(len(cloaked_list)):
    print(cloaked_list[i].cloaking_parameters.unique())
