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

#%% add information on segment type etc to segment before exporting to parquet
def get_segment_info(gdf, segmenttype):
    # note: modifies original df
    gdf['segment_type'] = segmenttype
    gdf = gdf.rename(columns={'tid': 'segment_id'})
    # remove timestamp from tid
    gdf['tid']= gdf['segment_id'].str.extract(r'(^[\w\d]+_\w+)(?=_\d{4}-\d{2}-\d{2})') # only keep date and uid as tid
    # remove split at segment id from tid
    gdf['tid'] = gdf['tid'].str.rsplit('_', n=1).str[0]

    return gdf


#%% get segments of move
def get_traj_mov_seg(trips: mpd.TrajectoryCollection, stop_secs = 90, stop_distm = 50, path ='E:/data/output/top100users_alltime_maike_test_all/preprocessing/'):
# (2) splitting at stops: 90 seconds in 50m
    trips_stops = mpd.StopSplitter(trips).split(max_diameter=stop_distm, min_duration=timedelta(seconds=stop_secs)) #, min_length=0) 
    
    # to points
    trips_stops_segpoints = trips_stops.to_point_gdf()
    trips_stops_segpoints_info = get_segment_info(trips_stops_segpoints, 'movement')
    # save to parquet and delete 
    del trips_stops_segpoints
    trips_stops_segpoints_info.to_parquet(f'{path}movement_segments_segpoints.parquet')
    del trips_stops_segpoints_info

    # to lines
    trips_stops_seglines = trips_stops.to_traj_gdf()
    trips_stops_seglines_info = get_segment_info(trips_stops_seglines, 'movement')
    # save to parquet and delete 
    del trips_stops_seglines
    trips_stops_seglines_info.to_parquet(f'{path}movement_segments_seglines.parquet')
    del trips_stops_seglines_info

    
    #return trips_stops_segpoints_info, trips_stops_seglines_info


#%% get segments of stops
def get_traj_stop_seg(trips: mpd.TrajectoryCollection, stop_secs = 90, stop_distm = 50,  path ='E:/data/output/top100users_alltime_maike_test_all/preprocessing/'):
    # (3) find missing trajectory points (i.e., stop segments)
    detector = mpd.TrajectoryStopDetector(trips)
    missing_stop_segments = detector.get_stop_segments(min_duration=timedelta(seconds=stop_secs), max_diameter=stop_distm)
    
    # to points
    stop_segments_segpoints = missing_stop_segments.to_point_gdf()
    stop_segments_segpoints_info = get_segment_info(stop_segments_segpoints, 'short_stop')

    # save to parquet and delete 
    del stop_segments_segpoints
    stop_segments_segpoints_info.to_parquet(f'{path}stop_segments_segpoints.parquet')
    del stop_segments_segpoints_info


    # to lines
    stop_segments_segpoints_seglines = missing_stop_segments.to_traj_gdf()
    stop_segments_segpoints_seglines_info = get_segment_info(stop_segments_segpoints_seglines, 'short_stop')

    # save to parquet and delete 
    del stop_segments_segpoints_seglines
    stop_segments_segpoints_seglines_info.to_parquet(f'{path}stop_segments_segpoints_seglines.parquet')
    del stop_segments_segpoints_seglines_info
    

    #return stop_segments_segpoints_info, stop_segments_segpoints_seglines_info

#%%
def get_segmented_traj(movseg_gdf, stopseg_gdf, geomtype, path='E:/data/output/top100users_alltime_maike_test_all/preprocessing/'):
    traj_seg = pd.concat([movseg_gdf, stopseg_gdf])
    del movseg_gdf, stopseg_gdf # saving memory
    traj_seg = traj_seg.reset_index() # to get datetime column back
    
    if geomtype != 'lines':
        # duplicate point ids: same point classed as stop and movement segment --> drop movement points
        traj_seg = traj_seg.sort_values(by='segment_type', ascending=False)
        traj_seg = traj_seg.drop_duplicates(subset='point_id', keep='first')
    
    traj_seg.to_parquet(f'{path}traj_seg_seg{geomtype}.parquet')

    
