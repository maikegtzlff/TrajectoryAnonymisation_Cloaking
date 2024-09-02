######################################################################
############################## CLOAKING ##############################

#%% load libraries and data
import os
import pandas as pd
import geopandas as gpd
import datetime

import skmob # for noise filtering

import warnings
warnings.filterwarnings('ignore')

# set wd
os.chdir('D:/DataProcessing/CloakingTrajectories/')

#%% LOAD MINIMUM CONVEX HULL POLYGONS (95%, at least 5 observations per cluster)
#%% load data - input for cloaking
# noise filtered trajectories
traj_df_nf_a = pd.read_csv('output/UberNear/preprocessing/280824_230524_150524_maike_test_all_noisefiltered_droppedDuplicatesUidLatLngUnix.csv')
traj_gdf_nf_a = gpd.GeoDataFrame(traj_df_nf_a, geometry = gpd.points_from_xy(traj_df_nf_a.lng, traj_df_nf_a.lat), crs='EPSG:4326') 
traj_gdf_nf_a_2193 = traj_gdf_nf_a.to_crs(2193)
traj_gdf_nf_a_2193.crs

#%%

# ranked clusteres of stopped
c_dist_stp_r10 = pd.read_csv('output/UberNear/displacement/mcp/c_dist_stp_r10.csv')
c_dist_stp_r10 = gpd.GeoDataFrame(c_dist_stp_r10, geometry = gpd.points_from_xy(c_dist_stp_r10.lng_2193, c_dist_stp_r10.lat_2193), crs='EPSG:2193') 

#%% MCP (90,95, or 99%)
# 95% MCP
cp_gdf = gpd.read_file('output/UberNear/displacement/mcp/sfdf_cp_2.gpkg')
cp_gdf['centroid_type']='95mcp_centroid'

print(cp_gdf.crs)
print(cp_gdf.geometry)
# look at number of clusters
print(len(c_dist_stp_r10.drop_duplicates(subset=['cluster_id']))) # 840
print(cp_gdf.id.nunique()) # 828, lost some clusters because minimum number of points was not met *i.e.,at least 5 points

#%% cloak one user multiple times to show how cloaking area changes
import c_cloaking_ranges_return_cloakingarea as clk_area

from importlib import reload
reload(clk_area)
import c_RandomBuffer_range as dicplcmt
reload(dicplcmt)


#%%
%%time

# 95% MCP
cp_gdf = gpd.read_file('output/UberNear/displacement/mcp/sfdf_cp_2.gpkg')
cp_gdf['centroid_type']='95mcp_centroid'
traj_u = traj_gdf_nf_a_2193[traj_gdf_nf_a_2193['uid'] == '05001957978e7d64c4c542c191feb5e9d5365a13']
t_cloaked_95mcp_100_2_1,  t_cloakingarea_95mcp_100_2_1= clk_area.get_cloaked_traj(traj_u, c_dist_stp_r10, cp_gdf, range(100,150), 2)

m = t_cloaked_95mcp_100_2_1.explore()
t_cloakingarea_95mcp_100_2_1.explore(m=m, color='red')
m
#%%
t_cloakingarea_95mcp_100_2_1.head()

#%% cloaking the same significant locations multiple times to visualise randomness effect
# ensure mcp geometry is set to polygon
mcp_gdf_poly = cp_gdf.copy() #.set_geometry('mcp_geometry')
mcp_gdf_poly.geometry
#%%
traj_u = traj_gdf_nf_a_2193[traj_gdf_nf_a_2193['uid'] == '05001957978e7d64c4c542c191feb5e9d5365a13']
mcp_gdf_poly_u_1 = mcp_gdf_poly[mcp_gdf_poly['id'] == traj_u.uid.unique()[0] + '_1']
c_dist_stp_r10_u_1 = c_dist_stp_r10[c_dist_stp_r10['cluster_id'] == traj_u.uid.unique()[0] + '_1'] 
c_dist_stp_r10_u_1
#%% trajectory sample clipped to 2km around the cluster centroid
traj_u_r = gpd.read_file('output/UberNear/oneuser/user_clipped.geojson')


#%%
print(c_dist_stp_r10_u_1.geometry_centroid.nunique())
c = c_dist_stp_r10_u_1.drop_duplicates(subset='geometry_centroid')
c_gdf = gpd.GeoDataFrame(c, geometry = gpd.points_from_xy(c.centroid_lng_2193, c.centroid_lat_2193), crs='EPSG:2193') 
c_gdf
#c.set_geometry('geometry_centroid')
#c.geometry


#%% repeat cloaking 100 times
# no need to reload file, changed function so that input df is not manipulated
#cp_gdf = gpd.read_file('output/UberNear/displacement/mcp/sfdf_cp_2.gpkg')
#cp_gdf['centroid_type']='95mcp_centroid'
#mcp_gdf_poly = cp_gdf.copy()

t_cloaked_95mcp_100_1_l = []
t_cloakingarea_95mcp_100_1_l = []

for i in range(50):
    t_cloaked_95mcp_100_1,  t_cloakingarea_95mcp_100_1= clk_area.get_cloaked_traj(traj_u, c_dist_stp_r10, mcp_gdf_poly, range(100,150), 1)
    t_cloaked_95mcp_100_1['iteration'] = i
    t_cloakingarea_95mcp_100_1['iteration'] = i

    t_cloaked_95mcp_100_1_l.append(t_cloaked_95mcp_100_1)
    t_cloakingarea_95mcp_100_1_l.append(t_cloakingarea_95mcp_100_1)
    # geometry problem 
    # setting geometry does not work
    # mcp_gdf_poly = mcp_gdf_poly.set_geometry('mcp_geometry')
    # reload mcp with raw geometry
    mcp_gdf_poly = cp_gdf.copy()

t_cloaked_95mcp_100_1_l_gdf = pd.concat(t_cloaked_95mcp_100_1_l, ignore_index=True)
t_cloakingarea_95mcp_100_1_l_gdf = pd.concat(t_cloakingarea_95mcp_100_1_l, ignore_index=True)
t_cloakingarea_95mcp_100_1_l_gdf.head()



#%% map cloaking area and mcp CRASHES KERNEL
print(len(t_cloakingarea_95mcp_100_1_l_gdf)) # 50, should not crash kernel
t_cloakingarea_95mcp_100_1_l_gdf.explore(style_kwds={"fillOpacity": 0.01})
print(len(traj_u)) # 338,071 --> might crash kernel
#m = t_cloakingarea_95mcp_100_1_l_gdf.head().explore(legend = False, style_kwds={"fillOpacity": 0.1})
#traj_u.explore(m=m, column='tid', cmap='viridis', legend=False, style_kwds={"fillOpacity": 0.5})
#mcp_gdf_poly_u_1.explore(m=m, color='red')


#%% plot cloaking area
import matplotlib.pyplot as plt
#%% runs forever
%%time
#mcp_gdf_poly_u_1.set_geometry('mcp_geometry', inplace=True) # only one mcp
#mcp_gdf_poly_u_1.to_file('output/UberNear/oneuser/mcp_u.geojson', driver="GeoJSON")

#%%
# Plot trajectory points with transparency
ax = traj_u_r.plot(color='black', alpha=0.1, markersize=25, label='trajectory')

# Plot polygons with transparency - only the first 15 cloaking areas
t_cloakingarea_95mcp_100_1_l_gdf.plot(ax=ax, color='blue', alpha=0.02, edgecolor='black', figsize=(10, 6), label='random 100 cloaking area')
mcp_gdf_poly_u_1.plot(ax=ax, color='red', alpha=0.5, label='95% MCP')

# Set axis limits etc
ax.set_xlim(1.7685*1e6, 1.7689*1e6)
ax.set_ylim(-100+5.88e6, 200+5.88e6)
ax.set_xticks([])
ax.set_yticks([])
#ax.legend(['trajectory', '95% MCP', 'randomly placed 100m cloaking area '])

# add custom legend
from matplotlib.lines import Line2D
legend_elements = [
    Line2D([0], [0], color='blue', lw=8, alpha=0.1, label='possible cloaking areas (range 100 to 150m)'),
    Line2D([0], [0], color='red', lw=8, alpha=0.5, label='95% MCP at significant location'),
    Line2D([0], [0], marker='o', color='w', alpha=0.1, label='trajectory', markerfacecolor='black', markersize=5),
]
ax.legend(handles=legend_elements, loc='upper right')



# show plot
plt.show()
#%%

### HERE
##### cloaking all users
# change cloaking code so that all significant locations are cloaked at a different distance
# crashes - probably because trying to find a matching cloaking area for very large MCPs
#%%
%%time
from importlib import reload
reload(clk_area)

# cp gdf must be 'raw', i.e., load again if already used to ensure function works (geometry error otherwise, might be because geometry is changed from polygon to centroid)
cp_gdf = gpd.read_file('output/UberNear/displacement/mcp/sfdf_cp_2.gpkg')
cp_gdf['centroid_type']='95mcp_centroid'

# apply function: cloak trajectories
t_cloaked_95mcp_100_2, t_cloakingarea_95mcp_100_2_gdf = clk_area.get_cloaked_traj(traj_gdf_nf_a_2193, c_dist_stp_r10, cp_gdf, range(100,150), 2)
t_cloaked_95mcp_100_2

# all covered but some by increased claoking distance (21 out of 172/ 11%)
#%%
t_cloakingarea_95mcp_100_2_gdf.head()

######################################
###### something breaks the code #####
######################################
#%% number of clusters ranked 2 or higher
c_dist_stp_r10_nd = c_dist_stp_r10.drop_duplicates(subset='cluster_id')
print(c_dist_stp_r10_nd['rank'].value_counts())
print('number of clusters at rank 1 or 2: ', 86+86)
subset_df =  c_dist_stp_r10_nd[c_dist_stp_r10_nd['rank'] <=2]
subset_df
#%% look at cloaking areas bigger than the input parameter
t_cloaked_95mcp_100_2_increased = t_cloakingarea_95mcp_100_2_gdf.dropna(subset='increased_cloaking_distance_m')
t_cloaked_95mcp_100_2_increased
#%%
import folium
mcp_geom = t_cloaked_95mcp_100_2_increased.set_geometry('mcp_geometry')

m = mcp_geom.explore(color='red')
t_cloaked_95mcp_100_2_increased.explore(m=m, name='cloaking area')

folium.LayerControl().add_to(m)
m
#%% look at information loss per user
infoloss_95mcp_100m_2 = t_cloaked_95mcp_100_2.drop_duplicates(subset='uid')
infoloss_95mcp_100m_2.u_info_loss_per.unique()
#%% historgram of information loss
import seaborn as sns
from matplotlib import pyplot as plt
plt.style.use('ggplot') 

sns.histplot(data=infoloss_95mcp_100m_2, x='u_info_loss_per', binwidth=5)
plt.title('100m cloaking based on 95% MCP and the 2 most significant locations')
plt.xticks(ticks=[0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100], labels=['0', '10', '20', '30', '40', '50', '60', '70', '80', '90', '100'])
#infoloss_95mcp_100m_2['u_info_loss_per'].hist()
plt.xlabel('information loss in %')
plt.ylabel('frequency')

median_infoloss = infoloss_95mcp_100m_2['u_info_loss_per'].median()
plt.axvline(median_infoloss, color='blue', ls='--') 
min_ylim, max_ylim = plt.ylim()
plt.text(median_infoloss*1.03, max_ylim*0.9, 'median: {:.1f}% information loss'.format(median_infoloss))


plt.show()
# %%
