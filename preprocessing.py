#%%
import pandas as pd
import geopandas as gpd
import datetime

import p_load_data as ld 
import p_loc_datetime as locdt
import p_preprocessing as tpre
import p_noisefiltering as pnf


#%% load and preprocess data
# 'D:/RawData/MobilePhoneData/top100users_alltime/maike_test_all.csv'
# 'UberMediaNear'
# hashed_id'
def preprocess_traj(datapath, dataset, uid, unixtimestamp, lng, lat, maxspeedkmh=150 , ndaysactive=14, aminhour=8, amaxhour=20, npointsactive=12):
    # load data
    df = ld.load_UberNear(datapath)
    if df.empty:
        print('df is empty!')
        
    # datetime columns - datetime from unix timestamp
    locdt.get_local_datetime(df)
    # add trajectory id and point id to df
    tpre.get_point_id(df, uid, 'datetime_loc_tz' , unixtimestamp)

    # preprocessing and stats on raw trajectories
    rsts = tpre.get_traj_stats(dataset=dataset, uidcol=uid, df=df)
    print(rsts)


    # noisefilter data
    df_nf = pnf.nf_skmob(df, lng, lat, 'datetime_loc_tz', uid,'trajectory_id', maxspeedkmh)
    if df_nf.empty:
        print('noisefiltered df is empty!')
    else:
        # transform skmob trajdataframe to geopandas
        df_nf_gpd = gpd.GeoDataFrame(df_nf, geometry=gpd.points_from_xy(df_nf.lng, df_nf.lat), crs='EPSG:4326')
    print(type(df_nf_gpd))
    

    # get active users
    # find active users - users with at least one point on at least x numbers of days
    df_nf_active = tpre.get_active_users(df_nf_gpd , 
                                         mindactive= ndaysactive, minhour=aminhour, maxhour=amaxhour, minpointsd= npointsactive)
    if df_nf_active.empty:
        print('filtering for active users returns empty df!')
    

    # stats after noisefiltering
    rsts_nf_active = tpre.get_traj_stats(dataset=f'nf_{dataset}', uidcol='uid', df=df_nf_active, datetimecol = 'datetime') # default skmob column names
    print(rsts_nf_active)
    rsts_c = pd.concat([rsts, rsts_nf_active])

    return(df_nf_active, rsts_c)

