#%% import packages and set working directory
import os
import numpy as np
import pandas as pd 
import geopandas as gpd
import shapely
import shapely.geometry

from datetime import date

import skmob
from skmob.measures.individual import radius_of_gyration


# set wd
#os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.chdir('/Users/maikegatzlaff/Library/CloudStorage/OneDrive-TheUniversityofAuckland/DataProcessing/MovementAnonymisation/Cloaking_top100_alltime/')



#%%# load data
todaydate=date.today()
today = todaydate.strftime("%b-%d-%Y")
#%%
# cloaked trajectories
#cloaked = pd.read_csv('Output_Cloaking_top100_alltime/anonymised/cloaked/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_Apr-10-2024.csv')  
# zip could be faster
#cloaked = pd.read_csv('Output_Cloaking_top100_alltime/anonymised/cloaked/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_Apr-11-2024.zip')  

#%%
#cloaking_uo60s_df = pd.read_csv('Output_Cloaking_top100_alltime/anonymised/cloaked/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_si_uo60s_Apr-10-2024.csv')  
# zip
# cloaking_uo60s_df = pd.read_csv('Output_Cloaking_top100_alltime/anonymised/cloaked/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_si_uo60s_Apr-10-2024.zip')  

#%%
#cloaking_uo10s_df = pd.read_csv('Output_Cloaking_top100_alltime/anonymised/cloaked/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_si_uo10s_Apr-10-2024.csv')  
# zip
# cloaking_uo10s_df = pd.read_csv('Output_Cloaking_top100_alltime/anonymised/cloaked/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_si_uo10s_Apr-10-2024.zip')  

# raw ranked trajectories with some characteristics
# ('dataSample', 'method', 'u_radius_of_gyration_km','u_tpts', 'u_CenterOfMass', 'u_stationarity', 'u_regularity','u_median_traj_sampling_s', 'u_median_traj_length_km','traj_sampling_s', 'traj_length_km', 't_l_m')
#%%
#t_2193_sig_desc = pd.read_csv('Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_significantLocations_incrawcharacteristics.csv')  
t_2193_sig_desc.method.unique()



#%% evaluation metrics by trajectory id --> trajectory length
print(cloaked.method.unique())
cloaked.head()

#%% calculate information loss: percentage of points lost after cloaking
# by tid and cloaking method

# combine all cloaking methods into one df (make sure column names are the same...)
# 1. count number of points by tid raw
t_pts_raw = t_2193_sig_desc.groupby(['tid'])['nzl'].count().to_frame().reset_index()
t_pts_raw.rename(columns={'nzl':'n_tpts_raw'}, inplace=True)

# add information on trajectory length - t_2193_sig_desc.traj_length_km 
traj_length_m = t_2193_sig_desc[['tid', 't_l_m']].copy()
print(len(traj_length_m))
print(traj_length_m.t_l_m.nunique())
traj_length_m.drop_duplicates(subset='tid', inplace=True)
print(len(traj_length_m))
print(traj_length_m.t_l_m.nunique())
print(len(traj_length_m) == t_pts_raw.tid.nunique(), 'expected True')

t_pts_raw_m = t_pts_raw.merge(traj_length_m, on='tid')
print(len(t_pts_raw_m) == len(t_pts_raw), 'expected True')


#%% 2. count number of points by tid after cloaking
t_pts_acloaking = cloaked.groupby(['method', 'tid'])['nzl'].count().to_frame().reset_index()
t_pts_acloaking.rename(columns={'nzl':'n_tpts_a_cloaking'}, inplace=True)
t_pts_acloaking
#%% 3. calculate number of points lost by tid after cloaking
# join counts of trajectory points
print(len(t_pts_acloaking))
print(len(t_pts_raw_m))
t_pts = t_pts_acloaking.merge(t_pts_raw_m, on='tid')
print(len(t_pts) == len(t_pts_acloaking), 'expected True')
# calcualte difference in number of trajectory points
t_pts['diff_n_tpts'] = t_pts['n_tpts_a_cloaking'] - t_pts['n_tpts_raw'] 
# 4. get percentage of number of points lost by tid after cloaking
t_pts['per_diff_n_tpts'] = (100/t_pts['n_tpts_raw']) * t_pts['diff_n_tpts']
t_pts.head()

#%% min, median, max information loss by cloaking method
t_pts_minmaxmed = t_pts.groupby('method').agg(
                            median_infoloss=('per_diff_n_tpts', 'median'), 
                            max_infoloss=('per_diff_n_tpts', 'min'),
                            min_infoloss=('per_diff_n_tpts', 'max'),
                            std_infoloss=('per_diff_n_tpts', 'std')
                            ).round(2).sort_values(['median_infoloss'], ascending=False).reset_index()
t_pts_minmaxmed
#%%
t_pts_minmaxmed.to_csv(f'Output_Cloaking_top100_alltime/anonymised/cloaked/plots/informationloss/informationloss_tid/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_count_tid_infoloss_{today}.csv', index=False) 

#%% #%% min, median, max by weekday/weekend
t_pts_minmaxmed_w = t_pts.groupby(['method', 'weekday']).agg(
                            median_infoloss=('per_diff_n_tpts', 'median'), 
                            max_infoloss=('per_diff_n_tpts', 'min'),
                            min_infoloss=('per_diff_n_tpts', 'max'),
                            std_infoloss=('per_diff_n_tpts', 'std')
                            ).round(2).sort_values(['median_infoloss'], ascending=False).reset_index()
t_pts_minmaxmed_w
#%%
t_pts_minmaxmed_w.to_csv(f'Output_Cloaking_top100_alltime/anonymised/cloaked/plots/informationloss/informationloss_tid/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_count_tid_infoloss_dayofweek{today}.csv', index=False) 

#%% min, median, max by trajectory length
#t_l_km_grouped
#%% #%% min, median, max by weekday/weekend
t_pts_minmaxmed_tl = t_pts.groupby(['method', 't_l_km_grouped']).agg(
                            median_infoloss=('per_diff_n_tpts', 'median'), 
                            max_infoloss=('per_diff_n_tpts', 'min'),
                            min_infoloss=('per_diff_n_tpts', 'max'),
                            std_infoloss=('per_diff_n_tpts', 'std')
                            ).round(2).reset_index()
t_pts_minmaxmed_tl
#%%
t_pts_minmaxmed_tl.to_csv(f'Output_Cloaking_top100_alltime/anonymised/cloaked/plots/informationloss/informationloss_tid/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_count_tid_infoloss_trajlength{today}.csv', index=False) 





#%%
#%% #%% min, median, max by weekday/weekend
t_pts_minmaxmed_w_tl = t_pts.groupby(['method', 'weekday', 't_l_km_grouped']).agg(
                            median_infoloss=('per_diff_n_tpts', 'median'), 
                            max_infoloss=('per_diff_n_tpts', 'min'),
                            min_infoloss=('per_diff_n_tpts', 'max'),
                            std_infoloss=('per_diff_n_tpts', 'std')
                            ).round(2).reset_index()
t_pts_minmaxmed_w_tl
#%%
t_pts_minmaxmed_w_tl.to_csv(f'Output_Cloaking_top100_alltime/anonymised/cloaked/plots/informationloss/informationloss_tid/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_count_tid_infoloss_dayofweek_trajlength{today}.csv', index=False) 

#%%
t_pts_minmaxmed_wd_tl = t_pts_minmaxmed_w_tl.loc[t_pts_minmaxmed_w_tl['weekday']=='weekday']
t_pts_minmaxmed_wd_tl
#%%
t_pts_minmaxmed_wd_tl.to_csv(f'Output_Cloaking_top100_alltime/anonymised/cloaked/plots/informationloss/informationloss_tid/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_count_tid_infoloss_weekday_trajlength{today}.csv', index=False) 

#%%
t_pts_minmaxmed_we_tl = t_pts_minmaxmed_w_tl.loc[t_pts_minmaxmed_w_tl['weekday']=='weekend']
t_pts_minmaxmed_we_tl
#%%
t_pts_minmaxmed_we_tl.to_csv(f'Output_Cloaking_top100_alltime/anonymised/cloaked/plots/informationloss/informationloss_tid/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_count_tid_infoloss_weekend_trajlength{today}.csv', index=False) 







#%%
t_pts.method.unique()
#%% 5. plot information loss (a lot of tid) by cloaking method
import seaborn as sns
import matplotlib
import matplotlib.pyplot as plt

#%% add columns for plotting
t_pts['method_general'] = t_pts['method'].str.split('_').str[0]
t_pts['siglevel'] = t_pts['method'].str.split('_top').str[1].str.split('b').str[0]
t_pts['cloakingdist'] = t_pts['method'].str.split('_top').str[1].str.split('b').str[1]
# trajectory length in km
t_pts['t_l_km'] = t_pts['t_l_m'] / 1000
t_pts.loc[t_pts['t_l_km']>1].head()

#%% testing scatterplot function regression lines by group with lmplot
#%%
t_pts['cloakingdesc'] = np.where( # top 2
                                t_pts['method'] == 'cloaking_top2b100', '2 most sensitive locations at 100m',
                                 np.where(t_pts['method'] == 'cloaking_top2b200', '2 most sensitive locations at 200m',
                                          np.where(t_pts['method'] == 'cloaking_top2b500', '2 most sensitive locations at 500m',
                                                   # top 5
                                                   np.where(t_pts['method'] == 'cloaking_top5b100', '5 most sensitive locations at 100m',
                                                            np.where(t_pts['method'] == 'cloaking_top5b200', '5 most sensitive locations at 200m',
                                                                     np.where(t_pts['method'] == 'cloaking_top5b500', '5 most sensitive locations at 500m',
                                                                              # top 10
                                                                              np.where(t_pts['method'] == 'cloaking_top10b100', '10 most sensitive locations at 100m',
                                                                                       np.where(t_pts['method'] == 'cloaking_top10b200', '10 most sensitive locations at 200m',
                                                                                                np.where(t_pts['method'] == 'cloaking_top10b500', '10 most sensitive locations at 500m',
                                                                                                         # top 4
                                                                                                        np.where(t_pts['method'] == 'cloaking_top4b500', '4 most sensitive locations at 500m',
                                                                                                                 np.where(t_pts['method'] == 'cloaking_top4b100', '4 most sensitive locations at 100m',
                                                                                                                          np.where(t_pts['method'] == 'cloaking_top4b200', '4 most sensitive locations at 200m',
                                                                                                                                   np.where(t_pts['method'] == 'cloaking_top4b500', '4 most sensitive locations at 500m',
                                                                                                                                            999
                                                                                                                                            )
                                                                                                                          )
                                                                                                                 )
                                                                                                        )
                                                                                                )
                                                                                       )
                                                                              )
                                                                     )
                                                            )
                                                   )
                                          )
                                 )
)

t_pts.cloakingdesc.unique()
#%%

sns.lmplot(data=t_pts, x='t_l_km', y='per_diff_n_tpts', hue='cloakingdesc', palette='Blues')
# change y axis
plt.ylim(-105,5)    
ax = plt.gca()
ax.set_ylim(ax.get_ylim()[::-1]) # invert y axis

plt.title('information loss after cloaking vs. raw trajectory length')
plt.ylabel('information loss (%)')
plt.xlabel('trajectory length (km)')


#%% scatterplot regression line equation
from scipy import stats
plt.style.use('ggplot')

#%%
grouped_c = t_pts.groupby(['cloakingdesc']) 
for key, group in grouped_c:
    print(key) # method
    cmethod = group.method.unique()

    #print(group) # df of each method
    #create regplot
    p = sns.regplot(data=group, x='t_l_km', y='per_diff_n_tpts', scatter_kws={'alpha':0.3, 'color':'blue'}, line_kws={"color": "black"})
    plt.ylim(-105,5)    
    ax = plt.gca()
    ax.set_ylim(ax.get_ylim()[::-1]) # invert y axis
    plt.title(f'Cloaking the {key}')
    plt.ylabel('information loss (%)')
    plt.xlabel('trajectory length (km)')

    #calculate slope and intercept of regression equation
    slope, intercept, r_value, p_value, std_err = stats.linregress(x=p.get_lines()[0].get_xdata(), y=p.get_lines()[0].get_ydata())
    # parameters x,y array like: two sets of measurements, same length
    # slope of the regression line
    # std_err standard error of the estimated slope (graident), under the assumption of residual normality

    # add regression equation to plot
    plt.text(800, -95, 'y = ' + str(round(intercept,3)) + ' + ' + str(round(slope,3)) + 'x')
    print('y = ' + str(round(intercept,3)) + ' + ' + str(round(slope,3)) + 'x')
    # angle of slope
    print('angle of regression line', np.arctan(slope))


    plt.savefig(f'Output_Cloaking_top100_alltime/anonymised/cloaked/plots/informationloss/informationloss_tid/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_{cmethod}_{today}.png', bbox_inches='tight', dpi=300)

    plt.show()





# %%

#%% function to plot different cloaking methods on one plot
def get_informationloss_plt(t_pts_grouped, methodfolder, cmethod, key1, key2, key3 = None, key4= None, xmax_median=False): 

    cloaking_key1 = t_pts_grouped.get_group(key1)
    cloaking_key2 = t_pts_grouped.get_group(key2)

    method = cmethod
    maskingmethod = str(cloaking_key1.method_general.unique()).replace("['", "").replace("']", "")
    siglevel = str(cloaking_key1.siglevel.unique()).replace("['", "").replace("']", "")
    cdist = str(cloaking_key1.cloakingdist.unique()).replace("['", "").replace("']", "") + 'm'

    # plotting
    if methodfolder == 'increasingObfuscation':
        label1 = str(cloaking_key1.cloakingdist.unique()).replace("['", "").replace("']", "") + 'm'
        label2 = str(cloaking_key2.cloakingdist.unique()).replace("['", "").replace("']", "") + 'm'
        legendtitle = 'obfuscation radius'
        plttitle = f'{maskingmethod} the {siglevel} most sensitive locations, increased cloaking distance'
    elif methodfolder == 'increasingSignificance':
        label1 = str(cloaking_key1.siglevel.unique()).replace("['", "").replace("']", "")
        label2 = str(cloaking_key2.siglevel.unique()).replace("['", "").replace("']", "")
        legendtitle = 'level of sensitivity'
        plttitle = f'{maskingmethod} significant locations at {cdist}, increased sensitivity'


    fig, ax = plt.subplots(figsize=(6,6))

    sns.regplot(data=cloaking_key1, x='t_l_km', y='per_diff_n_tpts',
            scatter_kws= {'color':'red', 'alpha':0.1}, 
            line_kws={'color':'red'},
            ax=ax, label= label1)
    sns.regplot(data=cloaking_key2, x='t_l_km', y='per_diff_n_tpts',
            scatter_kws= {'color':'blue', 'alpha':0.1}, 
            line_kws={'color':'blue'},
            ax=ax, label= label2)
    
    if key3 != None:
        cloaking_key3 = t_pts_grouped.get_group(key3)
        if methodfolder == 'increasingObfuscation':
            label3 = str(cloaking_key3.cloakingdist.unique()).replace("['", "").replace("']", "") + 'm'
        elif methodfolder == 'increasingSignificance':
            label3 = str(cloaking_key3.siglevel.unique()).replace("['", "").replace("']", "")


        sns.regplot(data=cloaking_key3, x='t_l_km', y='per_diff_n_tpts',
            scatter_kws= {'color':'black', 'alpha':0.1}, 
            line_kws={'color':'black'},
            ax=ax, label= label3)

    ax.legend(title=legendtitle)

    if key4 != None:
        cloaking_key4 = t_pts_grouped.get_group(key4)
        if methodfolder == 'increasingObfuscation':
            label4 = str(cloaking_key4.cloakingdist.unique()).replace("['", "").replace("']", "") + 'm'
        elif methodfolder == 'increasingSignificance':
            label4 = str(cloaking_key4.siglevel.unique()).replace("['", "").replace("']", "")


        sns.regplot(data=cloaking_key4, x='t_l_km', y='per_diff_n_tpts',
            scatter_kws= {'color':'green', 'alpha':0.1}, 
            line_kws={'color':'green'},
            ax=ax, label= label4)

    ax.legend(title=legendtitle)

    # change y axis
    plt.ylim(-105,5)    
    ax = plt.gca()
    ax.set_ylim(ax.get_ylim()[::-1]) # invert y axis

    plt.title(plttitle)

    ax.set(ylabel = 'information loss (%)', xlabel ='trajectory length (km)')
    
    # change x axis and save
    if xmax_median == True:
        plt.xlim(0, cloaking_key1.t_l_km.median() + cloaking_key1.t_l_km.std())
        plt.savefig(f'Output_Cloaking_top100_alltime/anonymised/cloaked/plots/informationloss/informationloss_tid/{methodfolder}/nooutliers/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_ILvstlength_medianplusstdv{method}_{today}.png', bbox_inches='tight', dpi=300)
    else:
        plt.savefig(f'Output_Cloaking_top100_alltime/anonymised/cloaked/plots/informationloss/informationloss_tid/{methodfolder}/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_ILvstlength_{method}_{today}.png', bbox_inches='tight', dpi=300)

    plt.show()


#%% plot different cloaking methods on one plot
grouped_cm = t_pts.groupby(['method'])
for key, group in grouped_cm:
    print(key)


#%% top 2
get_informationloss_plt(grouped_cm, 'increasingObfuscation', 'sig2_increasingObfuscation' , 'cloaking_top2b100', 'cloaking_top2b200', 'cloaking_top2b500')
#%% median + stdv as max
get_informationloss_plt(grouped_cm, 'increasingObfuscation', 'sig2_increasingObfuscation', 'cloaking_top2b100', 'cloaking_top2b200', 'cloaking_top2b500',xmax_median=True)
#%% top 5
get_informationloss_plt(grouped_cm, 'increasingObfuscation', 'sig5_increasingObfuscation', 'cloaking_top5b100', 'cloaking_top5b200', 'cloaking_top5b500')
#%% median + stdv
get_informationloss_plt(grouped_cm, 'increasingObfuscation', 'sig5_increasingObfuscation', 'cloaking_top5b100', 'cloaking_top5b200', 'cloaking_top5b500', xmax_median=True)

#%% top 10
get_informationloss_plt(grouped_cm, 'increasingObfuscation', 'sig10_increasingObfuscation', 'cloaking_top10b100', 'cloaking_top10b200', 'cloaking_top10b500')
#%% median + stdv
get_informationloss_plt(grouped_cm, 'increasingObfuscation', 'sig10_increasingObfuscation', 'cloaking_top10b100', 'cloaking_top10b200', 'cloaking_top10b500', xmax_median=True)


#%% top 4
get_informationloss_plt(grouped_cm, 'increasingObfuscation', 'sig4_increasingObfuscation', 'cloaking_top4b100', 'cloaking_top4b200', 'cloaking_top4b500')
#%% median + stdv
get_informationloss_plt(grouped_cm, 'increasingObfuscation', 'sig4_increasingObfuscation', 'cloaking_top4b100', 'cloaking_top4b200', 'cloaking_top4b500', xmax_median=True)



#%% maintain obfuscation, increase significance
#%% b100
get_informationloss_plt(grouped_cm, 'increasingSignificance', 'b100_increasingSignificance', 'cloaking_top2b100', 'cloaking_top4b100','cloaking_top5b100', 'cloaking_top10b100')
#%% b200
get_informationloss_plt(grouped_cm, 'increasingSignificance', 'b200_increasingSignificance', 'cloaking_top2b200', 'cloaking_top4b200', 'cloaking_top5b200', 'cloaking_top10b200')
#%% b500
get_informationloss_plt(grouped_cm, 'increasingSignificance', 'b500_increasingSignificance', 'cloaking_top2b500', 'cloaking_top4b500','cloaking_top5b500', 'cloaking_top10b500')

#%% "no outliers"
#%% b100
get_informationloss_plt(grouped_cm, 'increasingSignificance', 'b100_increasingSignificance', 'cloaking_top2b100', 'cloaking_top4b100', 'cloaking_top5b100', 'cloaking_top10b100',xmax_median=True)
#b200
get_informationloss_plt(grouped_cm, 'increasingSignificance', 'b200_increasingSignificance', 'cloaking_top2b200', 'cloaking_top4b200', 'cloaking_top5b200', 'cloaking_top10b200', xmax_median=True)
#b500
get_informationloss_plt(grouped_cm, 'increasingSignificance', 'b500_increasingSignificance', 'cloaking_top2b500', 'cloaking_top4b500', 'cloaking_top5b500', 'cloaking_top10b500', xmax_median=True)


##################
# %%

#%% prep data for boxplot - classify trajectory length
t_pts['t_l_km_grouped'] = np.where(t_pts['t_l_km'] < 10, '< 10km', 
                                               np.where((t_pts['t_l_km'] >= 10) & (t_pts['t_l_km'] <= 100), '10 to 100km', 
                                                        np.where((t_pts['t_l_km'] > 100) & (t_pts['t_l_km'] <= 200), '101 to 200km', 
                                                                 np.where((t_pts['t_l_km'] > 200) & (t_pts['t_l_km'] <= 300), '201 to 300km', 
                                                                          np.where((t_pts['t_l_km'] > 300) & (t_pts['t_l_km'] <= 400), '301 to 400km', 
                                                                                   np.where((t_pts['t_l_km'] > 400) & (t_pts['t_l_km'] <= 500), '401 to 500km', 
                                                                                            '> 500km'
                                                                                   )
                                                                          ) 
                                                                 )
                                                        )
                                               )
)

#%%
#%% ########### boxplots by weekday/weekend ###########
# get day of week 
t_pts['date'] = t_pts['tid'].str.split('_').str[0].astype('int')
t_pts['datetime'] = pd.to_datetime(t_pts['date'], format='%Y%m%d')
t_pts['day'] = t_pts['datetime'].dt.dayofweek # 0 - 4 weekdays, 5 & 6 weekend 
t_pts['weekday']= np.where(t_pts['day'].isin([0,1,2,3,4]),'weekday', 'weekend') 


# make columns categorical
t_pts['weekday'] = t_pts['weekday'].astype('category')
t_pts['t_l_km_grouped_c'] = t_pts['t_l_km_grouped'].astype('category')
t_pts['cloakingdesc_c'] = t_pts['cloakingdesc'].astype('category')
t_pts['tid_c'] = t_pts['tid'].astype('category')
print(t_pts.dtypes)
t_pts.head()

#%%
t_pts['method_order'] =  np.where( # top 2
                                t_pts['method'] == 'cloaking_top2b100' , 1, 
                                  np.where(t_pts['method'] == 'cloaking_top2b200', 2, 
                                           np.where(t_pts['method'] == 'cloaking_top2b500', 3, 
                                                    # top 4
                                                    np.where(t_pts['method'] == 'cloaking_top4b100', 4,
                                                             np.where(t_pts['method'] == 'cloaking_top4b200', 5,
                                                                      np.where(t_pts['method'] == 'cloaking_top4b500', 6,
                                                                               # top 5
                                                                               np.where(t_pts['method'] == 'cloaking_top5b100', 7,
                                                                                        np.where(t_pts['method'] == 'cloaking_top5b200', 8,
                                                                                                 np.where(t_pts['method'] == 'cloaking_top5b500', 9,
                                                                                                          # top 10
                                                                                                          np.where(t_pts['method'] == 'cloaking_top10b100', 10,
                                                                                                                   np.where(t_pts['method'] == 'cloaking_top10b200', 11,
                                                                                                                            np.where(t_pts['method'] == 'cloaking_top10b500', 12, 
                                                                                                                                     999)
                                                                                                                   )
                                                                                                          )
                                                                                                 )
                                                                                        )
                                                                               )
                                                                      )
                                                             )
                                                    )
                                           )
                                  )
)

t_pts['method_order'].unique()


#%%
#%% ########### boxplot information loss vs trajectory length ###########
#ax = sns.boxplot(data=t_pts, y="t_l_km_grouped_c", x="per_diff_n_tpts", hue='cloakingdesc_c', palette='Blues', order=['< 10km', '10 to 100km', '101 to 200km', '201 to 300km', '301 to 400km', '401 to 500km', '> 500km' ]) 
ax = sns.boxplot(data=t_pts, y='per_diff_n_tpts', x='t_l_km_grouped', hue='method_order', palette='Paired', order=['< 10km', '10 to 100km', '101 to 200km', '201 to 300km', '301 to 400km', '401 to 500km', '> 500km' ])

plt.gca().invert_yaxis()
ax.set(xlabel='raw trajectory length (km)', ylabel='information loss (%)', title='Cloaking trajectories on all days of the week')
#ax.set_title('Cloaking trajectories on all days of the week')
#ax.set_xlabels('raw trajectory length (km)', fontsize=15) 
#ax.set_ylabels('information loss (%)', fontsize=15)
#ax.set_xticklabels(rotation=90)
handles, _ = ax.get_legend_handles_labels()
ax.legend(handles, ['2 most sensitive locations at 100m', '2 most sensitive locations at 200m', '2 most sensitive locations at 500m', 
                    '4 most sensitive locations at 100m', '4 most sensitive locations at 200m', '4 most sensitive locations at 500m', 
                    '5 most sensitive locations at 100m', '5 most sensitive locations at 200m', '5 most sensitive locations at 500m', 
                    '10 most sensitive locations at 100m', '10 most sensitive locations at 200m', '10 most sensitive locations at 500m'], 
                    title = 'Cloaking method', loc='best')
sns.move_legend(ax, 'upper left', bbox_to_anchor=(1, 1))
plt.xticks(rotation=90)

plt.savefig(f'Output_Cloaking_top100_alltime/anonymised/cloaked/plots/informationloss/informationloss_tid/boxplots/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_ILvstlength_boxplot_{today}.png', bbox_inches='tight', dpi=300)
plt.show()

#%% number of observations per group
t_pts_count = t_pts.groupby(['t_l_km_grouped','method'])['tid'].count().to_frame().reset_index()
t_pts_count.to_csv(f'Output_Cloaking_top100_alltime/anonymised/cloaked/plots/informationloss/informationloss_tid/boxplots/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_count_tid_trajectorylength_{today}.csv', index=False) 

###########



#%% weekday plots
sns.set_style('darkgrid') #whitegrid
#g = sns.catplot(data=t_pts, x='t_l_km_grouped_c', y='per_diff_n_tpts',hue='cloakingdesc_c', col='weekday', kind='box', palette='Blues', order=['< 10km', '10 to 100km', '101 to 200km', '201 to 300km', '301 to 400km', '401 to 500km', '> 500km' ])
g = sns.catplot(data=t_pts, x='t_l_km_grouped_c', y='per_diff_n_tpts',hue='method_order', col='weekday', kind='box', palette='Paired', order=['< 10km', '10 to 100km', '101 to 200km', '201 to 300km', '301 to 400km', '401 to 500km', '> 500km' ])

# reservse y axis
plt.gca().invert_yaxis()
# axis labels and orienation
g.set_xlabels('raw trajectory length (km)', fontsize=15) 
g.set_ylabels('information loss (%)', fontsize=15)
g.set_xticklabels(rotation=90)
g._legend.set_title('Cloaking method')

#sns.move_legend(ax, 'upper left', bbox_to_anchor=(1, 1))

#medians = t_pts.groupby(['weekday','cloakingdesc_c','t_l_km_grouped_c'])['per_diff_n_tpts'].median()
#nobs =  t_pts.groupby(['weekday','cloakingdesc_c','t_l_km_grouped_c']).apply(lambda x: 'n: {}'.format(len(x)))

#for ax in plt.gcf().axes:
   # ax_day = ax.get_title().partition(' = ')[-1]    

    #for tick, label in enumerate(ax.get_xticklabels()):
       # ax_trajlength = label.get_text()

        #for j, ax_cloaking in enumerate(ax.get_legend_handles_labels()[1]):
        #    x_offset = (j - 0.5) * 2/5
            #med_val = medians[ax_day, ax_cloaking, ax_trajlength]
            #num = nobs[ax_day, ax_cloaking, ax_trajlength]

            #ax.text(tick + x_offset, med_val + 0.1, num,
             #       horizontalalignment='center', size='x-small', color='black', weight='semibold', 
               #     rotation=90)
            
# save plot          
plt.savefig(f'Output_Cloaking_top100_alltime/anonymised/cloaked/plots/informationloss/informationloss_tid/boxplots/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_weekdayweekend_ILvstlength_boxplot_{today}.png', bbox_inches='tight', dpi=300)

plt.show(g)



#%% number of observations per group

t_pts_weekday_count = t_pts.groupby(['weekday','cloakingdesc_c','t_l_km_grouped_c'])['method'].count().reset_index()
t_pts_weekday_count
#%%
t_pts_weekday_count.to_csv(f'Output_Cloaking_top100_alltime/anonymised/cloaked/plots/informationloss/informationloss_tid/boxplots/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_weekends_weekday_count_{today}.csv', index=False)





#############
#%% JS divergence
# https://stats.stackexchange.com/questions/483871/what-is-the-correct-way-to-implement-jensen-shannon-distance
# 23 jul 2021 by Shiva Parsa Rad
import scipy
from scipy.stats import entropy
from numpy.linalg import norm
import numpy as np

def JSD(P, Q):
    _P = P / norm(P, ord=1)
    _Q = Q / norm(Q, ord=1)
    _M = 0.5 * (_P + _Q)
    return 0.5 * (entropy(_P, _M) + entropy(_Q, _M))



#%% DURATION

def get_stop_duration_jsd(raw_df, cloaked_df):
    # get stop duration per stop for raw trajectories
    stops_raw = raw_df.dropna(subset='stop_id') 
    stops_raw_id = stops_raw.drop_duplicates(subset=['stop_id']) 
    # reduce df
    stops_raw_id_r = stops_raw_id[['stop_id', 'stop_duration_sec']].copy()
    stops_raw_id_r.rename(columns={'stop_duration_sec': 'raw_stop_duration_sec'}, inplace=True)

    # get stop duration per stop after cloaking
    grouped_c = cloaked_df.groupby(['method']) 
    jsd_list = []
    for key, group in grouped_c:
        print(key) # method
        #print(group) # df of each method
        stops_cloaked = group.dropna(subset='stop_id') 
        # one stay point per stop id and method
        stops_cloaked_id = stops_cloaked.drop_duplicates(subset=['stop_id']) 
        # reduce df
        stops_cloaked_id_r = stops_cloaked_id[['method', 'stop_id', 'stop_duration_sec']].copy()
        stops_cloaked_id_r.rename(columns={'stop_duration_sec': 'cloaked_stop_duration_sec'}, inplace=True)

        # join cloaked data to raw data based on stop_id, keep all stops from raw data
        # stop_id ? see 4c_HomeWorkLocationProxy and 4d_RankingClusters
        duration = stops_raw_id_r.merge(stops_cloaked_id_r, on='stop_id', how='left')
        print(len(stops_raw_id_r) == len(duration), 'expected True')

        # replace cloaked stops (nan) with 0
        duration['cloaked_stop_duration_sec'] = duration['cloaked_stop_duration_sec'].fillna(0)

        # get JSD
        jsd_duration = JSD(duration.raw_stop_duration_sec, duration.cloaked_stop_duration_sec)
        # save JSD
        jsd_duration_df = pd.DataFrame([[key, jsd_duration]],columns=['cloaking_method','JSD_duration'])
        jsd_list.append(jsd_duration_df)

    jsd_df = pd.concat(jsd_list)  
    return(jsd_df)

#%%
get_stop_duration_jsd(t_2193_sig_desc, cloaked)




#############
#%% evaluation metrics by user --> radius or gyration
#%% 1. total number of trajectory points by user - raw
test = cloaked[['u_tpts', 'tid', 'uid']]
print('total points per user?', test.u_tpts.nunique() == test.uid.nunique()) # True
print('total points per trajectory?', test.u_tpts.nunique() == test.tid.nunique())










#%%
#%% define function to calculate information loss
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






#%% calculate information loss -skmob
cloaked_t2_b100_il = get_information_loss(t_2193_sig, cloaked_t2_b100, 'cloaking top2 b100m')
cloaked_t2_b200_il = get_information_loss(t_2193_sig, cloaked_t2_b200, 'cloaking top2 b200m')
cloaked_t2_b500_il = get_information_loss(t_2193_sig, cloaked_t2_b500, 'cloaking top2 b500m')
# adding to table
il = pd.concat([il, cloaked_t2_b100_il, cloaked_t2_b200_il,cloaked_t2_b500_il]) 
il.round(2)



#%% calculate information loss -skmob
cloaked_t5_b200_il = get_information_loss(t_2193_sig, cloaked_t5_b200, 'cloaking top5 b200m')
cloaked_t5_b500_il = get_information_loss(t_2193_sig, cloaked_t5_b500, 'cloaking top5 b500m')

# adding to table
il = pd.concat([il, cloaked_t5_b200_il, cloaked_t5_b500_il]) 
il.round(2)


#%% information loss
grouped_si = t_2193_sig_desc.groupby([tid_sampling_uo60s]) 

tid_sampling_uo60s
#%%
for i in cloaked_samplingrate:
    # use corresponding raw trajectory subset
    if i
    # get information loss
    il = get_information_loss(t_2193_u60, i, 'cloaking u60 top2 b200m')
    print(il)
#%%








#%%
# cloaking users with median sampling rates under 60 seconds
il_u6 = get_desc_t(t_2193_u60)
il_u6.round(2)
# min, meax etc number of points of raw trajectroy
r_u60 =  get_desc_t(t_2193_u60, False)
r_u60

# cloaking top 2 ranks
cloaked_u60_t2_b200 = get_cloaking(2, c_2193_u, 200, t_2193_u60)
cloaked_u60_t2_b500 = get_cloaking(2, c_2193_u, 500, t_2193_u60)
# calculate information loss
cloaked_u60_t2_b200_il = get_information_loss(t_2193_u60, cloaked_u60_t2_b200, 'cloaking u60 top2 b200m')
cloaked_u60_t2_b500_il = get_information_loss(t_2193_u60, cloaked_u60_t2_b500, 'cloaking u660 top2 b500m')
# adding to table
il_u6 = pd.concat([il_u6, cloaked_u60_t2_b200_il, cloaked_u60_t2_b500_il]) 
il_u6.round(2)

# cloaking top 5 ranks
cloaked_u60_t5_b200 = get_cloaking(5, c_2193_u, 200, t_2193_u60)
cloaked_u60_t5_b500 = get_cloaking(5, c_2193_u, 500, t_2193_u60)
# calculate information loss
cloaked_u60_t5_b200_il = get_information_loss(t_2193_u60, cloaked_u60_t5_b200, 'cloaking u60 top5 b200m')
cloaked_u60_t5_b500_il = get_information_loss(t_2193_u60, cloaked_u60_t5_b500, 'cloaking u660 top5 b500m')
# adding to table
il_u6 = pd.concat([il_u6, cloaked_u60_t5_b200_il, cloaked_u60_t5_b500_il]) 
il_u6.round(2)
#
#il_u6.to_csv('Output/Masking/Metrics/dist_Cloaking_u60s_sig_informationloss.csv', index=False) 
il_u6.to_csv('Output_Cloaking/Masking/Metrics/dist_Cloaking_u60s_sig_informationloss.csv', index=False) 

#cloaking users with median sampling rates of 60 seconds and over
il_o6 = get_desc_t(t_2193_o60)
il_o6.round(2)
# min, meax etc number of points of raw trajectroy
r_o6 =  get_desc_t(t_2193_o60, False)
r_o6
# cloaking top 2 ranks
cloaked_o60_t2_b200 = get_cloaking(2, c_2193_u, 200, t_2193_o60)
cloaked_o60_t2_b500 = get_cloaking(2, c_2193_u, 500, t_2193_o60)
# calculate information loss
cloaked_o60_t2_b200_il = get_information_loss(t_2193_o60, cloaked_o60_t2_b200, 'cloaking o60 top2 b200m')
cloaked_o60_t2_b500_il = get_information_loss(t_2193_o60, cloaked_o60_t2_b500, 'cloaking o60 top2 b500m')
# adding to table
il_o6 = pd.concat([il_o6, cloaked_o60_t2_b200_il, cloaked_o60_t2_b500_il]) 
il_o6.round(2)

# cloaking top 5 ranks
cloaked_o60_t5_b200 = get_cloaking(5, c_2193_u, 200, t_2193_o60)
cloaked_o60_t5_b500 = get_cloaking(5, c_2193_u, 500, t_2193_o60)
# calculate information loss
cloaked_o60_t5_b200_il = get_information_loss(t_2193_o60, cloaked_o60_t5_b200, 'cloaking o60 top5 b200m')
cloaked_o60_t5_b500_il = get_information_loss(t_2193_o60, cloaked_o60_t5_b500, 'cloaking o660 top5 b500m')
# adding to table
il_o6 = pd.concat([il_o6, cloaked_o60_t5_b200_il, cloaked_o60_t5_b500_il]) 
il_o6.round(2)

#%%
# CLOAKING DISTANCE BASED ON RANK
# cloaking based on ranking
cloaked_br = get_cloaking_r(c_2193_u, t_2193_sig) # 2,718,540 rows vs 2,718,267 unique point ids, 1,487 users
# calculate information loss
cloaked_br_il = get_information_loss(t_2193_sig, cloaked_br, 'cloaking top2 = b 500, r3-5 = b200')
#get_information_loss(t_2193_sig, cloaked_br, 'cloaking top2 = b 500, r3-5 = b200', False)
il = pd.concat([il, cloaked_br_il]) 
il.round(2)

il.reset_index(drop=True, inplace=True)
#il.to_csv('Output/Masking/Metrics/dist_Cloaking_sig_informationloss.csv', index=False) 
il.to_csv('Output_Cloaking/Masking/Metrics/dist_Cloaking_sig_informationloss.csv', index=False) 

il.round(2)
#%%










#%%
# column for sampling rate under 10s
t_2193_sig['tid_sampling_rate_u10s']= np.where(t_2193_sig['traj_sampling_s'] < 10, True, False)

# subset users by sampling rate (under / over 10 seconds) 
t_2193_u10 = t_2193_sig.loc[t_2193_sig['tid_sampling_rate_u10s'] == True]
t_2193_o10 = t_2193_sig.loc[t_2193_sig['tid_sampling_rate_u10s'] == False]
print('Number of users with median sampling rate under 10 seconds', t_2193_u10.uid.nunique()) # 100
print('Number of users with median sampling rate 10 seconds or over', t_2193_o10.uid.nunique()) # 20
print('Number of points with median sampling rate under 10 seconds', t_2193_u10.shape[0]) # 621,865
print('Number of points with median sampling rate 10 seconds or over', t_2193_o10.shape[0]) # 12,977
#%%
# cloaking users with median sampling rates under 10 seconds
il_u10 = get_desc_t(t_2193_u10)
il_u10.round(2)
# min, meax etc number of points of raw trajectroy
r_u10 =  get_desc_t(t_2193_u10, False)
r_u10

# cloaking top 2 ranks
cloaked_u10_t2_b200 = get_cloaking(2, c_2193_u, 200, t_2193_u10)
cloaked_u10_t2_b500 = get_cloaking(2, c_2193_u, 500, t_2193_u10)
# calculate information loss
cloaked_u10_t2_b200_il = get_information_loss(t_2193_u10, cloaked_u10_t2_b200, 'cloaking u10 top2 b200m')
cloaked_u10_t2_b500_il = get_information_loss(t_2193_u10, cloaked_u10_t2_b500, 'cloaking u1010 top2 b500m')
# adding to table
il_u10 = pd.concat([il_u10, cloaked_u10_t2_b200_il, cloaked_u10_t2_b500_il]) 
il_u10.round(2)

# cloaking top 5 ranks
cloaked_u10_t5_b200 = get_cloaking(5, c_2193_u, 200, t_2193_u10)
cloaked_u10_t5_b500 = get_cloaking(5, c_2193_u, 500, t_2193_u10)
# calculate information loss
cloaked_u10_t5_b200_il = get_information_loss(t_2193_u10, cloaked_u10_t5_b200, 'cloaking u10 top5 b200m')
cloaked_u10_t5_b500_il = get_information_loss(t_2193_u10, cloaked_u10_t5_b500, 'cloaking u1010 top5 b500m')
# adding to table
il_u10 = pd.concat([il_u10, cloaked_u10_t5_b200_il, cloaked_u10_t5_b500_il]) 
il_u10.round(2)
#
#il_u10.to_csv('Output/Masking/Metrics/dist_Cloaking_u10s_sig_informationloss.csv', index=False) 

#cloaking users with median sampling rates of 10 seconds and over
il_o10 = get_desc_t(t_2193_o10)
il_o10.round(2)
# min, meax etc number of points of raw trajectroy
r_o10 =  get_desc_t(t_2193_o10, False)
r_o10
# cloaking top 2 ranks
cloaked_o10_t2_b200 = get_cloaking(2, c_2193_u, 200, t_2193_o10)
cloaked_o10_t2_b500 = get_cloaking(2, c_2193_u, 500, t_2193_o10)
# calculate information loss
cloaked_o10_t2_b200_il = get_information_loss(t_2193_o10, cloaked_o10_t2_b200, 'cloaking o10 top2 b200m')
cloaked_o10_t2_b500_il = get_information_loss(t_2193_o10, cloaked_o10_t2_b500, 'cloaking o10 top2 b500m')
# adding to table
il_o10 = pd.concat([il_o10, cloaked_o10_t2_b200_il, cloaked_o10_t2_b500_il]) 
il_o10.round(2)

# cloaking top 5 ranks
cloaked_o10_t5_b200 = get_cloaking(5, c_2193_u, 200, t_2193_o10)
cloaked_o10_t5_b500 = get_cloaking(5, c_2193_u, 500, t_2193_o10)
# calculate information loss
cloaked_o10_t5_b200_il = get_information_loss(t_2193_o10, cloaked_o10_t5_b200, 'cloaking o10 top5 b200m')
cloaked_o10_t5_b500_il = get_information_loss(t_2193_o10, cloaked_o10_t5_b500, 'cloaking o1010 top5 b500m')
# adding to table
il_o10 = pd.concat([il_o10, cloaked_o10_t5_b200_il, cloaked_o10_t5_b500_il]) 
il_o10.round(2)



#%% combine tables
il.insert(1, 'data_sample', 'full')
il_u6.insert(1, 'data_sample', 'sampling interval u 60s')
il_o6.insert(1, 'data_sample', 'sampling interval o 60s')
il_u10.insert(1, 'data_sample', 'sampling interval u 10s')
il_o10.insert(1, 'data_sample', 'sampling interval o 10s')

#
il_a = pd.concat([il,  il_u10, il_o10, il_u6, il_o6,]) 
il_a.reset_index(drop=True, inplace=True)
il_a

#
#il_a.to_csv('Output/Masking/Metrics/dist_Cloaking_sig_informationloss_all.csv', index=False) 
#il_a.round(2)
# smaller table
il_a_r = il_a.drop(columns=['min_n_pts_lst_u', 'max_n_pts_lst_u', 'mean_n_pts_lst_u', 'median_n_pts_lst_u', 'stdv_n_pts_lst_u'])
il_a_r.round(2)
#
il_a_r = il_a_r.fillna(0)
il_a_r.round(2)
#
il_a_r_csv = il_a_r.round(2)
il_a_r_csv.to_csv('Output_Cloaking/A_1_8_03_top100_ftdf_150kmh_nf_dist_Cloaking_sig_mindist_informationloss_all_r.csv', index=False) 



#%% save cloaked trajectories to csv
cloaked_t2_b100.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_t2_b200.csv', index=False) 
cloaked_t2_b200.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_t2_b200.csv', index=False) 
cloaked_t5_b200.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_t5_b200.csv', index=False) 
cloaked_t5_b500.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_t5_b500.csv', index=False) 
cloaked_u60_t2_b500.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u60_t2_b500.csv', index=False) 
cloaked_u60_t2_b200.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u60_t2_b200.csv', index=False) 
cloaked_u60_t5_b200.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u60_t5_b200.csv', index=False) 
cloaked_u60_t5_b500.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u60_t5_b500.csv', index=False) 
cloaked_o60_t2_b200.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o60_t2_b200.csv', index=False) 
cloaked_o60_t2_b500.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o60_t2_b500.csv', index=False) 
cloaked_o60_t5_b200.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o60_t5_b200.csv', index=False) 
cloaked_o60_t5_b500.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o60_t5_b500.csv', index=False) 
cloaked_br.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_br.csv', index=False) 
cloaked_u10_t2_b200.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u10_t2_b200.csv', index=False) 
cloaked_u10_t2_b500.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u10_t2_b500.csv', index=False) 
cloaked_u10_t5_b200.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u10_t5_b200.csv', index=False) 
cloaked_u10_t5_b500.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u10_t5_b500.csv', index=False) 
cloaked_o10_t2_b200.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o10_t2_b200.csv', index=False) 
cloaked_o10_t2_b500.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o10_t2_b500.csv', index=False) 
cloaked_o10_t5_b200.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o10_t5_b200.csv', index=False) 
cloaked_o10_t5_b500.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o10_t5_b500.csv', index=False) 
il_a_r_csv.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_dist_Cloaking_sig_mindist_informationloss_all_r.csv', index=False) 





#%% get traj length after cloaking

# geopandas df to trajectoryCollection
print(type(cloaked_o10_t5_b500))
# create trajectory collection in movingpandas
import movingpandas as mpd
traj_collection_co10_t5_500 = mpd.TrajectoryCollection(cloaked_o10_t5_b500, 'tid', t='datetime_akl_tz_dt', x='lng', y='lat')
print(type(traj_collection_co10_t5_500))
traj_collection_co10_t5_500 # 352 trajectories


#%% define function to get descriptive statitics
def get_stats(df, trajcollection):

    # some descriptive statistics for data sample by trajectory
    t_descr_l = [] # empty list

    for tid in df.tid.unique():
        print(tid)

        # get trajectory
        t = trajcollection.get_trajectory(tid)
        print(t.crs)
        #print(t)
        # get trajectory length in m
        l_m = t.get_length()
        print(l_m)
        # get sampling rate of trajectory
        si = t.get_sampling_interval() # "computed as the median time difference between consecutice rows in th the trajectory's df"
        # same result as t.df.timedelta.median()
        print(si)
        # median radius of gyration
        #   SKMOB

        t_descr_l.append((tid, l_m , si)) # save centroid and cluster number to list
    
    # list to df
    t_descr_df = pd.DataFrame(t_descr_l, columns=['tid', 'traj_length_m', 'traj_sampling'])
    
    # convert timedelta to seconds and m to km
    t_descr_df['traj_sampling_s'] = t_descr_df['traj_sampling'] /np.timedelta64(1,'s')
    t_descr_df['traj_length_km'] = t_descr_df['traj_length_m'] / 1000
    t_descr_df.head()
    
    # get min, max, median
    t_descr_stats = pd.DataFrame(np.array(  [['min', t_descr_df['traj_sampling_s'].min(), round(t_descr_df['traj_length_km'].min(), 3)], 
                            ['max', t_descr_df['traj_sampling_s'].max(), round(t_descr_df['traj_length_km'].max(), 3)],
                            ['median', t_descr_df['traj_sampling_s'].median(), round(t_descr_df['traj_length_km'].median(),3)]]),
                columns=['traj_stats', 'traj_sampling_s', 'traj_length_km'])
    return(t_descr_stats, t_descr_df)


#%%
t_c_010_t5_b500_desc, t__c_010_t5_b500_length_samplingr = get_stats(cloaked_o10_t5_b500, traj_collection_co10_t5_500)
t_c_010_t5_b500_desc
#%% rename columns to distinguish between traj length before and after masking
t__c_010_t5_b500_length_samplingr.rename(columns={'traj_length_m':'traj_length_m_after', 'traj_sampling' : 'traj_sampling_after',
                                                    'traj_sampling_s' : 'traj_sampling_s_after', 'traj_length_km' : 'traj_length_km_after' }, inplace=True)
t__c_010_t5_b500_length_samplingr






#%% join info on traj length after masking to df
print(cloaked_o10_t5_b500['tid_sampling_rate_u10s'].unique()) # no True?
cloaked_o10_t5_b500_u10 = cloaked_o10_t5_b500.loc[cloaked_o10_t5_b500['tid_sampling_rate_u10s'] == True].copy()

#%%
cloaked_o10_t5_b500_tl = cloaked_o10_t5_b500_u10.merge(t__c_010_t5_b500_length_samplingr, how='left', on='tid')
print( len(cloaked_o10_t5_b500_u10) - len(cloaked_o10_t5_b500_tl), 'expected 0')
cloaked_o10_t5_b500_tl
#%% calculate difference in traj length
cloaked_o10_t5_b500_tl['traj_length_km_diff'] = cloaked_o10_t5_b500_tl['traj_length_km_after'] -  cloaked_o10_t5_b500_tl['traj_length_km']
print(cloaked_o10_t5_b500_tl['traj_length_km_diff'].min()) #1.4 km
print(cloaked_o10_t5_b500_tl['traj_length_km_diff'].max()) # 224.8 km
cloaked_o10_t5_b500_tl_utid = cloaked_o10_t5_b500_tl.drop_duplicates(subset=['tid'])
print(cloaked_o10_t5_b500_tl_utid['traj_length_km_diff'].median()) # 13.8 km

#%%
#%% trajectory length
binwidth = 10
fig, ax = plt.subplots(1, figsize=(22,6))
#ax.set_facecolor('#1d1135')
n, bins, patches = plt.hist(cloaked_o10_t5_b500_tl_utid.traj_length_km_after, color='#00467F', 
                            #bins='doane'
                            bins=range(min(cloaked_o10_t5_b500_tl_utid['traj_length_km_after'].astype('int')), max(cloaked_o10_t5_b500_tl_utid['traj_length_km_after'].astype('int')), binwidth)
                            )
#grid
ax.xaxis.grid() # horizontal lines
# ticks
xticks = [(bins[idx+1] + value)/2 for idx, value in enumerate(bins[:-1])]
xticks_labels = [ "{:.0f} to {:.0f}".format(value, bins[idx+1]) for idx, value in enumerate(bins[:-1])]
plt.xticks(xticks, labels = xticks_labels, fontsize=13, rotation=90)
ax.tick_params(axis='x', which='both',length=0)

#plt.title('Histogram of trajectory length\n', loc = 'left', fontsize = 20, c='w')
plt.xlabel('\nTrajectory length in km', fontsize=14)
plt.ylabel('Number of trajecories', fontsize=14)

plt.axvline(cloaked_o10_t5_b500_tl_utid['traj_length_km_after'].median(), color='k', linestyle='dashed', linewidth=1)
min_ylim, max_ylim = plt.ylim()
plt.text(cloaked_o10_t5_b500_tl_utid['traj_length_km_after'].median()*1.05, max_ylim*0.85, '{:.2f} km median trajectory length'.format(cloaked_o10_t5_b500_tl_utid['traj_length_km_after'].median()), fontsize = 16)

plt.show()

#%%
#%% trajectory length
binwidth = 10
fig, ax = plt.subplots(1, figsize=(22,6))
#ax.set_facecolor('#1d1135')
n, bins, patches = plt.hist(cloaked_o10_t5_b500_tl_utid.traj_length_km, color='#00467F', 
                            #bins='doane'
                            bins=range(min(cloaked_o10_t5_b500_tl_utid['traj_length_km'].astype('int')), max(cloaked_o10_t5_b500_tl_utid['traj_length_km'].astype('int')), binwidth)
                            )
#grid
ax.xaxis.grid() # horizontal lines
# ticks
xticks = [(bins[idx+1] + value)/2 for idx, value in enumerate(bins[:-1])]
xticks_labels = [ "{:.0f} to {:.0f}".format(value, bins[idx+1]) for idx, value in enumerate(bins[:-1])]
plt.xticks(xticks, labels = xticks_labels, fontsize=13, rotation=90)
ax.tick_params(axis='x', which='both',length=0)

#plt.title('Histogram of trajectory length\n', loc = 'left', fontsize = 20, c='w')
plt.xlabel('\nTrajectory length in km', fontsize=14)
plt.ylabel('Number of trajecories', fontsize=14)

plt.axvline(cloaked_o10_t5_b500_tl_utid['traj_length_km'].median(), color='k', linestyle='dashed', linewidth=1)
min_ylim, max_ylim = plt.ylim()
plt.text(cloaked_o10_t5_b500_tl_utid['traj_length_km'].median()*1.05, max_ylim*0.85, '{:.2f} km median trajectory length'.format(cloaked_o10_t5_b500_tl_utid['traj_length_km'].median()), fontsize = 16)

plt.show()

#%%