#%%

import pandas as pd
from datetime import datetime, timedelta

import movingpandas as mpd
import warnings
warnings.filterwarnings("ignore")




### functions for trajectory segmentation ###
#%% split get_traj_segments into multiple function to delete data inbetween
def get_traj_seg_gaps(df: mpd.TrajectoryCollection, gap_mins = 60):
    # ensure data is of class 'movingpandas.trajectory_collection.TrajectoryCollection'
    if not isinstance(df, mpd.TrajectoryCollection):
        print('transforming df to type TrajectoryCollection')
        df = mpd.TrajectoryCollection(df, 'tid', t='datetime', x='lng', y='lat')
        print(type(df))
    
    # (1) splitting at observation gaps: 1 hour
    trips = mpd.ObservationGapSplitter(df).split(gap=timedelta(minutes=gap_mins))

    return trips

#%%
def get_traj_mov_seg(trips: mpd.TrajectoryCollection, stop_secs = 90, stop_distm = 50, path ='E:/data/output/top100users_alltime_maike_test_all/preprocessing/'):
# (2) splitting at stops: 90 seconds in 50m
    trips_stops = mpd.StopSplitter(trips).split(max_diameter=stop_distm, min_duration=timedelta(seconds=stop_secs)) #, min_length=0) 

    return trips_stops


#%%
def get_traj_stop_seg(trips: mpd.TrajectoryCollection, stop_secs = 90, stop_distm = 50,  path ='E:/data/output/top100users_alltime_maike_test_all/preprocessing/'):
    # (3) find missing trajectory points (i.e., stop segments)
    detector = mpd.TrajectoryStopDetector(trips)
    missing_stop_segments = detector.get_stop_segments(min_duration=timedelta(seconds=stop_secs), max_diameter=stop_distm)
    
    return missing_stop_segments

#%%
def get_segment_info(gdf, segmenttype):
    # note: modifies original df
    gdf['segment_type'] = segmenttype
    gdf = gdf.rename(columns={'tid': 'segment_id'})
    # remove timestamp from tid
    gdf['tid']= gdf['segment_id'].str.extract(r'(^[\w\d]+_\w+)(?=_\d{4}-\d{2}-\d{2})') # only keep date and uid as tid
    # remove split at segment id from tid
    gdf['tid'] = gdf['tid'].str.rsplit('_', n=1).str[0]

    return gdf