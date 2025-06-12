from importlib import reload
reload(crndm)

#import c_RandomBuffer as crndm
import geopandas as gpd
from shapely import Point
import pandas as pd
import math
import random



def get_cloakedtraj(siglvl, stptsclstered_gdf,  tnf_gdf, clkingdist, maxdisplcmnt, mindisplcmnt):

    # subset trajectories based on significance level
    t_sig = stptsclstered_gdf.loc[stptsclstered_gdf['rank'] <= siglvl].reset_index(drop=True)

    # get buffer for cloaking
    cloakingarea= crndm.get_cloakingbuffer(t_sig, clkingdist, maxdisplcmnt, mindisplcmnt)

    # point in polygon and cloaking
    t_cloaked_list = [] # empty list
    grouped = tnf_gdf.groupby('uid')

    # 'subset' trajectories by user
    for u, t_u in grouped:
        print('name:', u) # uid
        print('number of points by user ', len(t_u))
        #print(type(t_u)) # gdf
        #print('group:', t_u) # contents of group / gdf

        # select buffers for this user
        cloakingarea_u = cloakingarea.loc[cloakingarea['uid'] == u].reset_index(drop=True)
        print('number of buffers based on x significant locations of user ', cloakingarea_u.shape[0]) # as many buffers as significant locations

        # point in polygon (pip) / spatial join
        # must have cloaking area
        if not cloakingarea_u.empty:

            # find points in polygon
            #points_within = gpd.sjoin(t_u, cloakingarea_u, predicate='within') # returns pandas not gdf
            points_intersect = gpd.sjoin(t_u, cloakingarea_u, predicate='intersects') # returns pandas not gdf

            # drop points in polygon / only keep points not in polygon
            cloaked_t = t_u[~t_u.point_id.isin(points_intersect.point_id.unique())]
            print('number of trajectory points removed for user: ', len(t_u)-len(cloaked_t))

            # appending to list
            t_cloaked_list.append(cloaked_t)

        else:
            print('user has no cloaking area')
        print('\n')

    cloaked_t_df = pd.concat(t_cloaked_list)
    # from df (after spatial join) to gpd
    cloaked_t_gdf = gpd.GeoDataFrame(cloaked_t_df, geometry=gpd.points_from_xy(cloaked_t_df.lng, cloaked_t_df.lat), crs='EPSG:4326')
    return(cloaked_t_gdf) # number of points after cloaking/ removed from df depends on random buffer / will be different depending on how buffer is placed.
