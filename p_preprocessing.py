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


###
#%% checking crs
#for i in [poi_polygon, pois_pb_sjoin_ndp_geom, poi_buffered_df, missing_rows_27700]:
#    print(i.crs)
#    if i.crs != 27700: # any local projected crs for measurements in m
#        i.to_crs(27700, inplace=True)
#        print(f'crs changed to {i.crs}')

# if not bldng_fttprnt_df.crs.is_projected:
#        bldng_fttprnt_df = bldng_fttprnt_df.to_crs(expected_crs)
#        print(f'transformed crs to {bldng_fttprnt_df.crs}')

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
    if gdf.crs != 'EPSG:4326':
        gdf = gdf.to_crs(epsg=4326)
        gdf['lng_4326'] = gdf.geometry.x
        gdf['lat_4326'] = gdf.geometry.y

    # (2) create TrajDataFrame in skmob
    tdf = skmob.TrajDataFrame(gdf, latitude='lat_4326', longitude = 'lng_4326', datetime='datetime', user_id='uid', trajectory_id='tid', crs={'init':'epsg:4326'}) 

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
#%% function to get total distance travelled and sampling interval by user

def get_traj_descstats(gdf: gpd.GeoDataFrame, mcp_level, expected_crs): 
    # (0) check crs
    # mpd: "Length is calculated using CRS units, except if the CRS is geographic (e.g. EPSG:4326 WGS84) then length is calculated in meters."  
    if gdf.crs != 'EPSG:4326':
        gdf = gdf.to_crs(epsg=4326)
    current_crs = gdf.crs.to_string().replace('EPSG:','').strip()
    
    # (1) get data in movingpandas format
    traj_collection = mpd.TrajectoryCollection(gdf, 'tid', t='datetime', x='lng_4326', y='lat_4326')

    # (2) get trajectory length and sampling interval
    t_descstats_l = [] # empty list

    for traj in traj_collection:
        tid = traj.df.tid.unique()[0]
        # mpd: "computed as the median time difference between consecutice rows in th the trajectory's df"
        # same result as t.df.timedelta.median()
        t_si = traj.get_sampling_interval() # based on trajectory
        t_l_m = traj.get_length()

        t_descstats_l.append((tid, t_si, t_l_m )) # save trajectory sampling interval and length to list

    t_descstats_df = pd.DataFrame(t_descstats_l, columns=['tid', 't_si_sec' , 't_l_m'])
    t_descstats_df['t_si_sec'] = t_descstats_df['t_si_sec'].dt.total_seconds()


    # link back to traj gdf 
    gdf_descstats = pd.merge(gdf, t_descstats_df, on='tid', how='left')

    # get total distance recorded by user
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
    u_mcp = mcp.get_mcp_user(gdf_descstats, mcp_level, expected_crs)
    u_mcp = u_mcp.rename_geometry('mcp_geometry')

    gdf_descstats_final = pd.merge(gdf_descstats, u_mcp, on='uid', how='left')
    gdf_descstats_final.set_geometry('geometry', inplace=True)


    return gdf_descstats_final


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



#%% testing
# load data into skmob format
#test = get_rog_km(traj_collection_tc_pts_27700_length, 'Europe/London')
#test.head()
#%%
#traj_collection_tc_pts_27700_length['datetime_o'] = traj_collection_tc_pts_27700_length['datetime'].astype('O')
#t_df = traj_collection_tc_pts_27700_length.drop('geometry', axis=1)
#type(t_df)
#%% works, in EPSG:27700
#print(strava_gdf.crs)
#print(type(strava_gdf))
#strava_gdf['uid']='mgat'
#test_tdf = skmob.TrajDataFrame(strava_gdf, latitude='lat_27700', longitude = 'lng_27700', datetime='capture_time', user_id='uid', trajectory_id='file_name', crs= {'init':'27700'}) 
#type(test_tdf)
#%% only work with columns of interest?
#s_test = traj_collection_tc_pts_27700_length[['lat_crs', 'lng_crs', 'datetime_o']].copy()
#print(type(s_test))
#%%
#from skmob import TrajDataFrame
#test_tdf = skmob.TrajDataFrame(traj_collection_tc_pts_27700_length, latitude='lat_crs', longitude = 'lng_crs', datetime='datetime_o', user_id='uid', trajectory_id='tid', crs= {'init':'27700'}) 

#%%  this works
# download the dataset using pandas
#url = "https://snap.stanford.edu/data/loc-brightkite_totalCheckins.txt.gz"
#url = "data/loc-brightkite_totalCheckins.txt.gz"
#df = pd.read_csv(url, sep='\t', header=0, nrows=500000, 
#                 names=['user', 'check-in_time', "latitude", "longitude", 
#                        "location id"])

# convert the pandas DataFrame into an skmob TrajDataFrame
#tdf = skmob.TrajDataFrame(df, latitude='latitude', 
#            longitude='longitude', datetime='check-in_time', user_id='user') 
            # difference: checkin time is object
#print(tdf.shape)
#tdf.head()


#%%
### functions for trajectory segmentation ###
#%% function to split trajectories

def get_t_seg_points(trajcollection):
# access each trajectory in traj_collection
    my_traj_l = []
    n_traj = len(trajcollection)

    for i in range(n_traj):
        my_traj = trajcollection.trajectories[i]
        df_my_traj = my_traj.df.reset_index()
        df_my_traj['start_t'] = df_my_traj.datetime.min()
        df_my_traj['end_t'] = df_my_traj.datetime.max()
        df_my_traj['s_tid'] = f'{i}/{n_traj}'

        my_traj_l.append(df_my_traj)
    my_traj_df = pd.concat(my_traj_l)
    my_traj_df['traj_id_m'] = my_traj_df['tid'] + '_' + my_traj_df['start_t'].astype(str)


    return my_traj_df

def get_mpd_to_gdf_seg(mpd_df, segment_type):
    # to points
    gdf_traj_seg_points = get_t_seg_points(mpd_df)
    gdf_traj_seg_points['segment_type'] = segment_type

    # to lines
    gdf_traj_seg_lines = mpd_df.to_traj_gdf()
    gdf_traj_seg_lines['segment_type'] = segment_type
    gdf_traj_seg_lines.reset_index(inplace=True)

    return gdf_traj_seg_points, gdf_traj_seg_lines


def get_traj_segments(df: mpd.TrajectoryCollection, gap_mins = 60, stop_secs = 90, stop_distm = 50):
    # ensure data is of class 'movingpandas.trajectory_collection.TrajectoryCollection'
    if not isinstance(df, mpd.TrajectoryCollection):
        print('transforming df to type TrajectoryCollection')
        df = mpd.TrajectoryCollection(df, 'tid', t='datetime', x='lng', y='lat')
        print(type(df))
    
    # (1) splitting at observation gaps: 1 hour
    trips = mpd.ObservationGapSplitter(df).split(gap=timedelta(minutes=gap_mins))

    # (2) splitting at stops: 90 seconds in 50m
    trips_stops = mpd.StopSplitter(trips).split(max_diameter=stop_distm, min_duration=timedelta(seconds=stop_secs)) #, min_length=0) 
    traj_seg_points, traj_seg_lines = get_mpd_to_gdf_seg(trips_stops, 'movement')
 

    # (3) find missing trajectory points (i.e., stop segments)
    detector = mpd.TrajectoryStopDetector(trips)
    missing_stop_segments = detector.get_stop_segments(min_duration=timedelta(seconds=stop_secs), max_diameter=stop_distm)
    
    traj_stop_segments_points, traj_stop_segments_lines = get_mpd_to_gdf_seg(missing_stop_segments, 'short stop')

    # join stop segments to movement segments
    t_segments = pd.concat([traj_seg_points, traj_stop_segments_points])
    t_segments_lines = pd.concat([traj_seg_lines, traj_stop_segments_lines])

    return t_segments, t_segments_lines
###



#%%
#### function to remove trajectories near sensitive POIs ####
#%% function A: download healthcare POI and represent points by buildings
def get_poi_poly(osm_location, bldng_fttprnt_df, buffer_dist_m = 20):

    # (1) download health care poi
    # define healthcare-related POI tags
    health_tags = {'amenity': ['baby_hatch', 'clinic', 'doctors', 'hospital', 'social_facility']}
    # download and clean healthcare POI
    #gdf_healthcare = ox.geometries_from_place(osm_location, tags=health_tags) # deprecated
    gdf_healthcare = ox.features_from_place(osm_location, tags=health_tags)
    gdf_healthcare.reset_index(inplace=True)
    gdf_healthcare = gdf_healthcare[['osmid', 'element_type', 'geometry', 'amenity', 'name', 'social_facility', 'healthcare' ]]
    
    n_poi = gdf_healthcare.osmid.nunique()
    
    # ensure that crs are the same
    if bldng_fttprnt_df.crs != gdf_healthcare.crs:
        gdf_healthcare = gdf_healthcare.to_crs(bldng_fttprnt_df.crs)
    print(f'gdf_healthcare crs {gdf_healthcare.crs}')
    print(f'bldng_fttprnt_df crs {bldng_fttprnt_df.crs}')

    # (2) join poing POI to building outlines
    # (2a) split pois by element type, keep ways and relation seperate from points
    poi_polygon = gdf_healthcare[(gdf_healthcare['element_type'] == 'way') | (gdf_healthcare['element_type'] == 'relation')]
    poi_polygon = poi_polygon.rename_geometry('active_geometry')
    poi_point = gdf_healthcare[(gdf_healthcare['element_type'] == 'node')]

   
    # store info on n unique osmids by geometry type
    #n_poi_poly = poi_polygon.osmid.nunique()
    #n_poi_point = poi_point.osmid.nunique()

    # (2b) join point poi to building footprint
    poi_bldng = gpd.sjoin(bldng_fttprnt_df, poi_point, how='inner', predicate='intersects') # left to keep building footprint geometry
    n_poi_bldng = poi_bldng.osmid.nunique()
    #print(f'n_poi_bldng: {n_poi_bldng}')
    # issue 1a: more building geometries than osm poi ids (i.e., same point poi assigned two building geometries)
    # dissolve, then link back to original df to regain info on osm_id but with new dissolved geometry, then drop duplicates
    poi_bldng_dis = poi_bldng.dissolve(by='osmid', aggfunc='sum', numeric_only=True) # aggfunc='sum' to prevent loss of osmid. osmid now in index
    poi_bldng_dis.reset_index(inplace=True) # reset index to get osmid column back
    poi_bldng_dis.drop(columns=['index_right', 'code'], inplace=True)
    #print(f'n_poi_bldng after dissolve based on osmid: {poi_bldng_dis.osmid.nunique()}')
    #print(f'difference: {n_poi_bldng - poi_bldng_dis.osmid.nunique()}')

    # join back to df before dropping duplciate osmid
    poi_bldng_nogeom = poi_bldng.drop(columns='geometry')
    poi_bldng_osmid = poi_bldng_dis.merge(poi_bldng_nogeom, on='osmid', how='inner')
    #print(poi_bldng_osmid.osmid.nunique() == poi_bldng_osmid.osmid.nunique())

    poi_bldng_osmid = poi_bldng_osmid.drop_duplicates(subset=['osmid'], keep='first')
    #print(f'after dropping duplicate osmid: {poi_bldng_osmid.osmid.nunique()}')
    # issue 1b: multiple pois assigned to the same building -> can drop duplicate buildings as only interested in geometry
    poi_bldng_osmid_final = poi_bldng_osmid.drop_duplicates(subset=['osm_id'], keep='first')
    poi_bldng_osmid_final = poi_bldng_osmid_final.rename_geometry('active_geometry')
    #print(f'after dropppoing duplicate osm_ids (buildings): {poi_bldng_osmid_final.osmid.nunique()}')
    n_mltipl_osmid_bldng = n_poi_bldng - poi_bldng_osmid_final.osmid.nunique()
    #print(f'difference: {n_mltipl_osmid_bldng}')


    # issue 2: not all points will be assigned to a building footprint
    # get remaining pois
    poi_no_bldgng = poi_point[~poi_point['osmid'].isin(poi_bldng.osmid.unique())]
    #n_poi_no_bldgng = poi_no_bldgng.osmid.nunique()

    #if n_poi_point != n_poi_bldng + n_poi_no_bldgng:
        #print(n_poi_point)
        #print(n_poi_point - n_poi_bldng - n_poi_no_bldgng)
    #if n_poi_point == n_poi_bldng + n_poi_no_bldgng:
    #    print(n_poi_point)
    #    print(f'{n_poi_bldng} + {n_poi_no_bldgng} = {n_poi_bldng + n_poi_no_bldgng}')

    if not poi_no_bldgng.empty:
        # increase buffer size up to 5m until poi is assigned to one building
        poi_buffered = [] # list to store assigned pois
        poi_no_bldgng.rename(columns={'geometry': 'geometry_raw'}, inplace=True)

        for i in np.arange(0.25, 5.25, 0.25): # increase buffer size in 0.25m steps to avoid assigning two buildings to the same poi
            #print(f'buffer distance: {i}m')

            # (1) buffer - always buffer the original geometry OR always add 1m to buffer
            poi_no_bldgng = poi_no_bldgng.set_geometry('geometry_raw') # keeping original geometry
            
            poi_no_bldgng['active_geometry'] = poi_no_bldgng.geometry.buffer(i) # buffering
            poi_no_bldgng['buffer_dist_m'] = i
            poi_no_bldgng = poi_no_bldgng.set_geometry('active_geometry') # setting geometry to buffer
            
            # (2) spatial join
            pois_b_bldngftprnt = gpd.sjoin(bldng_fttprnt_df, poi_no_bldgng, how='inner', predicate='intersects') # left to keep building footprint geometry
            poi_buffered.append(pois_b_bldngftprnt) # store assigned pois

            # (3) update sample 
            poi_no_bldgng = poi_no_bldgng[~poi_no_bldgng['osmid'].isin(pois_b_bldngftprnt['osmid'])] # dropping assigned osmids from sample
            #print(f'number of unassigned POIs remaining: {len(poi_no_bldgng)}')
            #print(f'number of points assigned: {len(pois_b_bldngftprnt)}')

        poi_buffered_bldng_df = pd.concat(poi_buffered, ignore_index=True)
        poi_buffered_bldng_df = poi_buffered_bldng_df.rename_geometry('active_geometry')

        #print(n_poi_no_bldgng == poi_no_bldgng.osmid.nunique() + poi_buffered_bldng_df.osmid.nunique())
        #if n_poi_no_bldgng != poi_no_bldgng.osmid.nunique() + poi_buffered_bldng_df.osmid.nunique():
            #print(n_poi_no_bldgng)
            #print(n_poi_no_bldgng - poi_no_bldgng.osmid.nunique() - poi_buffered_bldng_df.osmid.nunique())
        #if n_poi_no_bldgng == poi_no_bldgng.osmid.nunique() + poi_buffered_bldng_df.osmid.nunique():
        #    print(n_poi_no_bldgng)
        #    print(f'{poi_no_bldgng.osmid.nunique()} + {poi_buffered_bldng_df.osmid.nunique()} = {poi_no_bldgng.osmid.nunique() + poi_buffered_bldng_df.osmid.nunique()}')


        # no building assigned? --> buffer POI BY 20m 
        print(f'poi_no_bldgng crs {poi_no_bldgng.crs}')
        poi_no_bldgng['active_geometry'] = poi_no_bldgng.geometry.buffer(buffer_dist_m)
        poi_no_bldgng['geom_buffer_dist_m'] = buffer_dist_m
        poi_no_bldgng = poi_no_bldgng.set_geometry('active_geometry')
        poi_no_bldgng.drop(columns='buffer_dist_m', inplace=True)

    # join back to polygon pois
    poi_polygons  = gpd.GeoDataFrame(pd.concat([poi_polygon, poi_bldng_osmid_final, poi_buffered_bldng_df, poi_no_bldgng], ignore_index=True, sort=False))
    poi_polygons.set_geometry('active_geometry', inplace=True)

    if poi_polygons.osmid.nunique() != n_poi:
        #print('lost some poi')
        #print(n_poi - poi_polygons.osmid.nunique())
        # dropping some osmids when multiple pois are within the same building footprint
        print(f'more than one poi per building {n_mltipl_osmid_bldng == n_poi - poi_polygons.osmid.nunique()}')

    return poi_polygons


#%% function to get tids to be removed from data sample as linked to sensitive pois
def assign_stop_traj_seg(lng_stops_lines_df, traj_seg_lines_df):
    print('identifying ids to be removed to protect sensitive pois')

    # better to do it by stop id, so that segments directly before and after can be identified
    # trajectory segments: traj_seg_lines_df
    # stop segments at sensitive poi: lng_stops_lines_df

    # df must be projected so that measurements are in m

    # get more generic id to match stop segments to main trajectory segments
    # THIS WILL NOT WORK FOR OTHER DATA SAMPLES
    traj_seg_lines_df['id'] = traj_seg_lines_df['tid'].str.extract(r'(^[^_]*_mgat)')
    lng_stops_lines_df['id'] = lng_stops_lines_df['tid'].str.extract(r'(^[^_]*_mgat)')
    # example: 2687298116_mgat


    # make a copy of geometry_right to keep after join
    lng_stops_lines_df['geometry_stop'] = lng_stops_lines_df['geometry']

    # intersect lines of stops at sensitive points with lines of trajectory segments
    # group by id, only lines with the same "main" id should be intersected
    grouped = lng_stops_lines_df.groupby('tid')
    poi_segments_l = []

    for stopseg, group in grouped:
        #print(f'tid of stop segment: {stopseg}')
        # get matching trajectory segments
        stopseg_id = group.id.unique()[0]
        t_segments_id = traj_seg_lines_df[traj_seg_lines_df['id']== stopseg_id]
        # sort by start time, reset index
        t_segments_id.sort_values(by='start_t', ascending=True, inplace=True)
        t_segments_id.reset_index(drop=True, inplace=True)
    
        # join stop segment(s) to trajectory
        segments_joined = gpd.sjoin(t_segments_id, group, how='inner', predicate='intersects')
        # get length of intersecting lines
        segments_joined['intersection'] = segments_joined.apply(lambda row: row['geometry'].intersection(row['geometry_stop']), axis=1)
        segments_joined['intersection_length'] = segments_joined['intersection'].length

        # only keep intersections of at least 0.5 meter
        final_segments_joined = segments_joined[segments_joined['intersection_length'] >= 0.5]
        #print('number of segments not matching stop segment', len(segments_joined) - len(final_segments_joined))

        # if segment length is under 500m: identify previous/next subtrajectory
        # to get previous segment: index.min() - 1
        # to get next segment: index.max() + 1
        final_segments_joined['segment_poi']='direct'

        last_segment = final_segments_joined['index'].max()
        first_segment = final_segments_joined['index'].min()
        final_segments_joined['segment_poi_order'] = final_segments_joined['index'].apply(lambda x: 'last' if x == last_segment 
                                    else 'first' if x == first_segment 
                                    else 'inbetween')

        i_p_segment = first_segment - 1
        i_n_segment = last_segment + 1
        #print(f'index of previous segment: {i_p_segment}')
        #print(f'index of next segment: {i_n_segment}')

        # getting previous/next segment if length of segment is under 500m
        seg_first = final_segments_joined[(final_segments_joined['segment_poi_order'] == 'first') & (final_segments_joined['length_left'] < 500)]
        seg_last = final_segments_joined[(final_segments_joined['segment_poi_order'] == 'last') & (final_segments_joined['length_left'] < 500)]

        # rename columns for concat
        final_segments_joined.rename(columns={'tid_left': 'tid', 'start_t_left': 'start_t', 'end_t_left':'end_t', 'length_left':'length', 'direction_left':'direction', 'id_left':'id'}, inplace=True)


        if not seg_first.empty:
            previous_seg = t_segments_id[t_segments_id['index']==i_p_segment]
            previous_seg['segment_poi']='before'
            previous_seg['segment_poi_order']='before'
            #print('found previous segment')
            if (previous_seg['length']<10).any():
                #print('previous segment is too short')
                # get previous segment
                previous_seg_2 = t_segments_id[t_segments_id['index']==i_p_segment-1]
                previous_seg_2['segment_poi']='before 2'
                previous_seg_2['segment_poi_order']='before 2'
                previous_seg = pd.concat([previous_seg, previous_seg_2],axis=0, ignore_index=True)
            #print('joining previous segment to gdf')
            final_segments_joined = pd.concat([final_segments_joined, previous_seg], axis=0, ignore_index=True)

        if not seg_last.empty:
            next_seg = t_segments_id[t_segments_id['index']==i_n_segment]
            next_seg['segment_poi']='after'
            next_seg['segment_poi_order']='after'
            if (next_seg['length']<10).any():
                # get previous segment
                next_seg_2 = t_segments_id[t_segments_id['index']==i_n_segment+1]
                next_seg_2['segment_poi']='after 2'
                next_seg_2['segment_poi_order']='after 2'
                next_seg = pd.concat([next_seg, next_seg_2],axis=0, ignore_index=True)
            final_segments_joined = pd.concat([final_segments_joined, next_seg], axis=0, ignore_index=True)

        poi_segments_l.append(final_segments_joined)

    poi_segments = pd.concat(poi_segments_l)
    return poi_segments # tids to remove from data sample as linked to sensitive pois


#%% function B: cloak trajectories in close proximity to sensitive POIs
def get_traj_poi_removed(osm_location, lng_stops_lines_df, traj_seg_lines_df, traj_seg_pts_df, bldng_fttprnt_df, poi_dist_m = 30, expected_crs=3857):
    # (0) check that segmented trajectories are lines
    if not lng_stops_lines_df.geometry.apply(lambda geom: isinstance(geom, (LineString, MultiLineString))).all():
        raise ValueError('expected LineString or MultiLineString geometries for lng_stops_lines_df')
    
    # (0) check crs is in m
    # crs should be in meters, i.e., projected
    lng_stops_lines_df = get_crs_projected(lng_stops_lines_df, expected_crs)
    traj_seg_pts_df = get_crs_projected(traj_seg_pts_df, expected_crs)
    bldng_fttprnt_df = get_crs_projected(bldng_fttprnt_df, expected_crs)
    traj_seg_lines_df = get_crs_projected(traj_seg_lines_df, expected_crs)
    
    # (1) get healthcare POI and buffer 
    poi_polygons = get_poi_poly(osm_location, bldng_fttprnt_df) # poi polygon larger than expected
    print(poi_polygons.crs)
    poi_polygons['buffered'] = poi_polygons.geometry.buffer(poi_dist_m)
    poi_polygons['geom_buffer_dist_m'] = poi_dist_m
    poi_polygons_buffered = poi_polygons.set_geometry('buffered') # setting geometry to buffer

    # (3) link POIs to building outlines
    # identify stop segments intersecting with buffered pois
    # memory intensive
    #lng_stops_lines_df['intersects_poi'] = lng_stops_lines_df.apply(lambda line: poi_polygons_buffered.geometry.intersects(line.geometry).any(),axis=1)
    # alternative approach: spatial join
    poi_polygons_buffered.rename(columns={'index_right': 'index_right_old'}, inplace=True)
    intersection_gdf = gpd.sjoin(lng_stops_lines_df, poi_polygons_buffered, how='inner', predicate='intersects')
    
    
    # (4) remove trajectory points of sensitive POIs
    #intersection_gdf.traj_id.unique() # traj_ids where part of long stop segment intersects buffered sensitive poi

    # (4a) get trajectory segments of stops and segments before and immediately after if stop is under 500m

    # should be intersection_gdf_ndt instead of lng_stops_lines_df
    traj_seg_lines_df.rename(columns={'traj_id': 'tid'}, inplace=True)
    intersection_gdf.rename(columns={'index_right':'index_right_old2'}, inplace=True)
    tid_tobe_removed = assign_stop_traj_seg(intersection_gdf, traj_seg_lines_df)


    # map to visualise data processing 
    # ppolygons representing poi
    #m = poi_polygons.explore(tiles='CartoDB Positron', style_kwds={'fillOpacity': 0.1, 'color': 'black', 'weight': 1})
    # buffered pois
    #poi_polygons_buffered.explore(m=m, style_kwds={'fillOpacity': 0.1, 'color': 'blue', 'weight': 1}) 
    # tids to be removed based on long stops intersecting with pois
    #tid_tobe_removed_ndt = tid_tobe_removed_df.drop(columns=['start_t', 'end_t', 'start_t_right', 'end_t_right'])
    #tid_tobe_removed_ndt['segment_poi_c'] = tid_tobe_removed_ndt['segment_poi'].astype('category')
    #tid_tobe_removed_ndt.explore(m=m, column='segment_poi_c', cmap='Set1', legend=True)
    # long stops intersecting with pois
    #intersection_gdf_ndt = intersection_gdf.drop(columns=['start_t', 'end_t'])
    #intersection_gdf_ndt.explore(m=m, color='purple')

    # (4b) remove trajectory points from trajectory based on tid of subtrajectories
    # get ids to remove
    tid_tobe_removed['traj_id_m'] = tid_tobe_removed['id'] + '_' + tid_tobe_removed['start_t'].astype(str)
    # remove based on unique traj_id_m
    tid_tobe_removed_l = tid_tobe_removed['traj_id_m'].unique()
    strava_seg_poi_removed = traj_seg_pts_df[~traj_seg_pts_df['traj_id_m'].isin(tid_tobe_removed_l)]


    # results: trajectory points linked to sensitive pois are removed from df
    # information loss
    il_poi = round(((len(traj_seg_pts_df)-len(strava_seg_poi_removed))/len(traj_seg_pts_df))*100, 2)
    print(f'information loss due to sensitive pois: {il_poi}%')

    return strava_seg_poi_removed, il_poi
####