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
#%% transverse
l_shift_t = []
for i in l_shift:
    shift_df_u = i.T
    shift_df_u.reset_index(inplace=True)
    shift_df_u.columns.values[1] = 'Shift_CenterOfMass'
    l_shift_t.append(shift_df_u)
CenterOfMass_shift_df = pd.concat(l_shift_t)
CenterOfMass_shift_df
#%% 
CenterOfMass_shift_df[['uid', 'cloaking_method']] = CenterOfMass_shift_df['uid_cloaked'].str.split('_', n=1, expand=True)
CenterOfMass_shift_df
#%% median shift by cloaking parameters
median_CenterOfMass_shift_df = CenterOfMass_shift_df.groupby(['cloaking_method'])['Shift_CenterOfMass'].agg(['min', 'median', 'max']).round(2).reset_index()
median_CenterOfMass_shift_df['median'] = (median_CenterOfMass_shift_df['median']/1000).round(2)
median_CenterOfMass_shift_df['min'] = (median_CenterOfMass_shift_df['min']/1000).round(2)
median_CenterOfMass_shift_df['max'] = (median_CenterOfMass_shift_df['max']/1000).round(2)

median_CenterOfMass_shift_df

#%% hausdorff distance?? 
#%% join shift to rog_mc_cloaked df
CenterOfMass_shift_df['Shift_CenterOfMass_km'] = (CenterOfMass_shift_df['Shift_CenterOfMass']/1000).round(2)
rog_mc_cloaked_shift = rog_mc_cloaked.merge(CenterOfMass_shift_df, on=['uid_cloaked', 'cloaking_method'])

print(len(rog_mc_cloaked)== len(rog_mc_cloaked_shift))
rog_mc_cloaked_shift

#%% attach info on trajectories before cloaking
print(len(nf_rog_mc) == nf_rog_mc.user_id.nunique())
nf_rog_mc.rename(columns={'geometry':'nf_CenterOfMass_2913_humobi_geom'}, inplace=True)
rog_mc_cloaked_shift_nf = rog_mc_cloaked_shift.merge(nf_rog_mc, on='user_id')
rog_mc_cloaked_shift_nf

#%% get change in rog 
# change in km
rog_mc_cloaked_shift_nf['rog_km_humobi_change'] = rog_mc_cloaked_shift_nf['c_rog_km_humobi'] - rog_mc_cloaked_shift_nf['nf_rog_km_humobi'] 
# change in percent
rog_mc_cloaked_shift_nf['rog_km_humobi_change_per'] = (rog_mc_cloaked_shift_nf['rog_km_humobi_change']/rog_mc_cloaked_shift_nf['nf_rog_km_humobi'] *100).round(2)
rog_mc_cloaked_shift_nf
#%%
median_rog_mc_cloaked_shift_nf = rog_mc_cloaked_shift_nf.groupby(['cloaking_method'])['rog_km_humobi_change_per'].agg(['min', 'median', 'max']).round(2).reset_index()
median_rog_mc_cloaked_shift_nf

#%% SCATTERPLOT
#%% split df by cloaking range

rog_mc_cloaked_shift_nf_plt = rog_mc_cloaked_shift_nf[['uid','cloaking_method', 'Shift_CenterOfMass_km', 'rog_km_humobi_change_per']].copy()
rog_mc_cloaked_shift_nf_plt[['SigLoc', 'cloaking_radius']] = rog_mc_cloaked_shift_nf_plt['cloaking_method'].str.split('_', expand=True)
rog_mc_cloaked_shift_nf_plt['sigLoc_int'] = rog_mc_cloaked_shift_nf_plt['SigLoc'].str.split('sigLoc').str[0].astype(int)

rog_mc_cloaked_shift_nf_plt.head()


#%%
import seaborn as sns
import matplotlib.pyplot as plt

plt.style.use('ggplot')
sns.set(style='whitegrid')
plt.figure(figsize=(8, 6)) 

#%% scatterplot x: shiftin center of mass, y: change in rog

grouped = rog_mc_cloaked_shift_nf_plt.groupby(['cloaking_radius'])

for u, gdf in grouped:
    cr = gdf.cloaking_radius.unique()[0]
    
    sns.scatterplot(data=gdf, x='Shift_CenterOfMass_km', y='rog_km_humobi_change_per', hue='sigLoc_int', palette='viridis', alpha=0.5)
    plt.title(f'Cloaked at {cr}')
    plt.legend(title = 'level of significance cloaked', bbox_to_anchor=(1.05, 1.0), loc='upper left')
    plt.xlabel('Shift in center of mass (km)')
    plt.ylabel('Change in RoG (%)')
    plt.show()

#%% boxplot shift in center of mass

boxplot = sns.boxplot(x='cloaking_radius', y='Shift_CenterOfMass_km', order=['range(100, 151)', 'range(200, 301)', 'range(400, 501)'], hue= 'sigLoc_int', palette='viridis', data=rog_mc_cloaked_shift_nf_plt)
# adjust transperncy viridis colour pallette
alpha_value = 0.7
for box in boxplot.patches:
    box.set_alpha(alpha_value)
plt.legend(title = 'level of significance cloaked', bbox_to_anchor=(1.05, 1.0), loc='upper left')
plt.xlabel('Cloaking radius (m)')
plt.ylabel('Shift in center of mass (km)')
# remove outliers
plt.title('removed shifts in center of mass over 20km')
plt.ylim(0,20)
plt.show()

#%%