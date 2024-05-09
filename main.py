#%% load libraries and data
import os
import pandas as pd
import geopandas as gpd
import datetime

import warnings
warnings.filterwarnings('ignore')

# set wd
os.chdir('D:/DataProcessing/CloakingTrajectories')

#%% load ubernearmedia data
import load_data as ld 
df = ld.load_UberNear('D:/RawData/MobilePhoneData/top100users_alltime/maike_test_all.csv')
df.head()

#%% datetime columns - datetime from unix timestamp
import loc_datetime as locdt
locdt.get_local_datetime(df)

#%% preprocessing and stats on raw trajectories
import t_preprocessing as tpre

rsts = tpre.get_traj_stats(dataset='UberMediaNear', uidcol='hashed_id', df=df)
print(rsts)

# add trajectory id and point id to df
tpre.get_point_id(df, 'hashed_id', 'datetime_loc_tz' ,'unix_timestamp')
df.head()

# find users with at least 70 trajectory points in each week
# activeu = tpre.get_active_users(df, 'datetime_loc_tz', 'hashed_id', 'nzl')

#%% exporting preprocessed data
df_activeusers.to_csv('output/UberNear/_Cloaking_top100_alltime/A_1_8_03_top100_alltime.csv', index=False)  
