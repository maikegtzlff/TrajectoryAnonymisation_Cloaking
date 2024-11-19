#%%
import pandas as pd
import datetime as dt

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

#%% function to get trajectory length and sampling rate
import movingpandas as mpd

def get_traj_length_sampling(mpd_traj_collection: mpd.trajectory_collection.TrajectoryCollection, t='datetime'):
    if type(mpd_traj_collection) is not mpd.trajectory_collection.TrajectoryCollection:
        print('input must be TrajectoryCollection, changing type')
        mpd_traj_collection = mpd.TrajectoryCollection(mpd_traj_collection, 'tid', t='datetime')

    traj_collection_l = [] # empty list

    for traj in mpd_traj_collection:
        tid = traj.df.tid.unique()[0]
        #print(tid)
        # "computed as the median time difference between consecutice rows in th the trajectory's df"
        # same result as t.df.timedelta.median()
        t_si = traj.get_sampling_interval()
        #print(t_si) 
        # "Length is calculated using CRS units, except if the CRS is geographic (e.g. EPSG:4326 WGS84) then length is calculated in meters."
        #print(traj.crs) # epsg:4326 -> length in m
        t_l_m = traj.get_length()
        #print(t_l_m)

        traj_collection_l.append((tid, t_si, t_l_m )) # save trajectory sampling interval and length to list

    traj_collection_df = pd.DataFrame(traj_collection_l, columns=['tid', 't_si' , 't_l_m'])
    # add trajectory sampling intervall and trajectory length to tid
    mpd_traj_collection_gdf = mpd_traj_collection.to_point_gdf()
    mpd_traj_collection_length_sampling = pd.merge(mpd_traj_collection_gdf, traj_collection_df, on='tid', how='inner')
    #print(list(mpd_traj_collection_length_sampling.columns))
    mpd_traj_collection_length_sampling['dist_u_km'] = mpd_traj_collection_length_sampling['t_l_m'].sum()/1000

    return(mpd_traj_collection_length_sampling)

#%% function to get datetime from unix timestamp
from datetime import datetime, timedelta

def get_datetime(df, outputtimezone, outputcolumnname = 'datetime'):
    # get column name of unix timestamp
    unix_column = df.filter(like='unix', axis=1).columns.unique()[0]

    df['datetime_gmt'] = pd.to_datetime(df[unix_column], unit='s') 
    df['datetime_gmt_tz'] = df['datetime_gmt'].dt.tz_localize('UTC')
    df[outputcolumnname] = df['datetime_gmt_tz'].dt.tz_convert(outputtimezone) 

    return df

#%% function to get radius of gyration
import geopandas as gpd
import skmob
from skmob.measures.individual import radius_of_gyration # computes radius of gyration for each user in km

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



#%% function to split trajectories
import pandas as pd 
import movingpandas as mpd
import warnings
warnings.filterwarnings("ignore")
from datetime import timedelta

def get_mpd_to_gdf_seg(mpd_df, segment_type):
    # to points
    gdf_traj_seg_points = mpd_df.to_point_gdf()
    gdf_traj_seg_points['segment_type'] = segment_type
    gdf_traj_seg_points.reset_index(inplace=True)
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