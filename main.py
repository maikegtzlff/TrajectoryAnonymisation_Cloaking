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
#%%
%%time
df_nf, df_rsts = pp.preprocess_traj('D:/RawData/MobilePhoneData/top100users_alltime/maike_test_all.csv', 
                                                 'UberMediaNear', 'hashed_id', 'unix_timestamp',
                                                 'longitude', 'latitude', 
                                                 maxspeedkmh=150, daysactive= 14) # dpointsactive=10 - optional argument to define how many points daily are needed  to be considered an 'active day' of the user
#%% transform skmob trajdataframe to geopandas
%%time
df_nf_gpd = gpd.GeoDataFrame(df_nf, geometry=gpd.points_from_xy(df_nf.lng, df_nf.lat), crs='EPSG:4326')
#%%
df_rsts.head()


#%% get stop points, cluster stop points, and ranking clusters for cloaking
%%time
import movingpandas as mpd
import significantlocations as sigloc

clusters_bsed_stoppoints = sigloc.get_stops_rank_clusters(df=df_nf_gpd, stay_lenght_s=180, stay_diameter_m=65, cluster_km=0.06, cluster_minpts=4)
print(type(clusters_bsed_stoppoints)) # should be geopandas
clusters_bsed_stoppoints.head()



