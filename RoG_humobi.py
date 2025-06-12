#%%
import pandas as pd
import geopandas as gpd

import humobi
from humobi.structures import trajectory as tr
from humobi.measures.individual import *
from humobi.measures.collective import *

import warnings
warnings.filterwarnings('ignore')

import os
os.chdir('C:/Users/mgat650/OneDrive - The University of Auckland/DataProcessing/MovementAnonymisation/RoG/')

#%%
%%time
# CONVERT FROM DATAFRAME
t_df = pd.read_csv('280824_230524_150524_maike_test_all_noisefiltered_droppedDuplicatesUidLatLngUnix.csv')  # LOAD DATA USING pd.read_csv

#%%
#u_sample = t_df[t_df['uid'].isin(['E0c5f086b656acb16469a988e639119a3fbf73bb', '47304939bf6162effb1f812959fb20398a098145'])]
#u_sample.uid.nunique()
#%% make geodata frame
t_df = gpd.GeoDataFrame(t_df, geometry=gpd.points_from_xy(t_df.lng, t_df.lat), crs='EPSG:4326')
print(t_df.crs)
print(t_df.geometry)
#t_df.head().explore() # Auckland

#%% work around problem: store orginal lat and long
### input gdf should be in right crs, set params when transforming to humobi sturcture
t_df = t_df.to_crs(2193)
print(t_df.crs)
t_df['lon_2193'] = t_df.geometry.x
t_df['lat_2913'] = t_df.geometry.y


#%%
grouped = t_df.groupby('uid')
l = []

for uid, gdf in grouped:
    print(uid)
    u1 = tr.TrajectoriesFrame(gdf, params= {'crs':2193, 'geom_cols': ['lat_2913','lon_2193']})  # CONVERT TO TRAJECTORIESFRAME

    rog = radius_of_gyration(u1, time_evolution=False).reset_index()
    rog.rename(columns={'index': 'user_id', 0:'nf_rog_m_humobi'}, inplace=True) 
    #rog_time = radius_of_gyration(u1, time_evolution=True)

    # center of mass
    mc = center_of_mass(u1).reset_index()
    mc.rename(columns={0:'nf_CenterOfMass_2913_humobi'}, inplace=True) # correct rog

    #merge and append to list
    mcrog = mc.merge(rog, on = 'user_id')

    l.append(mcrog)

mcrog_df = pd.concat(l)
mcrog_df
#%% save rog and center of mass
mcrog_df.to_csv('nf_RoG_CenterOfMass_humobi_280824_230524_150524_maike_test_all_noisefiltered_droppedDuplicatesUidLatLngUnix.csv', index=False)

# %%
