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

