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

#%%
df_nf.head() # noisefiltered df
#%%
df_nf.uid.nunique()
#%%
df_rsts.head()
#%%
#df_nf.to_csv('output/UberNear/preprocessing/150524_maike_test_all_noisefiltered.csv', index=False)
#df_rsts.to_csv('output/UberNear/preprocessing/150524_maike_test_all_noisefiltered_rsts.csv', index=False)


#%% min number of points a day
#df_nf_dpts, df_rsts_dpts = pp.preprocess_traj('D:/RawData/MobilePhoneData/top100users_alltime/maike_test_all.csv', 
#                                                 'UberMediaNear', 'hashed_id', 'unix_timestamp',
#                                                 'longitude', 'latitude', 
#                                                 maxspeedkmh=150, daysactive= 14, dpointsactive=500) 
#df_rsts_dpts.head()


#%% ranking clusters for cloaking
%%time
import movingpandas as mpd
import significantlocations as sigloc

clusters_bsed_stoppoints = sigloc.get_ranked_clusters(df=df_nf, stay_lenght_s=180, stay_diameter_m=65, cluster_km=0.06, cluster_minpts=4)
clusters_bsed_stoppoints.head()
#%%