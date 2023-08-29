#%%
import os 

import matplotlib 
import matplotlib.pyplot as plt

os.chdir('H:/DataProcessing/MovementAnonymisation/Output_280723/')


#%% map trajectories of one user
# raw trajectory points
m = u_t_2193.explore(color='black')
# centroid of significant locations (5)
sig_loc_5_gdf_2193.explore(m=m, color='yellow')
# cloaked trajectories
print(u_c_t2_b500.crs)
print('number of tid', u_c_t2_b500.tid.nunique())
u_c_t2_b500.explore(m=m, column='tid')

# use folium to add layer control and change basemap
folium.LayerControl().add_to(m)  
folium.TileLayer('stamenterrain').add_to(m)

# show map
m 




#%% 
u_t_2193['label'] = 'raw trajectory'
sig_loc_5_gdf_2193['label'] = 'Centroid of 5 most significant locations '
u_c_t2_b500['label'] = '500m cloaking'

t_m = u_t_2193.append(sig_loc_5_gdf_2193)
t_m = t_m.append(u_c_t2_b500)
print(len(u_t_2193)+ len(sig_loc_5_gdf_2193)+ len(u_c_t2_b500))
print(len(t_m))

#%%
t_m.plot(column='label', categorical=True, legend=True, markersize=5)
#plt.axis('off') # remove ticks


#%% raw trajectory
fig, ax = plt.subplots(figsize=(7,7))
u_t_2193.plot(ax=ax, color='black', markersize=25, alpha=0.3) 
plt.axis('off') # remove ticks

plt.savefig('TrajectoryPlots/rawtrajectory.png', transparent=True, dpi=600)

plt.show()


#%% significant locations
fig, ax = plt.subplots(figsize=(7,7))
# raw trajectory for context
u_t_2193.plot(ax=ax, color='black', markersize=25, alpha=0.3)

# top 5 significant stay regions
u_t_2193_sig_loc_5 = u_t_2193.loc[u_t_2193['rank_5050_round_down'] <=5].copy()    
u_t_2193_sig_loc_5.plot(ax=ax, color='red', markersize=25, alpha=0.3)

# remove ticks
plt.axis('off')

plt.savefig('TrajectoryPlots/significantlocations5.png', transparent=True, dpi=600)


#%% significant locations - zoom
fig, ax = plt.subplots(figsize=(7,7))

u_t_2193.plot(ax=ax, color='black', alpha=0.5) #markersize=5)

u_t_2193_sig_loc_5 = u_t_2193.loc[u_t_2193['rank_5050_round_down'] <=5].copy()    
u_t_2193_sig_loc_5.plot(ax=ax, color='red', markersize=25, alpha=0.3)
# zoom to cluster
plt.xlim(800+1.749e6, 900+1.749e6)
plt.ylim(790+5.948e6, 940+5.948e6)
# remove ticks
plt.axis('off') 

plt.savefig('TrajectoryPlots/significantlocations_zoom.png', transparent=True, dpi=600)

plt.show()




#%% significant locations plus centroid - zoom
fig, ax = plt.subplots(figsize=(7,7))

# raw trajectory
u_t_2193.plot(ax=ax, color='black', alpha=0.5) #markersize=5)

# significant locations
u_t_2193_sig_loc_5 = u_t_2193.loc[u_t_2193['rank_5050_round_down'] <=5].copy()    
u_t_2193_sig_loc_5.plot(ax=ax, color='red', markersize=25, alpha=0.3)

# cluster centroid
sig_loc_5_gdf_2193.plot(ax=ax, color='#6667ab', markersize=25)


# zoom to cluster
plt.xlim(800+1.749e6, 900+1.749e6)
plt.ylim(790+5.948e6, 940+5.948e6)
# remove ticks
plt.axis('off') 

plt.savefig('TrajectoryPlots/significantlocations_zoom_centroid.png', transparent=True, dpi=600)

plt.show()



#%%
fig, ax = plt.subplots(figsize=(7,7))

# raw trajectory
#u_t_2193.plot(ax=ax, color='black', alpha=0.5) #markersize=5)

# significant locations
#u_t_2193_sig_loc_5 = u_t_2193.loc[u_t_2193['rank_5050_round_down'] <=5].copy()    
#u_t_2193_sig_loc_5.plot(ax=ax, color='red', markersize=25, alpha=0.3)

# cluster centroid
#sig_loc_5_gdf_2193.plot(ax=ax, color='#6667ab', markersize=25)

# cloaked top 2 significant locations, 500m
u_c_t2_b500.plot(ax=ax, color='blue', markersize=25, alpha=.3)


# zoom to cluster
#plt.xlim(800+1.749e6, 900+1.749e6)
#plt.ylim(790+5.948e6, 940+5.948e6)

# remove ticks
plt.axis('off') 

plt.savefig('TrajectoryPlots/significantlocations_cloaked_t2_500m.png', transparent=True, dpi=600)

plt.show()
