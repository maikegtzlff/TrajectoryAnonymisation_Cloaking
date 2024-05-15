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

def get_sig_locations(df, stay_lenght_s, stay_diameter_m):

    # get stop points
    stop_points = stpd.get_mpd_stop_points(df, stay_lenght_s, stay_diameter_m)
    # cluster stop points
    stop_points_clustered =  clst.get_cluster_by_user(stop_points, 0.06, 4)


    return()

