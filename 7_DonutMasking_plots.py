#%%
import os

import pandas as pd
import seaborn as sns
import matplotlib 
import matplotlib.pyplot as plt

# set wd
#os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.chdir('/Volumes/UNTITLED/Output_280723/')


#%% read data
top_donut_informationloss = pd.read_csv('A_1_8_03_top100_ftdf_150kmh_nf_donutmasking_informationloss.csv') 

#%%
top_donut_informationloss['FileName'] = top_donut_informationloss['method'].str.replace('_top2','')
top_donut_informationloss['FileName'] = top_donut_informationloss['FileName'].str.replace('_top5','')
top_donut_informationloss['FileName'] = top_donut_informationloss['FileName'].str[:-2]

top_donut_informationloss['MaskingDistance'] = top_donut_informationloss['FileName'].str[7:].astype(int)
top_donut_informationloss['SampleInterval'] = 'all' #top_donut_informationloss['u_median_traj_sampling_s']

top_donut_informationloss['before_length_km'] = top_donut_informationloss['raw_traj_length_km_u_sum']
top_donut_informationloss['rg_km_raw'] = top_donut_informationloss['raw_radius_of_gyration_km']
top_donut_informationloss['per_pts_lst'] = top_donut_informationloss['per_informationloss']

top_donut_informationloss.head()


#%% top 2 and top 5 significant locations in one plot
def il_plot(sigloclevel2, sigloclevel5, xvariable):
    # get info for title and file name
    DonutMethod = sigloclevel5['FileName'].unique()[0]
    print(DonutMethod)
    MaskingDistance= sigloclevel5['MaskingDistance'].unique()[0]
    SampleInterval= sigloclevel5['SampleInterval'].unique()[0]

    # plotting
    fig, ax = plt.subplots(figsize=(6,6))

    sns.regplot(x=sigloclevel5[xvariable], y=sigloclevel5.per_pts_lst,
            scatter_kws = {'color': 'red', 'alpha': 0.5},
            line_kws = {'color': 'red'},
            ax=ax, label='5 significant locations')
    sns.regplot(x=sigloclevel2[xvariable], y=sigloclevel2.per_pts_lst,
            scatter_kws = {'color': 'cornflowerblue', 'alpha': 0.5},
            line_kws = {'color': 'cornflowerblue'},
            ax=ax, label='2 significant locaions')

    if xvariable == 'before_length_km':
        ax.set(ylabel='information loss (%)', xlabel='trajectory length (km)')
    elif xvariable == 'rg_km_raw':
        ax.set(ylabel='information loss (%)', xlabel='radius of gyration (km)')
    else:
        ax.set(ylabel='information loss (%)', xlabel=xvariable)
        
    ax.legend()
    plt.title(f'Donut masking minimum distance: {MaskingDistance}, {SampleInterval} sampling rate') 
    
    if xvariable == 'before_length_km':
        xvar = 'ILvsTL'
        subf = 'TrajectoryLength'
    elif xvariable == 'rg_km_raw':
        xvar = 'ILvsRoG'
        subf = 'RadiusOfGyration'
    else:
        xvar = 'xvar'
        subf = 'other'
    plt.savefig(f'DonutPlots/sigloc/{subf}/{xvar}_{DonutMethod}.png', bbox_inches='tight', dpi=300)

    return(plt.show())




#%%
print(top_donut_informationloss.method.unique())
# ['d_top2_mind_150.0', 'd_top2_mind_200.0', 'd_top2_mind_250.0', 'd_top2_mind_300.0', 'd_top2_mind_500.0', 
# 'd_top5_mind_150.0', 'd_top5_mind_200.0', 'd_top5_mind_250.0', 'd_top5_mind_300.0', 'd_top5_mind_500.0']

#%%
xvar_l = ['before_length_km', 'rg_km_raw']

for i in xvar_l:
    print(i) # trajectory length or radius of gyration
    # plot all sampling rates
    # min 150m
    il_plot(top_donut_informationloss.loc[top_donut_informationloss['method'] == 'd_top2_mind_150.0'].copy(),
            top_donut_informationloss.loc[top_donut_informationloss['method'] == 'd_top5_mind_150.0'].copy(), 
            i)
    # min 200m
    il_plot(top_donut_informationloss.loc[top_donut_informationloss['method'] == 'd_top2_mind_200.0'].copy(),
            top_donut_informationloss.loc[top_donut_informationloss['method'] == 'd_top5_mind_200.0'].copy(), 
            i)
    # min 250m
    il_plot(top_donut_informationloss.loc[top_donut_informationloss['method'] == 'd_top2_mind_250.0'].copy(),
            top_donut_informationloss.loc[top_donut_informationloss['method'] == 'd_top5_mind_250.0'].copy(), 
            i)
    # min 300m
    il_plot(top_donut_informationloss.loc[top_donut_informationloss['method'] == 'd_top2_mind_300.0'].copy(),
            top_donut_informationloss.loc[top_donut_informationloss['method'] == 'd_top5_mind_300.0'].copy(), 
            i)
    # min 350m
    #il_plot(top_donut_informationloss.loc[top_donut_informationloss['method'] == 'd_top2_mind_350.0'].copy(),#empty
    #        top_donut_informationloss.loc[top_donut_informationloss['method'] == 'd_top5_mind_350.0'].copy(), #empty
    #        i)
    
