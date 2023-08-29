
#%%
import os

import seaborn as sns
#sns.set_theme()
import matplotlib 
import matplotlib.pyplot as plt

os.chdir('H:/DataProcessing/MovementAnonymisation/Output_280723/')

#%% individual plots
for c in il_l_nna:
    CloakingMethod = c['masking_method'].unique()[0]
    print(CloakingMethod)
    # prep data for plotting
    c[['MaskingMethod', 'SignificanceLevel', 'MaskingDistance', 'SampleInterval']] = c['masking_method'].str.split('_', expand=True)
    c['SignificanceLevel'] = c['SignificanceLevel'].str[3:] # get number of significant locations
    MaskingMethod= c['MaskingMethod'].unique()[0]
    SignificanceLevel= c['SignificanceLevel'].unique()[0]
    MaskingDistance= c['MaskingDistance'].unique()[0]
    SampleInterval= c['SampleInterval'].unique()[0]

    #plotting
    # plot information loss vs trajectory length
    sns.regplot(x=c.before_length_km, y=c.per_pts_lst,
            scatter_kws = {"color": "black", "alpha": 0.5},
            line_kws = {"color": "red"})

    plt.title(f'{MaskingMethod} the {SignificanceLevel} most significant locations with a sampling rate of {SampleInterval}, cloaking distance: {MaskingDistance}') # {SampleInterval}')
    plt.xlabel('trajectory length (km)')
    plt.ylabel('information loss (%)')

    plt.savefig(f'CloakingPlots/individual/ILvsTrajectoryLength/ILvsTL{CloakingMethod}.png', bbox_inches='tight', dpi=300)
    plt.show()

    # plot information loss vs radius of gyration
    sns.regplot(x=c.rg_km_raw, y=c.per_pts_lst,
            scatter_kws = {"color": "black", "alpha": 0.5},
            line_kws = {"color": "red"})

    plt.title(f'{MaskingMethod} the {SignificanceLevel} most significant locations with a sampling rate of {SampleInterval}, cloaking distance: {MaskingDistance}') # {SampleInterval}')
    plt.xlabel('radius of gyration (km)')
    plt.ylabel('information loss (%)')

    plt.savefig(f'CloakingPlots/individual/ILvsRoG/ILvsRoG_{CloakingMethod}.png', bbox_inches='tight', dpi=300)
    plt.show()









#%% top 2 and top 5 significant locations in one plot
def il_plot(sigloclevel2, sigloclevel5, xvariable):
    # get info for title and file name
    CloakingMethod_sig = sigloclevel5['masking_method'].unique()[0]
    CloakingMethod = CloakingMethod_sig.replace('_top5','')
    print(CloakingMethod)
    MaskingDistance= sigloclevel5['MaskingDistance'].unique()[0]
    SampleInterval= sigloclevel5['SampleInterval'].unique()[0]

    # plotting
    fig, ax = plt.subplots(figsize=(6,6))

    sns.regplot(x=sigloclevel5[xvariable], y=sigloclevel5.per_pts_lst,
            scatter_kws = {'color': 'mediumblue', 'alpha': 0.5},
            line_kws = {'color': 'mediumblue'},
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
    plt.title(f'cloaking distance: {MaskingDistance}, {SampleInterval} sampling rate') 
    
    if xvariable == 'before_length_km':
        xvar = 'ILvsTL'
        subf = 'TrajectoryLength'
    elif xvariable == 'rg_km_raw':
        xvar = 'ILvsRoG'
        subf = 'RadiusOfGyration'
    else:
        xvar = 'xvar'
        subf = 'other'
    plt.savefig(f'CloakingPlots/sigloc/{subf}/{xvar}_{CloakingMethod}.png', bbox_inches='tight', dpi=300)

    return(plt.show())

#%%
xvar_l = ['before_length_km', 'rg_km_raw']

for i in xvar_l:
    print(i) # trajectory length or radius of gyration
    # plot all sampling rates
    il_plot(il_l_nna[0], il_l_nna[2], i)
    il_plot(il_l_nna[1], il_l_nna[3], i)

    # plot sampling rates under 10 seconds
    il_plot(il_l_nna[4], il_l_nna[6], i)
    il_plot(il_l_nna[5], il_l_nna[7], i)

    # plot sampling rates over 10 seconds
    il_plot(il_l_nna[8], il_l_nna[10], i)
    il_plot(il_l_nna[9], il_l_nna[11], i)

    # plot sampling rates under 60 seconds
    il_plot(il_l_nna[12], il_l_nna[14], i)
    il_plot(il_l_nna[13], il_l_nna[15], i)

    # plot sampling rates over 60 seconds
    il_plot(il_l_nna[16], il_l_nna[18], i)
    il_plot(il_l_nna[17], il_l_nna[19], i)

