

#%%
import sys
print(sys.version)print(sys.maxsize)
# 3.11.9 | packaged by conda-forge | (main, Apr 19 2024, 18:27:10) [MSC v.1938 64 bit (AMD64)]
#  running out of RAM

#%% load data
import os
import geopandas as gpd
import pandas as pd
# set wd
os.chdir('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/')

#%%
import glob

#%%
%%time

path = r'E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/points_cloaked' 
all_files = glob.glob(os.path.join(path , "*.csv"))
points_cloaked_l = []

for filename in all_files:
    print(filename)
    # read csv
    df = pd.read_csv(filename, index_col=None, header=0)
    # GeoDataDrame
    gdf = gpd.GeoDataFrame(df, geometry = gpd.points_from_xy(df.lng, df.lat), crs='EPSG:4326') 
    gdf_2193 = gdf.to_crs(2193)
    # add to list
    points_cloaked_l.append(gdf_2193)
    print(f'appened {gdf_2193.cloaking_method.unique()} to list')
    
    #MemoryError: Unable to allocate 1.04 GiB for an array with shape (25, 5602770) and data type object

#frame = pd.concat(li, axis=0, ignore_index=True)

#%%
print(len(points_cloaked_l)) # only 6 csv loaded, folder contained 12 csv files

#%% get % of points covered within input range by user - DEFINE A FUNCTION FOR THIS, AS REPEATED LATER BECAUSE NOT ALL CSV CAN BE LOADED AT ONCE
%%time

l_counts = []
l_within_aim_range = []

for gdf in points_cloaked_l:
    # get % of points cloaked within input cloaking range
    # group by cloaking method and user, and count number of cloaked points within range
    uid_range_count = gdf.groupby(['cloaking_method', 'uid', 'range_cloaking_distance_m']).size().reset_index(name='n_pts_range')
    # calculate total number of cloaked points by user
    uid_points_total = gdf.groupby('uid').size().reset_index(name='total_pts_cloaked')
    # merge the counts by range with the total counts
    counts = pd.merge(uid_range_count, uid_points_total, on='uid')
    # get percentages
    counts['percentage_clkd_wthnRange'] = (counts['n_pts_range'] / counts['total_pts_cloaked']) * 100
    print(counts.groupby('uid')['percentage_clkd_wthnRange'].sum().reset_index().percentage_clkd_wthnRange.round().unique()) # testing that all uid add up to 100%
    
    # add info on level of significance and original range
    # split into separate columns based on _
    cloaking_info = counts['cloaking_method'].str.split('_', expand=True)
    cloaking_info.columns = ['sigLoc', 'og_cloakingRange', 'MCP', 'bufferBase']
    counts = pd.concat([counts, cloaking_info], axis=1)
    # og cloaking range or increased?
    counts['cloaking_og'] = counts['range_cloaking_distance_m'] == counts['og_cloakingRange']
    l_counts.append(counts)

    # subset points that are cloaked within the aim range

    within_aim_range = counts[counts['cloaking_og'] == True]
    l_within_aim_range.append(within_aim_range)

# list to df
within_aim_range_df = pd.concat(l_within_aim_range, ignore_index=True)
within_aim_range_df.head()

#%%
import seaborn as sns
import matplotlib.pyplot as plt

#%% grouped boxplot
sns.boxplot(x='range_cloaking_distance_m', y='percentage_clkd_wthnRange', hue='sigLoc', data=within_aim_range_df)

# Add titles and labels
plt.title('The need to increase the cloaking range to fully cover MCP \n 95% MCP')
plt.xlabel('cloaking distance')
plt.ylabel('% of points covered by input cloaking range (by user) \n i.e., not requiring an increase to fully cover 95%MCP')
plt.legend(title = 'sigLoc')

# Show the plot
plt.show()
#%% save data to later join to other data
within_aim_range_df.to_csv('points_cloaked/ogRange_vs_increased/ogRange_vs_increased_loaded_1.csv', index=False)




#%% restart kernel to clear all, load the rest of the data
%%time

# moved CSV that have been loaded and processed to a different folder, so will now only load previoulsy not loaded csvs
# load data
import os
import geopandas as gpd
import pandas as pd
import glob
# set wd
os.chdir('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/')

path = r'E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/points_cloaked' 
all_files = glob.glob(os.path.join(path , "*.csv"))
points_cloaked_l = []

for filename in all_files:
    print(filename)
    # read csv
    df = pd.read_csv(filename, index_col=None, header=0)
    # GeoDataDrame
    gdf = gpd.GeoDataFrame(df, geometry = gpd.points_from_xy(df.lng, df.lat), crs='EPSG:4326') 
    gdf_2193 = gdf.to_crs(2193)
    # add to list
    points_cloaked_l.append(gdf_2193)
    print(f'appened {gdf_2193.cloaking_method.unique()} to list')
    

#%% look at dfs loaded
print(len(points_cloaked_l)) # only 6 csv loaded, folder contained 12 csv files
for gdf in points_cloaked_l:
    print(gdf.cloaking_method.unique()) 

#%%
#%% get % of points covered within input range by user - DEFINE A FUNCTION FOR THIS, AS REPEATED LATER BECAUSE NOT ALL CSV CAN BE LOADED AT ONCE
%%time

l_counts = []
l_within_aim_range = []

for gdf in points_cloaked_l:
    # get % of points cloaked within input cloaking range
    # group by cloaking method and user, and count number of cloaked points within range
    uid_range_count = gdf.groupby(['cloaking_method', 'uid', 'range_cloaking_distance_m']).size().reset_index(name='n_pts_range')
    # calculate total number of cloaked points by user
    uid_points_total = gdf.groupby('uid').size().reset_index(name='total_pts_cloaked')
    # merge the counts by range with the total counts
    counts = pd.merge(uid_range_count, uid_points_total, on='uid')
    # get percentages
    counts['percentage_clkd_wthnRange'] = (counts['n_pts_range'] / counts['total_pts_cloaked']) * 100
    print(counts.groupby('uid')['percentage_clkd_wthnRange'].sum().reset_index().percentage_clkd_wthnRange.round().unique()) # testing that all uid add up to 100%
    
    # add info on level of significance and original range
    # split into separate columns based on _
    cloaking_info = counts['cloaking_method'].str.split('_', expand=True)
    cloaking_info.columns = ['sigLoc', 'og_cloakingRange', 'MCP', 'bufferBase']
    counts = pd.concat([counts, cloaking_info], axis=1)
    # og cloaking range or increased?
    counts['cloaking_og'] = counts['range_cloaking_distance_m'] == counts['og_cloakingRange']
    l_counts.append(counts)

    # subset points that are cloaked within the aim range

    within_aim_range = counts[counts['cloaking_og'] == True]
    l_within_aim_range.append(within_aim_range)

# list to df
within_aim_range_df = pd.concat(l_within_aim_range, ignore_index=True)
within_aim_range_df.head()

#%% combine with previously loaded and processed data
within_aim_range_df_1 = pd.read_csv('points_cloaked/ogRange_vs_increased/ogRange_vs_increased_loaded_1.csv')
within_aim_range_df_final = pd.concat([within_aim_range_df_1, within_aim_range_df], ignore_index=True)

#%% get sig loc as integer
within_aim_range_df_final['sigLoc_int'] = within_aim_range_df_final['sigLoc'].str.split('sigLoc').str[0].astype(int)


#%% boxlot of all
import seaborn as sns
import matplotlib.pyplot as plt

#%% grouped boxplot
plt.style.use('ggplot')
sns.set(style='whitegrid')

plt.figure(figsize=(8, 6)) 

sns.boxplot(x='range_cloaking_distance_m', y='percentage_clkd_wthnRange', hue='sigLoc_int', data=within_aim_range_df_final)

# Add titles and labels
plt.title('Does the input cloaking range cover the full MCP? \n 95% MCP')
plt.xlabel('cloaking radius (m)')
plt.ylabel('% of cloaked points fully covered by input range (by user) \n i.e., cloaking range not increased to fully cover MCP')
plt.legend(title = 'level of significance cloaked')
plt.ylim(60, 100)

# Show the plot
#plt.savefig('points_cloaked/cloakingrange_boxplots/NeedForCloakingRangeIncrease.png', dpi=300, transparent=True)
plt.savefig('points_cloaked/cloakingrange_boxplots/NeedForCloakingRangeIncrease_zoom.png', dpi=300, transparent=True)

plt.show()














###################################################################################################
###################################################################################################
###################################################################################################

#%% trajectory points linked to health care POIs



#%% information loss
%%time
    #%%


    # calculate information loss in percentage
    # info_loss_per = 100-((100/len(gdf_traj_nf))*(len(gdf_traj_nf)-len(cloaked_t)))
    # info_loss_per = (part/ whole) * 100
    # whole = len(gdf_traj_nf)
    # part = len(gdf_traj_nf) - len(cloaked_t)
    info_loss_per = ((len(gdf_traj_nf) - len(cloaked_t))/ len(gdf_traj_nf)) * 100

    print('per of trajectory points removed for user: ', info_loss_per)

    # (4) add info on cloaking to cloaked trajectory
    # get mcp percentage
    cloaked_t['mcp'] = gdf_mcp.centroid_type_x.dropna().unique()[0].split('_')[0]
    cloaked_t['range_cloaking_radius_m'] = str(cloakingdist_m)
    cloaked_t['u_info_loss_per'] = info_loss_per

    return(cloaked_t, info_loss_per, gdf_cloakingarea_allc)