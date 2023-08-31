
#%% import packages and set working directory
import os
import numpy as np
import pandas as pd 
import geopandas as gpd
import shapely
import shapely.geometry

import skmob
from skmob.measures.individual import radius_of_gyration

import maskmypy 
from maskmypy import Donut
# set wd
#os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.chdir('/Volumes/UNTITLED')



#%%# load data
t = pd.read_csv('Output_280723/A_1_8_03_top100_ftdf_150kmh_noisefiltered_ranked_trajlength_samplingrate.csv')

# add datetime
t['datetime_akl_tz_dt'] = pd.to_datetime(t['datetime_akl_tz']) 
print('currently no timezone assigned? ', t['datetime_akl_tz_dt'].dt.tz)
t['datetime_akl_tz_dt'] = t['datetime_akl_tz_dt'].dt.tz_convert('Pacific/Auckland')
print('currently no timezone assigned? ', t['datetime_akl_tz_dt'].dt.tz)
print(t.dtypes)

t.head()

#%%
t_gdf = gpd.GeoDataFrame(
    t, geometry=gpd.points_from_xy(t.lng, t.lat))

# set crs
t_2193_r = t_gdf.set_crs(4326, allow_override=True).to_crs(2193)
print(t_2193_r.crs)
print(t_2193_r.head())
t_2193_r.head(250).plot()


#%% look at cluster centroids to create gfd of potentially sensitive locations
c = t_2193_r[t_2193_r['centroid'].notnull()]
c.head()

# set geometry column to centroids, ensure crs is correct
c['centroid_geometry'] = [shapely.geometry.Point(xy) for xy in zip(c.centroid_lng, c.centroid_lat)] 

c = c.set_geometry('centroid_geometry')
print('crs after setting geometry to centroids: ', c.crs)

c_2193 = c.set_crs(4326, allow_override=True).to_crs(2193)
print('crs after setting the crs', c_2193.crs)
c_2193.plot() # plot of all centroids

#%% clean up centroid gdf
#one point representing the centroid of a cluster - not multiple
c_2193['centroids_d']=c_2193.duplicated(subset=['cluster_id']) # cluster_id is unique for each user (cluster + uid)
c_2193_u = c_2193.loc[c_2193['centroids_d'] == False]
print('Number of users in sample: ', c_2193_u.uid.nunique()) # 100
print('Number of centroids in sample: ', c_2193_u.centroid.nunique()) # 2051

#%% function for haversine distance
# https://stackoverflow.com/questions/66296081/how-to-pass-columns-in-two-data-frames-to-haversine-function
# Feb 20, 2021 j-i-l

#import pandas as pd
#import numpy as np

def haversine_array(lon1, lat1, lon2, lat2):
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees)
    """
    # convert decimal degrees to radians 
    lon1, lat1, lon2, lat2 = map(lambda x: x/360.*(2*np.pi), [lon1, lat1, lon2, lat2])
    # haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = np.sin(dlat/2)**2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon/2)**2
    c = 2 * np.arcsin(np.sqrt(a)) 
    km = 6367 * c
    return km

#%%
def get_donut(gdf_sig, maxd, donutmethod):
    donutmask = Donut(
        gdf_sig, # Name of the sensitive geodataframe
        max_distance=maxd, # The maximum possible distance that points are displaced
        donut_ratio=0.5, # The ratio used to define the minimum distance points are displaced
        distribution='uniform', # The distribution to use when displacing points. Other options include 'gaussian' and 'areal'. 'Areal' distribution means points are more likely to be displaced further within the range.
        #container=container # Optional, a geodataframe used to ensure that points do not leave a particular area.
    )

    donutmask.execute()
    donutmask = donutmask.masked

    # add a column for the displacement parameters
    donutmask['max_disp'] = round(maxd)
    donutmask['min_disp'] = round(maxd * 0.5)
    donutmask['method'] = donutmethod + str(maxd * 0.5)

    # get crs
    print('crs of donutmask: ', donutmask.crs)
    # set crs for lat lng columns
    # epsg:2193 crs is a projected coordinate reference system with linear units (ft in this case). As folium (i.e. leaflet.js) by default accepts values of latitude and longitude (angular units) as input, we need to project the geometry to a geographic coordinate system first.
    # Use WGS 84 (epsg:4326) as the geographic coordinate system
    donutmask_4326 = donutmask.to_crs(4326)
    print('crs after reprojection: ', donutmask_4326.crs)
    
    # calculate the distance between raw and masked points
    # get lat and long of displaced points
    donutmask_4326['lng_d_4326'] = donutmask_4326.geometry.x
    donutmask_4326['lat_d_4326'] = donutmask_4326.geometry.y
    # check that points have been displaced
    print('raw centroid equals displaced point (False):', donutmask_4326['lat_d_4326'].equals(donutmask_4326['lat'])) # expect Fasle
    # calculate haversine distance
    lon1 = donutmask_4326['centroid_lng'].astype(float)
    lat1 = donutmask_4326['centroid_lat'].astype(float)
    lon2 = donutmask_4326['lng_d_4326'].astype(float)
    lat2 = donutmask_4326['lat_d_4326'].astype(float)
    donutmask_4326['haversine_dist_km'] = haversine_array(lon1, lat1, lon2, lat2)
    donutmask_4326['haversine_dist_m'] = donutmask_4326['haversine_dist_km'] * 1000

    # set crs to 2193
    donutmask_2193 = donutmask_4326.to_crs(2193)
    print('back to 2193: ', donutmask_2193.crs)

    return(donutmask_2193)

#%%
def get_donut_trajectory(c_donutmasked, t_gdf):
    # c_donutmasked = displaced centroids

    # remove clustered points from gdf
    print('number of raw trajectory points: ', t_gdf.shape[0])
    print('number of raw trajectory points: ', t_gdf.point_id.nunique())
    t_gdf_wc = t_gdf.loc[t_gdf['cluster_id'].isna()]
    print('number of raw trajectory points: ', t_gdf_wc.shape[0])
    print('number of raw trajectory points: ', t_gdf_wc.point_id.nunique())

    print('number of points removed: ', t_gdf.shape[0] - t_gdf_wc.shape[0])
    print('number of points removed: ', t_gdf.point_id.nunique() - t_gdf_wc.point_id.nunique())

    # add displaced centroids to gdf
    t_gdf_dc = pd.concat([t_gdf_wc, c_donutmasked])
    print('number of points in combined gdf: ', t_gdf_dc.shape[0])
    print('number of points in combined gdf: ', t_gdf_dc.point_id.nunique())

    # add infos on donut masking parameters
    m_p = c_donutmasked.method.unique()
    t_gdf_dc['method'] =  t_gdf_dc['method'].fillna(m_p[0])

    # one column for new geometry (displaced centroids plus raw trajectories)
    t_gdf_dc['lat_dm'] = t_gdf_dc['lat_d_4326'] # latitude of displaced centroid
    t_gdf_dc['lat_dm'] = t_gdf_dc['lat_dm'].fillna(t_gdf_dc['lat']) # fill NaN with raw trajectories
    t_gdf_dc['lng_dm'] = t_gdf_dc['lng_d_4326'] # latitude of displaced centroid
    t_gdf_dc['lng_dm'] = t_gdf_dc['lng_dm'].fillna(t_gdf_dc['lng']) # fill NaN with raw trajectories

    # set geometry based on combined lat lng
    t_gdf_dc['dm_geometry'] = gpd.points_from_xy(t_gdf_dc['lng_dm'], t_gdf_dc['lat_dm'])
    t_gdf_dc = t_gdf_dc.set_geometry('dm_geometry')

    # set crs
    print('current crs: ', t_gdf_dc.crs)
    t_gdf_dc_2193 = t_gdf_dc.set_crs(4326, allow_override=True).to_crs(2193)
    print('current crs: ', t_gdf_dc_2193.crs)

    return(t_gdf_dc_2193)


#%%
#%% sensitive locations = cluster centroids of rank 1-2
c_2193_u_top2 = c_2193_u.loc[c_2193_u['rank_5050_round_down'] <= 2] # trajectory points in top 2 ranks - centroid geometry!

#%%
centroids = c_2193_u_top2
d_method = 'd_top2_mind_'
trajectories = t_2193_r 

min_displacement_m = [150, 200, 250, 300, 500]
max_displacement_m = (pd.Series(min_displacement_m)*2).tolist()

donut_masking_list = []
rg_list = []
#%%
for maxdist in max_displacement_m:
    print('maximum displacement in m: ', round(maxdist))
    print('minimum displacement in m: ', round(maxdist * 0.5)) # donut_ratio=0.5

    donutmasked_c = get_donut(centroids, maxdist, donutmethod=d_method) # displacing sensitive centroids
    donutmasked_t = get_donut_trajectory(donutmasked_c, trajectories) # replacing clustered points from raw trajectory with displaced centroid

    # append to list
    donut_masking_list.append(donutmasked_t)

    # calculate radius of gyration
    rg = radius_of_gyration(donutmasked_t)
    # add a column for the displacement parameters
    rg['max_disp'] = round(maxdist)
    rg['min_disp'] = round((maxdist * 0.5))
    rg['method'] = d_method + str(maxdist * 0.5)

    rg_list.append(rg) # append to list

  
# lists to df - must be subset by donut masking methoc (= ['method'])
top2_donut = pd.concat(donut_masking_list) 
top2_donut_rg = pd.concat(rg_list) 


#%% top 5 significant locations
#%% sensitive locations = cluster centroids of rank 1-5
c_2193_u_top5 = c_2193_u.loc[c_2193_u['rank_5050_round_down'] <= 5] # trajectory points in top 5 ranks - centroid geometry!

#%%
centroids = c_2193_u_top5
d_method = 'd_top5_mind_'
trajectories = t_2193_r 

min_displacement_m = [150, 200, 250, 300, 500]
max_displacement_m = (pd.Series(min_displacement_m)*2).tolist()

donut_masking_list = []
rg_list = []
#%%
for maxdist in max_displacement_m:
    print('maximum displacement in m: ', round(maxdist))
    print('minimum displacement in m: ', round(maxdist * 0.5)) # donut_ratio=0.5

    donutmasked_c = get_donut(centroids, maxdist, donutmethod=d_method) # displacing sensitive centroids
    donutmasked_t = get_donut_trajectory(donutmasked_c, trajectories) # replacing clustered points from raw trajectory with displaced centroid

    # append to list
    donut_masking_list.append(donutmasked_t)

    # calculate radius of gyration
    rg = radius_of_gyration(donutmasked_t)
    # add a column for the displacement parameters
    rg['max_disp'] = round(maxdist)
    rg['min_disp'] = round((maxdist * 0.5))
    rg['method'] = d_method + str(maxdist * 0.5)

    rg_list.append(rg) # append to list

  
# lists to df - must be subset by donut masking methoc (= ['method'])
top5_donut = pd.concat(donut_masking_list) 
top5_donut_rg = pd.concat(rg_list) 



#%%
print(top2_donut.method.unique())
print(top5_donut.method.unique())

print(top2_donut.groupby(['method'])['nzl'].count()) # count of data points by masking method
top2_donut.groupby(['method','uid'])['nzl'].count().to_frame() # count of data points by user and masking method

#%%
# combine top 2 and top 2 masking
top_donut = pd.concat([top2_donut, top5_donut]) 
print(len(top2_donut)+len(top5_donut)-len(top_donut))
print(top_donut.method.unique())
top_donut.head()

#%% add raw trajectory length and raw radius of gyration based on uid
# get trajectory length for user (sum of all trajectory length)
t_2193_r_tid = t_2193_r.drop_duplicates(subset=['tid'])
t_2193_r_u_tkm = t_2193_r_tid.groupby(['uid'])['traj_length_km'].sum().to_frame().reset_index()
t_2193_r_u_tkm.rename(columns={'traj_length_km':'raw_traj_length_km_u_sum'}, inplace=True)

# get raidus of gyration for raw trajectories
rog = radius_of_gyration(t_2193_r)
rog.rename(columns={'radius_of_gyration':'raw_radius_of_gyration_km'}, inplace=True)

# combine rog and trajectory length info one df
t_2193_r_u_tkm_rog = t_2193_r_u_tkm.merge(rog, how='left', on='uid')

# get raw number of trajectory points per user
t_2193_r_n = t_2193_r.groupby(['uid'])['nzl'].count().to_frame().reset_index()
t_2193_r_n.rename(columns={'nzl':'n_raw'}, inplace=True)

# add to rog and trajectory length df
t_2193_r_u_tkm_rog_n = t_2193_r_u_tkm_rog.merge(t_2193_r_n, how='left', on='uid')

# get median sampling rate by user
t_2193_r_tid_sec = t_2193_r_tid.groupby(['uid'])['traj_sampling_s'].median().to_frame().reset_index()
t_2193_r_tid_sec.rename(columns={'traj_sampling_s':'u_median_traj_sampling_s'}, inplace=True)

# add to rog, traj length, n count df
t_2193_r_u_tkm_rog_n_s = t_2193_r_u_tkm_rog_n.merge(t_2193_r_tid_sec, how='left', on='uid')
print(len(t_2193_r_u_tkm_rog_n) -len(t_2193_r_u_tkm_rog_n_s))
t_2193_r_u_tkm_rog_n_s

# add trajectory length and rog info to donut masked data
top_donut_rawinfo = top_donut.merge(t_2193_r_u_tkm_rog_n_s, how='left', on='uid')
print(len(top_donut)-len(top_donut_rawinfo))

# adding column for unqiue uid identifier by method
top_donut_rawinfo['method_uid'] = top_donut_rawinfo['method'] + '_' + top_donut_rawinfo['uid']
top_donut_rawinfo

#%% get number of trajectory points by user after masking
top_donut_n = top_donut_rawinfo.groupby(['method_uid'])['nzl'].count().to_frame().reset_index()
top_donut_n.rename(columns={'nzl':'n_after'}, inplace=True)
# add to masked df
top_donut_rawinfo_n = top_donut_rawinfo.merge(top_donut_n, how='left', on='method_uid')
print(len(top_donut_rawinfo)-len(top_donut_rawinfo_n))

# calculate total information loss per user
top_donut_rawinfo_n['per_informationloss']= 100 - (100/top_donut_rawinfo_n['n_raw'])*top_donut_rawinfo_n['n_after']
top_donut_rawinfo_n
#%%
top_donut_rawinfo_n.to_csv('Output_280723/A_1_8_03_top100_ftdf_150kmh_nf_donutmasking_trajectorypoints.csv', index=False) 


#%% drop duplicates
top_donut_informationloss = top_donut_rawinfo_n.drop_duplicates(subset=['method_uid'])
top_donut_informationloss
#%%
top_donut_informationloss.to_csv('Output_280723/A_1_8_03_top100_ftdf_150kmh_nf_donutmasking_informationloss.csv', index=False) 


#
















