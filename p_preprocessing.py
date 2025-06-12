#%%



import os
import pandas as pd
import geopandas as gpd
from shapely.geometry import LineString, MultiLineString
import numpy as np

import osmnx as ox

import datetime as dt
from datetime import datetime, timedelta

import skmob
from skmob.preprocessing import filtering
from skmob.measures.individual import radius_of_gyration # computes radius of gyration for each user in km

import movingpandas as mpd
import warnings
warnings.filterwarnings("ignore")


import c_mcp as mcp
from importlib import reload
reload(mcp)

import random
import string

#%%
def load_UberNear(path, columns = ['nzl', 'uid', 'lat', 'lng', 'unix_timestamp', 'geom', 'na', 'hashed_id_2']):
    df = pd.read_csv(path, header=None, sep='\t', names=columns)
    # drop duplicate columns
    if df.uid.equals(df.hashed_id_2) == True:
        df.drop(columns=['na', 'hashed_id_2'], inplace=True)
    else:
        print('no duplicate hashed_id')
    return(df)

#%%
### basic preprocessing functions ###
#%% function to check all required columns are present
def check_columns(df):
    # expected columns
    expected_columns = {'uid', 'tid', 'datetime', 'point_id', 'date'}
    # find lat lng columns
    lat_columns = {col for col in df.columns if col.startswith('lat')}
    lng_columns = {col for col in df.columns if col.startswith('lng')}
    expected_columns.update(lat_columns)
    expected_columns.update(lng_columns)

    # column names in df
    actual_columns = set(df.columns)
    # compare column names
    missing_columns = expected_columns - actual_columns
    if missing_columns:
        raise ValueError(f'missing columns: {"=, ".join(missing_columns)}')
    # check datetime column is in datetime format
    if not pd.api.types.is_datetime64_any_dtype(df['datetime']):
        df['datetime'] = pd.to_datetime(df['datetime'], errors='raise')

    print('all required columns present')

    
#%% function to get datetime from unix timestamp
def get_datetime(df, outputtimezone, outputcolumnname = 'datetime'):
    # get column name of unix timestamp
    unix_column = df.filter(like='unix', axis=1).columns.unique()[0]
    if len(unix_column) == 0:
        raise ValueError('No unixtimestamp found')

    df['datetime_gmt'] = pd.to_datetime(df[unix_column], unit='s') 
    df['datetime_gmt_tz'] = df['datetime_gmt'].dt.tz_localize('UTC')
    df[outputcolumnname] = df['datetime_gmt_tz'].dt.tz_convert(outputtimezone) 

    return df


#%%
def get_crs_projected(gdf, expected_crs=3857):
    if not gdf.crs.is_projected:
        gdf = gdf.to_crs(expected_crs)  
        print(f'transformed crs to {gdf.crs}')
    return gdf


#%% get basic stats on raw trajectory
def get_traj_stats(dataset, df, uidcol,datetimecol='datetime_loc_tz'):
    if df is None:
        print(f'df {df} has no data')
    else:
        stats_dict = {'dataset':[dataset],
                      'nr_traj_pts': [len(df)],
                      'nr_users': [df[uidcol].nunique()],
                      'duration': [df[datetimecol].max() - df[datetimecol].min()],
                      'min_data_collection': [df[datetimecol].min()],
                      'max_data_collection': [df[datetimecol].max()]}
        return(pd.DataFrame.from_dict(stats_dict))

#%% add trajectory id and point id to df
def get_point_id(df, uidcol, datetimecol, datimeid):
    # get date only for trajectory id
    df['date'] = df[datetimecol].dt.date
    # combine date and hashed_id for trajectory id - one trajectory per user and day
    df['trajectory_id'] = df['date'].astype(str).str.replace('-', '') + '_' + df[uidcol]
    # add point id to trajectory point
    df['point_id'] = df[datimeid].astype(str) + '_' + df[uidcol]
    df.head()

#%% clip data to study area
import osmnx as ox

def get_clip_studyarea(location, traj_df):
    sa_boundary = ox.geocode_to_gdf(location)
    # geopandas spatial join, i.e., spatial index is automatically applied
    traj_sa = gpd.sjoin(traj_df, sa_boundary, how='inner', predicate='within')
    # only keep columns from input df
    traj_sa.columns = [col.replace('_left', '') if '_left' in col else col for col in traj_sa.columns]
    traj_sa = traj_sa[traj_df.columns]
    return traj_sa





#%% find active users
# must have a minimum number of points within a certain daily time range
# i.e., 12 points between 8 am and 8pm daily, for at least 14 days (~ 1 point per hour)
def get_active_users(df, mindactive=14, minhour=8, maxhour=20, minpointsd=12):
    # active users = min 12 points between 8 am and 8pm
    df['hour'] = df['datetime'].dt.hour
    # number of trajectory points by hour of day
    h_dailypts_u = df.groupby(['uid','date', 'hour'])['point_id'].count().to_frame().reset_index() 
    # get trajectory points between 8 am and 8pm
    h8t8_dailypts_h_u =h_dailypts_u[(h_dailypts_u['hour'] >= minhour) & (h_dailypts_u['hour'] <= maxhour)] # number of trajectory points by hour between 8am and 8pm

    # requirement: at least 12 points in any given day
    # hour count by date must be at least 12 <- that would mean 12 points recorded within an hour
    # use sum instead of count to get number of points recorded on that day between 8am and 8pm
    h8t8_dailypts_sum_u = h8t8_dailypts_h_u.groupby(['uid','date'])['point_id'].sum().to_frame().reset_index()
    #return(dailypts_12_u)

    # only keep thouse with min number of counts (12) -  min 12 points ANYTIME between 8 am and 8pm
    h8t8_dailypts_sumo12_u = h8t8_dailypts_sum_u[(h8t8_dailypts_sum_u['point_id'] >= minpointsd)]

    # select users with more days of activity than threshold
    active_users_d = h8t8_dailypts_sumo12_u.groupby(['uid'])['date'].count().to_frame().reset_index() # user and number of days that fulfill requirements
    active_users = active_users_d.loc[active_users_d['date'] >= mindactive] # date = number of days with at least 12 trajectory points between 8am and 8pm
 
    # get full trajectory info for these users
    df_ndf_active = df[df['uid'].isin(active_users.uid.unique())]
    print('number of users removed from noise filtered sample', df.uid.nunique() - df_ndf_active.uid.nunique())

    if df_ndf_active.empty:
        raise ValueError('df is empty, no active users - adjust input parameters')
    else:
        return(df_ndf_active)


#%% function for noise filtering
def get_nf_traj(gdf: gpd.GeoDataFrame, maxkmh=150):
    # (1) crs must be 4326 for noisefiltering in skmob

    # skmob only works with df of UberMedia sample
    #if gdf.crs != 'EPSG:4326':
    #    gdf = gdf.to_crs(epsg=4326)
    #    gdf['lng_4326'] = gdf.geometry.x
    #    gdf['lat_4326'] = gdf.geometry.y

    # (2) create TrajDataFrame in skmob
    tdf = skmob.TrajDataFrame(gdf, latitude='lat', longitude = 'lng', datetime='datetime', user_id='uid', trajectory_id='tid', crs={'init':'epsg:4326'}) 

    # (3) noise filter trajectories
    # filter out all points with a speed (in km/h) from the previous point higher than 150 km/h - double the speed limit
    ftdf = filtering.filter(tdf, max_speed_kmh=maxkmh)
    print('points deleted:', len(tdf) - len(ftdf)) # points deleted: 50
    print('points after noise filtering (max speed = 150 km/h) sample:', len(ftdf)) # points after noise filtering (max speed = 150 km/h) sample: 239649
    
    # (4) get rog
    # radius of gyration for user (in km)
    u_rog = radius_of_gyration(ftdf)
    u_rog.rename(columns={'radius_of_gyration': 'rog_km'}, inplace=True)

    # save as geopandas gdf
    gdf_nf = gpd.GeoDataFrame(ftdf, geometry=gpd.points_from_xy(ftdf.lng, ftdf.lat), crs='EPSG:4326')
    gdf_nf.rename(columns={'lng': 'lng_4326', 'lat':'lat_4326'}, inplace=True)
    # add info on rg to gdf
    gdf_nf_rog = pd.merge(gdf_nf, u_rog, on='uid', how='left')



    return gdf_nf_rog

#%% get rog
def get_rog(gdf: gpd.GeoDataFrame):
    # (1) crs must be 4326 for noisefiltering in skmob
    if gdf.crs != 'EPSG:4326':
        gdf = gdf.to_crs(epsg=4326)
        gdf['lng_4326'] = gdf.geometry.x
        gdf['lat_4326'] = gdf.geometry.y

    # (2) create TrajDataFrame in skmob
    tdf = skmob.TrajDataFrame(gdf, latitude='lat_4326', longitude = 'lng_4326', datetime='datetime', user_id='uid', trajectory_id='tid', crs={'init':'epsg:4326'}) 

    # (3) get rog
    # radius of gyration for user (in km)
    u_rog = radius_of_gyration(tdf)
    u_rog.rename(columns={'radius_of_gyration': 'rog_km'}, inplace=True)

    # save as geopandas gdf
    gdf = gpd.GeoDataFrame(tdf, geometry=gpd.points_from_xy(tdf.lng, tdf.lat), crs='EPSG:4326')
    gdf.rename(columns={'lng': 'lng_4326', 'lat':'lat_4326'}, inplace=True)
    # add info on rg to gdf
    gdf_rog = pd.merge(gdf, u_rog, on='uid', how='left')



    return gdf_rog

#%%
def get_rog_u(gdf: gpd.GeoDataFrame):
    # (1) crs must be 4326 for noisefiltering in skmob
    if gdf.crs != 'EPSG:4326':
        gdf = gdf.to_crs(epsg=4326)
        gdf['lng_4326'] = gdf.geometry.x
        gdf['lat_4326'] = gdf.geometry.y

    # (2) create TrajDataFrame in skmob
    tdf = skmob.TrajDataFrame(gdf, latitude='lat_4326', longitude = 'lng_4326', datetime='datetime', user_id='uid', trajectory_id='tid', crs={'init':'epsg:4326'}) 

    # (3) get rog
    # radius of gyration for user (in km)
    u_rog = radius_of_gyration(tdf)
    u_rog.rename(columns={'radius_of_gyration': 'rog_km'}, inplace=True)


    return u_rog




#%% function to get total distance travelled and sampling interval by user
def get_traj_descstats(gdf: gpd.GeoDataFrame, mcp_level, expected_crs): 
    # (0) check crs
    # mpd: "Length is calculated using CRS units, except if the CRS is geographic (e.g. EPSG:4326 WGS84) then length is calculated in meters."  
    if gdf.crs != 'EPSG:4326':
        gdf = gdf.to_crs(epsg=4326)
    current_crs = gdf.crs.to_string().replace('EPSG:','').strip()
    
    # (1) get data in movingpandas format
    print(f'{datetime.now()}: getting trajectory length')
    traj_collection = mpd.TrajectoryCollection(gdf, 'tid', t='datetime', x='lng_4326', y='lat_4326')
    #print('debugging')
    #print('d: got traj_collection')
   

    # (2) get trajectory length and sampling interval
    t_descstats_l = [] # empty list

    for traj in traj_collection:
        tid = traj.df.tid.unique()[0]
        # mpd: "computed as the median time difference between consecutice rows in th the trajectory's df"
        # same result as t.df.timedelta.median()
        t_si = traj.get_sampling_interval() # based on trajectory
        t_l_m = traj.get_length()
        #print('d: got length of one trajectory')

        t_descstats_l.append((tid, t_si, t_l_m )) # save trajectory sampling interval and length to list

    t_descstats_df = pd.DataFrame(t_descstats_l, columns=['tid', 't_si_sec' , 't_l_m'])
    # set nan to 0 length (i.e., same coordinates or very close to each other)
    t_descstats_df['t_l_m'] = t_descstats_df['t_l_m'].fillna(0)
    t_descstats_df['t_si_sec'] = t_descstats_df['t_si_sec'].dt.total_seconds()
    #print(t_descstats_df.columns)




    # link back to traj gdf 
    gdf_descstats = pd.merge(gdf, t_descstats_df, on='tid', how='left', suffixes=('_raw', ''))
    #print(gdf_descstats.columns)
    # debugging
    #print('d: columns')
    #print(gdf_descstats.columns)
    # remove _y suffix
    #gdf_descstats.columns = [col[:-2] if col.endswith('_y') else col for col in gdf_descstats.columns]
    #print(gdf_descstats.columns) # column 't_si_sec' from t_descstats_df is missing


    # did not create movingpandas trajectory for each tid, set distance to 0
    if 't_l_m' in gdf_descstats.columns:
        gdf_descstats['t_l_m'] = gdf_descstats['t_l_m'].fillna(0)
    else:
        raise KeyError('column t_l_m not found in df')


    # get total distance recorded by user
    print(f'{datetime.now()}: getting total distance recorded by user')
    user_uniq_traj = gdf_descstats.drop_duplicates(subset='tid')
    user_uniq_traj_dist = user_uniq_traj.groupby('uid')['t_l_m'].sum().reset_index()
    user_uniq_traj_dist.rename(columns={'t_l_m':'u_dist_km'}, inplace=True)
    user_uniq_traj_dist['u_dist_km'] = user_uniq_traj_dist['u_dist_km']/1000

    gdf_descstats = pd.merge(gdf_descstats, user_uniq_traj_dist, on='uid', how='left')

    # get min, max, median sampling rate by user
    #user_uniq_traj_si = user_uniq_traj.groupby('uid')['t_si_sec'].agg(
    #    u_si_sec_min='min',
    #    u_si_sec_median='median',
    #    u_si_sec_max='max',
    #    u_si_sec_stdv='std').reset_index()
    user_uniq_traj_si = user_uniq_traj.groupby('uid')['t_si_sec'].median().reset_index()
    user_uniq_traj_si.rename(columns={'t_si_sec':'u_si_sec_median'}, inplace=True)


    gdf_descstats = pd.merge(gdf_descstats, user_uniq_traj_si, on='uid', how='left')

    # (3) get mcp
    print(f'{datetime.now()}: getting MCP')
    u_mcp = mcp.get_mcp_user(gdf_descstats, mcp_level, expected_crs)
    u_mcp = u_mcp.rename_geometry('mcp_geometry')

    #i = random.choice(string.ascii_letters) # to ensure suffixes/column names are unique
    #gdf_descstats = pd.merge(gdf_descstats, u_mcp, on='uid', how='left', suffixes=(f'_descstats_{i}', f'_mcp_{i}'))
    gdf_descstats = pd.merge(gdf_descstats, u_mcp, on='uid', how='left', suffixes=('_raw', ''))

    gdf_descstats.set_geometry('geometry', inplace=True)

    # (4) get number of points by user
    print(f'{datetime.now()}: getting number of points by user')
    n_u = gdf_descstats.groupby(['uid'])['point_id'].size().reset_index()
    n_u.rename(columns={'point_id':'uid_n_point_id'}, inplace=True)
    gdf_descstats = gdf_descstats.merge(n_u, on='uid', how='left')

    # (5) get number of points by trajectory
    print(f'{datetime.now()}: getting number of points by trajectory')
    n_t = gdf_descstats.groupby(['tid'])['point_id'].size().reset_index()
    n_t.rename(columns={'point_id':'tid_n_point_id'}, inplace=True)
    gdf_descstats = gdf_descstats.merge(n_t, on='tid', how='left')

    return gdf_descstats


def get_descstats_table(gdf, sample_loc):

    # get info by user
    gdf_u = gdf.drop_duplicates(subset='uid')
    # get info by trajectory
    gdf_t = gdf.drop_duplicates(subset='tid')

    # fill table
    start_date = gdf_t['datetime'].min()
    end_date = gdf_t['datetime'].max()
    duration = (end_date-start_date).days

    descstats = {
        'data sample': [sample_loc],
        'duration': [duration],
        'start date': [start_date.date()],
        'end date': [end_date.date()],
        'days with data (%)': [round((gdf_t.date.nunique()/duration)*100,2)],
        '# users': [len(gdf_u)],
        '# trajectories': [len(gdf_t)],
        '# trajectory points': [len(gdf)],
        'min trajectory sampling interval': [round(gdf_t['t_si_sec'].min(), 2)],
        'median trajectory sampling interval': [round(gdf_t['t_si_sec'].median(), 2)],
        'max trajectory sampling interval': [round(gdf_t['t_si_sec'].max(), 2)],
        'std trajectory sampling interval': [round(gdf_t['t_si_sec'].std(), 2)],
        'trajectories with sampling intervals under 5 seconds (%)': [round((((gdf_t['t_si_sec'] < 5).sum()) / len(gdf_t)) * 100, 2)],
        'median distance recorded by user': [int(round(gdf_u['u_dist_km'].median(),0))],
        'median Radius of Gyration (km) by user': [round(gdf_u['rog_km'].median(),2)],
        'median 95% MCP area (km2) by user': [round(gdf_u['u_mcp_area_km2'].median(),2)],
    }

    descstats_df = pd.DataFrame(descstats)
    if not os.path.exists('data/output/descstats'):
        os.makedirs('data/output/descstats')
    descstats_df.to_csv(f'data/output/descstats/traj_nf_stats_{sample_loc}.csv', index=False)
    print(f'saved to data/output/descstats/traj_nf_stats_{sample_loc}.csv')   

    return descstats_df



#%% function to get radius of gyration
def get_rog_km(gdf: gpd.geodataframe.GeoDataFrame, outputtimezone):

    # prep data to load into skmob format
    gdf['lat_crs']= gdf.geometry.y
    gdf['lng_crs']= gdf.geometry.x 

    gdf = get_datetime(gdf,outputtimezone)
    print(type(gdf))
    print(gdf.crs)

    # load data into skmob format
    tdf = skmob.TrajDataFrame(gdf, latitude='lat_crs', longitude = 'lng_crs', datetime='datetime', user_id='uid', trajectory_id='tid', crs= {'init': gdf.crs.to_epsg()}) 
    return tdf


