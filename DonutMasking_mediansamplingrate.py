#%% import packages and set working directory
import os
import numpy as np
import pandas as pd 
import geopandas as gpd
import shapely

import matplotlib.pyplot as plt
from matplotlib import rcParams
plt.style.use("ggplot")
rcParams['figure.figsize'] = (12, 6)

import skmob
from skmob.measures.individual import radius_of_gyration

import maskmypy
from maskmypy import Donut

#%% set working directory
#os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.chdir('C:/Users/Anaconda/OneDrive - The University of Auckland/DataProcessing/HDrive_copy_160623/')
os.getcwd()

#%% load data
t = pd.read_csv('Filtering/t_2193_u_sig_A_20_28_04.csv')  # users must have at least one significant location
t['datetime_nz_dt'] = pd.to_datetime(t['datetime'])
t_gdf = gpd.GeoDataFrame(
    t, geometry=gpd.points_from_xy(t.lng, t.lat))

# set crs
t_2193 = t_gdf.set_crs(4326, allow_override=True).to_crs(2193)
print(t_2193.crs)
print(t_2193.head())
t_2193.head(250).plot()



#%% MEDIAN SAMPLING RATE
t_2193_u60 = t_2193.loc[t_2193['median_time_diff_s_id'] < 60]
t_2193_o60 = t_2193.loc[t_2193['median_time_diff_s_id'] >= 60]

# sensitive locations = centroids of clusters
# UNDER 60 SECONDS
c_gdf_u60 = gpd.GeoDataFrame(
    t_2193_u60, geometry=gpd.points_from_xy(t_2193_u60.centroid_lng, t_2193_u60.centroid_lat))
# set crs
c_u60_2193 = c_gdf_u60.set_crs(4326, allow_override=True).to_crs(2193)
print(c_u60_2193.crs)
#print(c_u60_2193.head())
#c_u60_2193.head(100000).plot()
# only one point per centroid
c_u60_2193['cluster_id_d'] = c_u60_2193.duplicated(subset=['cluster_id']) 
# keep False (not duplicated/ first occurance)
c_u60_2193_u = c_u60_2193.loc[c_u60_2193['cluster_id_d'] == False]
c_u60_2193_u.head()

# OVER 60 SECONDS
c_gdf_o60 = gpd.GeoDataFrame(
    t_2193_o60, geometry=gpd.points_from_xy(t_2193_o60.centroid_lng, t_2193_o60.centroid_lat))
# set crs
c_o60_2193 = c_gdf_o60.set_crs(4326, allow_override=True).to_crs(2193)
print(c_o60_2193.crs)
#print(c_u60_2193.head())
#c_u60_2193.head(100000).plot()
# only one point per centroid
c_o60_2193['cluster_id_d'] = c_o60_2193.duplicated(subset=['cluster_id']) 
# keep False (not duplicated/ first occurance)
c_o60_2193_u = c_o60_2193.loc[c_o60_2193['cluster_id_d'] == False]
c_o60_2193_u.head()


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
#c_2193_u_top2 = c_2193_u.loc[c_2193_u['rank_5050'] <= 2] # trajectory points in top 2 ranks - centroid geometry!
# under 60 seconds
c_u60_2193_u_top2 = c_u60_2193_u.loc[c_u60_2193_u['rank_5050'] <= 2] # trajectory points in top 2 ranks - centroid geometry!
c_u60_2193_u_top5 = c_u60_2193_u.loc[c_u60_2193_u['rank_5050'] <= 5] # trajectory points in top 2 ranks - centroid geometry!

# over 60 seconds
c_o60_2193_u_top2 = c_o60_2193_u.loc[c_o60_2193_u['rank_5050'] <= 2] # trajectory points in top 2 ranks - centroid geometry!
c_o60_2193_u_top5 = c_o60_2193_u.loc[c_o60_2193_u['rank_5050'] <= 5] # trajectory points in top 5 ranks - centroid geometry!

#%%
centroids = c_o60_2193_u_top2
d_method = 'd_o60_top2_mind_'
trajectories = t_2193_o60

min_displacement_m = [150, 200, 250, 300, 500]
max_displacement_m = (pd.Series(min_displacement_m)*2).tolist()

donut_masking_list = []
rg_list = []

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
top2_donut_o60 = pd.concat(donut_masking_list) 
top2_donut_o60_rg = pd.concat(rg_list) 

#%%
top2_donut_o60.head()

#%% look at one distance
#d_top2_mind_150 = top2_donut.loc[top2_donut['method']== 'd_top2_mind_150.0']
#print(d_top2_mind_150.shape[0]) # 2,250,085
#print(d_top2_mind_150.point_id.nunique()) # 2,250,085
#print('number of points removed: ', t_2193.shape[0] - d_top2_mind_150.shape[0]) # 20,131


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
donut_p_l = top2_donut_o60['method'].unique()

donut_gdf = top2_donut_o60
raw_t = t_2193_o60

donut_il_l = []

for donut_p in donut_p_l:
    # subset data by donut masking parameter
    donut_m = donut_gdf.loc[donut_gdf['method'] == donut_p]

    # apply get_information_loss function
    donut_il_p = get_information_loss(raw_t, donut_m, donut_p) # more points after masking than before masking...
    # append to list
    donut_il_l.append(donut_il_p) # append to list

  

# lists to df
donut_il_df = pd.concat(donut_il_l)
donut_il_df

#%% cloaking: metrics table
#il_a_r_csv = pd.read_csv('Output/Masking/Metrics/dist_Cloaking_sig_informationloss_all_r.csv') 
#il_a_r_csv = pd.read_csv('Output/Masking/Metrics/cloaked_donut_metrics.csv') 
#il_a_r_csv

#%% adding missing info to df and combinig dfs
donut_il_df.insert(1, 'data_sample', 'over 60 seconds')
#print(il_a_r_csv.columns)
donut_il_df_r = donut_il_df[['method', 'data_sample', 'total_n_pts', 'min_n_pts_u', 'max_n_pts_u',
       'mean_n_pts_u', 'median_n_pts_u', 'stdv_n_pts_u', 'min_r_gyr_km',
       'max_r_gyr_km', 'mean_r_gyr_km', 'median_r_gyr_km', 'stdv_r_gyr_km',
       'total_n_pts_lst', 'total_per_pts_lst', 'min_per_pts_lst_u',
       'max_per_pts_lst_u', 'mean_per_pts_lst_u', 'median_per_pts_lst_u',
       'stdv_per_pts_lst_u']].copy()
donut_il_df_r
#%%
il = pd.concat([il_o60_t5, donut_il_df_r])
il
#%%
il_o60_t2t5 #= il

#%% write table of metrics to csv
il_csv = il.round(2)
il_csv.to_csv('Output/Masking/Metrics/t_2193_u_sig_cloaked_donut_metrics_inclt2.csv', index=False)  





#%% look at one user
rg_top2_donut.head()
#%%
print(top2_donut.method_method.unique())
raw_u = t_2193.loc[t_2193['uid']=='0074128b05b85d0c2f20813a613b1c029845a3cc']
donut_u = top2_donut.loc[(top2_donut['method_method']== 'd_top2_mind_200.0') & (top2_donut['uid']=='0074128b05b85d0c2f20813a613b1c029845a3cc') ] # masking minimum distance 200 m

print(raw_u.shape[0]) # 900 trajectory points in raw data
print(raw_u.point_id.nunique())
print(donut_u.point_id.nunique()) # 896 unique points in donut masked sample
print(donut_u.shape[0]) # 896 points in donut masked sample - twice as many as unique points

print('number of points lost due to donut masking: ', raw_u.point_id.nunique() - donut_u.point_id.nunique() )

#%%
displaced_c = donut_u.dropna(subset=['haversine_dist_km'])
print(displaced_c.crs) # no crs assigned
displaced_c.geometry
#%%
# epsg:2193 crs is a projected coordinate reference system with linear units (ft in this case). As folium (i.e. leaflet.js) by default accepts values of latitude and longitude (angular units) as input, we need to project the geometry to a geographic coordinate system first.
# Use WGS 84 (epsg:4326) as the geographic coordinate system
displaced_c_4326 = displaced_c.set_crs(2193, allow_override=True).to_crs(4326)
print(displaced_c_4326.crs)
displaced_c_4326.head()
#%%
displaced_c_4326['lng_cmbnd_4326'] = displaced_c_4326.geometry.x
displaced_c_4326['lat_cmbnd_4326'] = displaced_c_4326.geometry.y

displaced_c_4326




#%%
t_2193_c = t_2193.dropna(subset=['cluster_id']) # only keep clusters
t_2193_c_u = t_2193_c.loc[t_2193_c['uid']=='0074128b05b85d0c2f20813a613b1c029845a3cc']
t_2193_wc_u = t_2193_wc.loc[t_2193_wc['uid']=='0074128b05b85d0c2f20813a613b1c029845a3cc']
#%% mapping donut masking for one user with a small radius of gyration
# 00aacb1dd6b6fc6629f14c51ac70222f71f7dfba
import folium

m = folium.Map(location=[-36.850109, 174.767700], width= '100%', height= '100%', tiles= 'cartodbpositron')

locations_d = list(zip(displaced_c_4326.lat_cmbnd_4326, displaced_c_4326.lng_cmbnd_4326))
locations_r = list(zip(raw_u.lat, raw_u.lng))
locations_c = list(zip(t_2193_wc_u.lat, t_2193_wc_u.lng))
clusters = list(zip(t_2193_c_u.lat, t_2193_c_u.lng))

for i in range(len(locations_r)):
    folium.CircleMarker(location=locations_r[i], radius=1, color='black').add_to(m)

for i in range(len(locations_c)):
    folium.CircleMarker(location=locations_c[i], radius=1, color='blue').add_to(m)

for i in range(len(clusters)):
    folium.CircleMarker(location=clusters[i], radius=1, color='red').add_to(m)

for i in range(len(locations_d)):
    folium.CircleMarker(location=locations_d[i], radius=1, color='purple', alpha = 0.5).add_to(m)

m

#%%