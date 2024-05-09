#%%
import pandas as pd
import datetime

import p_load_data as ld 
import p_loc_datetime as locdt
import p_preprocessing as tpre



#%% load and preprocess data
# 'D:/RawData/MobilePhoneData/top100users_alltime/maike_test_all.csv'
# 'UberMediaNear'
# hashed_id'
def preprocess_traj(datapath, dataset, uid, unixtimestamp):
    # load data
    df = ld.load_UberNear(datapath)
    # datetime columns - datetime from unix timestamp
    locdt.get_local_datetime(df)
    # preprocessing and stats on raw trajectories
    rsts = tpre.get_traj_stats(dataset=dataset, uidcol=uid, df=df)
    print(rsts)
    # add trajectory id and point id to df
    tpre.get_point_id(df, uid, 'datetime_loc_tz' , unixtimestamp)
    # find users with at least 70 trajectory points in each week
    #activeu = tpre.get_active_users(df, 'datetime_loc_tz', 'hashed_id', 'nzl')
    return(df, rsts) #activeu



