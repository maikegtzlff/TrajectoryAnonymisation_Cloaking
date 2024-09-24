#%%
import pandas as pd
import geopandas as gpd


import warnings
warnings.filterwarnings('ignore')

import os
os.chdir('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/RoG/nf_beforeCloaking_humobi/CenterOfMass/CenterOfMass')
#%%
from shapely import wkt

#%%
%%time
folder_path = 'RoG_CenterOfMass_humobi/'

l = []

# Loop through each file in the folder
for filename in os.listdir(folder_path):
    if filename.endswith('.csv'):
        # Construct the full file path
        file_path = os.path.join(folder_path, filename)
        print(file_path)
        
        # Read the CSV file
        RoG_CenterOfMass_humobi = pd.read_csv(file_path)
        
        # get geopandas df
        if 'nf_CenterOfMass_2913_humobi' in RoG_CenterOfMass_humobi.columns:
            RoG_CenterOfMass_humobi['geometry'] = RoG_CenterOfMass_humobi['nf_CenterOfMass_2913_humobi'].apply(wkt.loads)
            RoG_CenterOfMass_humobi_gdf = gpd.GeoDataFrame(RoG_CenterOfMass_humobi, crs='epsg:2193')
        else:
            RoG_CenterOfMass_humobi['geometry'] = RoG_CenterOfMass_humobi['c_CenterOfMass_2193_humobi'].apply(wkt.loads)
            RoG_CenterOfMass_humobi_gdf = gpd.GeoDataFrame(RoG_CenterOfMass_humobi, crs='epsg:2193')

        l.append(RoG_CenterOfMass_humobi_gdf)

#%% raw center of trajectories
nf_rog_mc = l[0].copy()
nf_rog_mc.head()
#%%
nf_rog_mc.reset_index(drop=True, inplace=True)
nf_rog_mc
#%%
nf_rog_mc['uid'] = nf_rog_mc['user_id']
nf_rog_mc.set_index('uid', inplace=True)
nf_rog_mc.head()
#%% remove raw data from list
l.pop(0)
print(len(l))
#%%
rog_mc_cloaked = pd.concat(l)
rog_mc_cloaked.head()
#%% create meaningful index
rog_mc_cloaked['uid_cloaked'] = rog_mc_cloaked['user_id'] +'_'+ rog_mc_cloaked['cloaking_method']
rog_mc_cloaked.head()
#%%
rog_mc_cloaked.set_index('uid_cloaked', inplace=True)


#%% get shift in center of mass
# distance between points in nf_rog_mc and rog_mc_cloaked based on user_id
grouped = rog_mc_cloaked.groupby('user_id')

l_shift = []

for u, gdf in grouped:
    print(u)
    #gdf.reset_index(drop=True, inplace=True)

    # subset other df by user
    u_nf_rog_mc = nf_rog_mc[nf_rog_mc['user_id'] == u]
    #u_nf_rog_mc.reset_index(drop=True, inplace=True)
    print(u == u_nf_rog_mc.user_id.unique()[0])

    # Get distance by user
    dist = u_nf_rog_mc.geometry.apply(lambda g: gdf.distance(g))
    l_shift.append(dist)

#%%
l_shift[0]
#%% transverse?
l_shift[0].to_csv('shift_1.csv', index=True)
#%%


#%%
l_shift_t = []
for i in l_shift:
    shift_df_u = i.T
    shift_df_u.reset_index(inplace=True)
    shift_df_u.columns.values[1] = 'Shift_CenterOfMass'
    l_shift_t.append(shift_df_u)
CenterOfMass_shift_df = pd.concat(l_shift_t)
CenterOfMass_shift_df
#%% 
CenterOfMass_shift_df[['uid', 'cloaking_method']] = CenterOfMass_shift_df['uid_cloaked'].str.split('_', expand=True)
CenterOfMass_shift_df

#%% hausdorff distance?? 


#%% get change in rog 