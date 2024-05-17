#%% load libraries 
import movingpandas as mpd
mpd.show_versions()
import pandas as pd
import geopandas as gpd
#import folium
import numpy as np
from datetime import date, datetime, timedelta

#%%
import s_stopdetection as stpd
import s_clustering as clst

#%%
def get_stops_rank_clusters(df, stay_lenght_s, stay_diameter_m, cluster_km, cluster_minpts):
    '''' input: noise filtered trajectories'''

    # get stop points
    stop_points = stpd.get_mpd_stop_points(df, stay_lenght_s, stay_diameter_m)
    # cluster stop points
    stop_points_clustered =  clst.get_ranked_clusters(stop_points, cluster_km, cluster_minpts)

    return(stop_points_clustered)

#%%

