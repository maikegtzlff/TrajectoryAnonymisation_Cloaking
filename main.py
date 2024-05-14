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
#df_stats_r, df_stats_nf
test_nf = pp.preprocess_traj('D:/RawData/MobilePhoneData/top100users_alltime/maike_test_all.csv', 
                                                 'UberMediaNear', 'hashed_id', 'unix_timestamp',
                                                 'longitude', 'latitude', 150)

#%%
df.head() # noisefiltered df
#%%
df_stats_r.head()
#%%
df_stats_nf.head()
#%%
