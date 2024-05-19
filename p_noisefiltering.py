#%% load libraries and data
import skmob
import geopandas as gpd

from skmob.preprocessing import filtering


def nf_skmob(df, lng, lat, datetimecol, uidcol, tidcol, max_speed_kmh):
    # load data as gpd
    gdf_4326 = gpd.GeoDataFrame(
        df, geometry=gpd.points_from_xy(df[lng], df[lat]), crs='EPSG:4326')
    # create trajectories (TrajDaTaFrame in skmob)
    tdf_4326 = skmob.TrajDataFrame(gdf_4326, latitude=lat, longitude = lng, datetime=datetimecol, user_id=uidcol, trajectory_id=tidcol, crs={'init':'epsg:4326'}) 
    print(tdf_4326.crs)
    print(tdf_4326.geometry)

    # NOISE FILTERING in skmob
    # filter out all points with a speed (in km/h) from the previous point higher than 150 km/h - double the speed limit
    ftdf = filtering.filter(tdf_4326, max_speed_kmh=max_speed_kmh)
    print(ftdf.parameters)
    print('points deleted:', len(tdf_4326) - len(ftdf)) 
    print('points after noise filtering (max speed = 150 km/h) sample:', len(ftdf)) 
    print('final crs', ftdf.crs) 
    return(ftdf)

