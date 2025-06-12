
#### function to remove trajectories near sensitive POIs ####
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import Polygon, LineString, MultiLineString

import osmnx as ox

import p_preprocessing as pping
from importlib import reload
reload(pping)

#%% get osm data by bbx
def get_osmpoi(place, health_tags = {'amenity': ['baby_hatch', 'clinic', 'doctors', 'hospital', 'social_facility']}):
    # get data from osm
    #gdf_healthcare = ox.geometries_from_polygon(bbx.geometry.iloc[0], tags=health_tags)
    gdf_healthcare = ox.geometries.geometries_from_place(place, tags=health_tags)
    # clean up df
    gdf_healthcare.reset_index(inplace=True)
    gdf_healthcare = gdf_healthcare[['osmid', 'element_type', 'geometry', 'amenity', 'name', 'social_facility', 'healthcare' ]].copy()
    
    return gdf_healthcare


#%% function A: download healthcare POI and represent points by buildings
def get_poi_poly(place, bldng_fttprnt_df, buffer_dist_m = 20,  poi_dist_m = 30, expected_crs=3857, health_tags = {'amenity': ['baby_hatch', 'clinic', 'doctors', 'hospital', 'social_facility']}):

    gdf_healthcare = get_osmpoi(place, health_tags)

    n_poi = gdf_healthcare.osmid.nunique()
    
    # ensure that crs are in meters
    gdf_healthcare = pping.get_crs_projected(gdf_healthcare, expected_crs)
    bldng_fttprnt_df = pping.get_crs_projected(bldng_fttprnt_df, expected_crs)

    print(f'gdf_healthcare crs {gdf_healthcare.crs}')
    print(f'bldng_fttprnt_df crs {bldng_fttprnt_df.crs}')

    # (2) join poing POI to building outlines
    # (2a) split pois by element type, keep ways and relation seperate from points
    poi_polygon = gdf_healthcare[(gdf_healthcare['element_type'] == 'way') | (gdf_healthcare['element_type'] == 'relation')]
    poi_polygon = poi_polygon.rename_geometry('active_geometry')
    poi_point = gdf_healthcare[(gdf_healthcare['element_type'] == 'node')]

    # (2b) join point poi to building footprint
    bldng_fttprnt_df = bldng_fttprnt_df.drop(columns='code')
    poi_bldng = gpd.sjoin(bldng_fttprnt_df, poi_point, how='inner', predicate='intersects', lsuffix='bldng', rsuffix='poi') # left to keep building footprint geometry
    poi_bldng = poi_bldng.drop(columns='index_poi')
    n_poi_bldng = poi_bldng.osmid.nunique()
    #print(f'n_poi_bldng: {n_poi_bldng}')
    # issue 1a: more building geometries than osm poi ids (i.e., same point poi assigned two building geometries)
    # dissolve, then link back to original df to regain info on osm_id but with new dissolved geometry, then drop duplicates
    poi_bldng_dis = poi_bldng.dissolve(by='osmid', aggfunc='sum', numeric_only=True) # aggfunc='sum' to prevent loss of osmid. osmid now in index
    poi_bldng_dis.reset_index(inplace=True) # reset index to get osmid column back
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
            pois_b_bldngftprnt = gpd.sjoin(bldng_fttprnt_df, poi_no_bldgng, how='inner', predicate='intersects', lsuffix='bldng', rsuffix='poi') # left to keep building footprint geometry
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

    #return poi_polygons
    # buffer 
    poi_polygons['buffered'] = poi_polygons.geometry.buffer(poi_dist_m)
    poi_polygons['geom_buffer_dist_m'] = poi_dist_m
    poi_polygons_buffered = poi_polygons.set_geometry('buffered') # setting geometry to buffer

    return poi_polygons_buffered

