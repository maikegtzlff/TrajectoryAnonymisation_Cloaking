#%%
import os
os.chdir('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/mcp_metric/')

import pandas as pd

#%%
mcp_95_u_km2_r100150 = pd.read_parquet('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/mcp_metric/mcp_95_u_km2_r100150.parquet')
mcp_95_u_km2_r100150.rename(columns={'area': 'area_km2_afterc'}, inplace=True)
mcp_95_u_km2_r100150.drop('user_id', axis=1, inplace=True)
mcp_95_u_km2_r100150.head()
#%% get change in area
mcp_95_u_km2_nf = pd.read_parquet('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/mcp_metric/mcp_95_t_nf_km2.parquet')
mcp_95_u_km2_nf.rename(columns={'area': 'area_km2_nf'}, inplace=True)
mcp_95_u_km2_nf.drop('cloaking_method', axis=1, inplace=True)
mcp_95_u_km2_nf.head()
#%%
mcp_95_u_km2_r100150 = mcp_95_u_km2_r100150.merge(mcp_95_u_km2_nf, on='id')
#%%
mcp_95_u_km2_r100150['dif_mcp_area_km2'] = mcp_95_u_km2_r100150['area_km2_afterc'] - mcp_95_u_km2_r100150['area_km2_nf']
mcp_95_u_km2_r100150['per_change_mcp_area'] = (mcp_95_u_km2_r100150['dif_mcp_area_km2'] /mcp_95_u_km2_r100150['area_km2_nf']*100).round(2)
mcp_95_u_km2_r100150.head()
#%% get min, max, median
mcp_95_u_km2_r100150.groupby(['cloaking_method'])['per_change_mcp_area'].agg(['min', 'median', 'max']).round(2).reset_index()


#%% change in RoG vs change in size of MCP
mcp_95_u_km2_r100150.head()
#%%
rog_mc_cloaked_shift_nf = pd.read_csv('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/RoG/RoG_shiftCenterOfMass_humobi/rog_mc_cloaked_shift_nf.csv')
rog_mc_cloaked_shift_nf.head()
#%%
print(len(mcp_95_u_km2_r100150)) # only for range 100,151
print(len(rog_mc_cloaked_shift_nf))
mcp_95_u_km2_r100150 = mcp_95_u_km2_r100150.merge(rog_mc_cloaked_shift_nf, left_on =['id', 'cloaking_method'], right_on=['user_id', 'cloaking_method']) 
print(len(mcp_95_u_km2_r100150))
#%% scatterplot
mcp_95_u_km2_r100150[['SigLoc', 'cloaking_radius']] = mcp_95_u_km2_r100150['cloaking_method'].str.split('_', expand=True)
mcp_95_u_km2_r100150['sigLoc_int'] = mcp_95_u_km2_r100150['SigLoc'].str.split('sigLoc').str[0].astype(int)
mcp_95_u_km2_r100150.head()
#%% get change in RoG from Humobi (no repeat cloaking)
mcp_95_u_km2_r100150['dif_rog_km_humobi'] = mcp_95_u_km2_r100150['c_rog_km_humobi'] - mcp_95_u_km2_r100150['nf_rog_km_humobi']
mcp_95_u_km2_r100150['per_dif_rog_km_humobi'] = (mcp_95_u_km2_r100150['dif_rog_km_humobi']/mcp_95_u_km2_r100150['nf_rog_km_humobi']*100).round(2)
mcp_95_u_km2_r100150.head()

#%%
import seaborn as sns
import matplotlib.pyplot as plt

plt.style.use('ggplot')
sns.set(style='whitegrid')
plt.figure(figsize=(8, 6)) 

#%% scatterplot x: shiftin center of mass, y: change in rog

grouped = mcp_95_u_km2_r100150.groupby(['cloaking_radius'])

for u, gdf in grouped:
    cr = gdf.cloaking_radius.unique()[0]
    
    sns.scatterplot(data=gdf, x='per_dif_rog_km_humobi', y='per_change_mcp_area', hue='sigLoc_int', palette='viridis', alpha=0.5)
    plt.title(f'Cloaked at {cr}')
    plt.legend(title = 'level of significance cloaked', bbox_to_anchor=(1.05, 1.0), loc='upper left')
    plt.xlabel('Change (%) in size of 95% MCP')
    plt.ylabel('Change (%) in RoG')
    plt.show()