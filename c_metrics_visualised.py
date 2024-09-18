#%% combine information of different cloaking methods
#########

#%% information loss
# cloaked_t_il # r10, range 100 to 150
# concat cloaked_t_il so that all 'cloaking methods' and repetition are in one df
t_cloaked_95mcp_r100150_il_repeated10 = pd.concat(cloaked_t_il)
#%% export
t_cloaked_95mcp_r100150_il_repeated10.to_parquet('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after10r/metrics/t_cloaked_95mcp_r100150_il_repeated10.parquet', engine='fastparquet')


#%% function for boxplot - one cloaking method
import seaborn as sns
import matplotlib.pyplot as plt


def get_boxplot_metrics(df_metrics, umetric, saveplot = False, pltname = 'output', opath = 'E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/'):
    ####
    # df: concated df of all cloaking methods
    # umetric: column of interest as str , i.e., 'percentage_pts_lst
    ####

    # split into separate columns based on _
    df_metrics[['sigLoc', 'og_cloakingRange']] = df_metrics['cloaking_method'].str.split('_', expand=True)
    df_metrics['sigLoc_int'] = df_metrics['sigLoc'].str.split('sigLoc').str[0].astype(int)

    # boxplot style
    plt.style.use('ggplot')
    sns.set(style='whitegrid')
    plt.figure(figsize=(8, 6)) 
    
    sns.boxplot(x='og_cloakingRange', y=umetric, hue= 'sigLoc_int', data=df_metrics)

    #plt.gca().invert_yaxis()
    #plt.title('Information loss after repeating cloaking 100 times')
    plt.xlabel('Cloaking radius (m)')
    plt.ylabel('information loss (%) by user')
    plt.legend(title = 'level of significance cloaked', bbox_to_anchor=(1.05, 1.0), loc='upper left')

    if saveplot == True:
        r = df_metrics['repetition'].max() + 1
        plt.savefig(f'{opath}after{r}r/metrics/{pltname}.png', dpi=300, transparent=True, bbox_inches='tight')
    
    plt.show()

#%%
get_boxplot_metrics(t_cloaked_95mcp_r100150_il_repeated10, 'percentage_pts_lst', True, 't_cloaked_95mcp_r100150_il_repeated10')
    

# %%
