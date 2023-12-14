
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
os.chdir('H:/DataProcessing/MovementAnonymisation/')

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

#%% look at one parameter
d_top2_mind_150 = top2_donut.loc[top2_donut['method']== 'd_top2_mind_150.0']
#%%
print(d_top2_mind_150.shape[0]) # 2,250,085
print(d_top2_mind_150.point_id.nunique()) # 2,250,085
print('number of points removed: ', t_2193_r.shape[0] - d_top2_mind_150.shape[0]) # 20,131


#%% get information loss
#os.chdir('C:/Users/mgat650/OneDrive - The University of Auckland/DataProcessing/MovementAnonymisation/DonutMasking_160623/')
#from informationloss_function import get_information_loss
#os.chdir('H:/DataProcessing/MovementAnonymisation/')
# problem with pandas
#%%

def get_information_loss(tgdf, mgdf, mmethod, desc=True):
    '''
    calcualtes number of points lost
    tgdf = raw trajectory gdf (noise filtered etc)
    mgdf = masked trajectory gdf
    desc = argument to return description of information loss or information loss by users, True or False, default True
    '''
    # number of points before masking
    tgdf_count_u= tgdf.groupby(['uid']).size().reset_index(name='n_pts_raw')

    # number of points after masking
    mgdf_count_u = mgdf.groupby(['uid']).size().reset_index(name='n_pts_amasking')

    # join df and calculate number of points lost
    t_masked_diff = pd.merge(tgdf_count_u, mgdf_count_u, how="outer", on=['uid', 'uid'])
    t_masked_diff['diff_n_pts_amasking'] = t_masked_diff['n_pts_raw']-t_masked_diff['n_pts_amasking']
    # % of points lost
    t_masked_diff['diff_per_pts_amasking'] = t_masked_diff['diff_n_pts_amasking']/t_masked_diff['n_pts_raw']*100

    # radius of gyration
    m_rg = skmob.measures.individual.radius_of_gyration(mgdf)
    m_rg.rename(columns={'radius_of_gyration': 'radius_of_gyration_km'}, inplace= True)
    m_rg['radius_of_gyration_m'] = m_rg['radius_of_gyration_km'] * 1000 

    # join df 
    t_masked_diff_rg = pd.merge(t_masked_diff, m_rg, how="outer", on=['uid', 'uid'])

    # add masking mehod to df
    t_masked_diff_rg['Donut_method']=mmethod
    # drop duplicate uid and donut masking method 
    t_masked_diff_rg['uid_Donut_method']=t_masked_diff_rg['Donut_method'] + '_' + t_masked_diff_rg['uid']
    t_masked_diff_rg.drop_duplicates(subset=['uid_Donut_method'], inplace=True)


    # calculate information loss

    # deciding which df to return
    if desc == False:
        return(t_masked_diff_rg)
    elif desc == True:
        il_desc = pd.DataFrame(
            {'method': [mmethod], 
            # total number of points after masking
            'total_n_pts': [t_masked_diff_rg['n_pts_amasking'].sum()],
            'min_n_pts_u': [t_masked_diff_rg['n_pts_amasking'].min()],
            'max_n_pts_u': [t_masked_diff_rg['n_pts_amasking'].max()],
            'mean_n_pts_u': [t_masked_diff_rg['n_pts_amasking'].mean()], 
            'median_n_pts_u': [t_masked_diff_rg['n_pts_amasking'].median()], 
            'stdv_n_pts_u': [t_masked_diff_rg['n_pts_amasking'].std()], 
            # radius of gyration
            'min_r_gyr_km': [t_masked_diff_rg['radius_of_gyration_km'].min()],
            'max_r_gyr_km': [t_masked_diff_rg['radius_of_gyration_km'].max()],
            'mean_r_gyr_km': [t_masked_diff_rg['radius_of_gyration_km'].mean()], 
            'median_r_gyr_km': [t_masked_diff_rg['radius_of_gyration_km'].median()], 
            'stdv_r_gyr_km': [t_masked_diff_rg['radius_of_gyration_km'].std()], 
            # total number of points lost in data sample
            'total_n_pts_lst': [t_masked_diff_rg['diff_n_pts_amasking'].sum()],
            'total_per_pts_lst': [t_masked_diff_rg['diff_n_pts_amasking'].sum()/t_masked_diff_rg['n_pts_raw'].sum()*100],
            # total number of points (by user) removed
            'min_n_pts_lst_u': [t_masked_diff_rg['diff_n_pts_amasking'].min()],
            'max_n_pts_lst_u': [t_masked_diff_rg['diff_n_pts_amasking'].max()],
            'mean_n_pts_lst_u': [t_masked_diff_rg['diff_n_pts_amasking'].mean()], 
            'median_n_pts_lst_u': [t_masked_diff_rg['diff_n_pts_amasking'].median()], 
            'stdv_n_pts_lst_u': [t_masked_diff_rg['diff_n_pts_amasking'].std()],
            # percentage of points (by user) removed
            'min_per_pts_lst_u': [t_masked_diff_rg['diff_per_pts_amasking'].min()],
            'max_per_pts_lst_u': [t_masked_diff_rg['diff_per_pts_amasking'].max()],
            'mean_per_pts_lst_u': [t_masked_diff_rg['diff_per_pts_amasking'].mean()], 
            'median_per_pts_lst_u': [t_masked_diff_rg['diff_per_pts_amasking'].median()], 
            'stdv_per_pts_lst_u': [t_masked_diff_rg['diff_per_pts_amasking'].std()]             
            }

        )
        return(il_desc)
        
    else:
        print('desc must be True of False to return df')


#%% get information loss and radius of gyration metric

donut_p_l = top2_donut['method'].unique()

donut_gdf = top2_donut
raw_t = t_2193_r

donut_il_l = []

for donut_p in donut_p_l:
    # subset data by donut masking parameter
    donut_m = donut_gdf.loc[donut_gdf['method'] == donut_p]

    # apply get_information_loss function
    donut_il_p = get_information_loss(raw_t, donut_m, donut_p, desc=True) 
    # append to list
    donut_il_l.append(donut_il_p) # append to list

  

# lists to df
donut_il_df = pd.concat(donut_il_l)
donut_il_df


#%% top 5 significant locations
#%% sensitive locations = cluster centroids of rank 1-2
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

#%% look at one parameter
d_top5_mind_150 = top5_donut.loc[top5_donut['method']== 'd_top5_mind_150.0']
#%%
print(d_top5_mind_150.shape[0]) # 2,250,085
print(d_top5_mind_150.point_id.nunique()) # 2,250,085
print('number of points removed: ', t_2193_r.shape[0] - d_top5_mind_150.shape[0]) # 20,131

#%% get information loss and radius of gyration metric
donut_p_l = top5_donut['method'].unique()

donut_gdf = top5_donut
raw_t = t_2193_r

donut_il_t5_l = []

for donut_p in donut_p_l:
    # subset data by donut masking parameter
    donut_m = donut_gdf.loc[donut_gdf['method'] == donut_p]

    # apply get_information_loss function
    donut_il_p = get_information_loss(raw_t, donut_m, donut_p) # more points after masking than before masking...
    # append to list
    donut_il_t5_l.append(donut_il_p) # append to list

  

# lists to df
donut_il_t5_df = pd.concat(donut_il_t5_l)
donut_il_t5_df


#%% combine top 2 and top 5 dfs
donut_csv = pd.concat([donut_il_df, donut_il_t5_df])

donut_csv.round(2)
#%%
donut_csv.to_csv('Output_280723/A_1_8_03_top100_ftdf_150kmh_nf_dist_donutmasking_t5.csv', index=False) 

# geospatialPip environment



#%% combine top2 and top5 df
t_donut_df = pd.concat([top2_donut, top5_donut])
t_donut_df.to_csv('Output_280723/A_1_8_03_top100_ftdf_150kmh_nf_dist_donutmasking_points.csv', index=False) 

#%% add information loss and ['before_length_km', 'rg_km_raw'] to df
