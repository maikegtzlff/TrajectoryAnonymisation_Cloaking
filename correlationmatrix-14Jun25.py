#%% load metric df
import pandas as pd
cloaked_metrics = pd.read_parquet('D:/output_final/cloaking_metrics/combined/threeSamples_cloaking_metrics.parquet')
#%% want a correlation matrix for each data sample and cloaking parameter setting
print(cloaked_metrics.cloaking_method_sample.nunique())
print(cloaked_metrics.cloaking_method_sample.unique())
#check positive and negative values are as expected
cloaked_metrics['u_dist_km_chng_per'] = cloaked_metrics['u_dist_km_chng_per']*-1
cloaked_metrics['uid_n_point_id_chng_per'] = cloaked_metrics['uid_n_point_id_chng_per']*-1
#%%
print("u_dist_km_chng_per")
print(cloaked_metrics['u_dist_km_chng_per'].min())
print(cloaked_metrics['u_dist_km_chng_per'].max())
print("uid_n_point_id_chng_per")
print(cloaked_metrics['uid_n_point_id_chng_per'].min())
print(cloaked_metrics['uid_n_point_id_chng_per'].max()) # all positive as expected
cloaked_metrics.head()

#%%
cloaked_metrics_dfs = {cat: sub_df for cat, sub_df in cloaked_metrics.groupby('cloaking_method_sample')}

#%% look at information loss and decrease in trajectory length metrics
for i in cloaked_metrics.cloaking_method_sample.unique():
    min_dect = cloaked_metrics_dfs[i]['u_dist_km_chng_per'].min()
    if min_dect < 0:
        print(f"{i}: Negative minimum u_dist_km_chng_per = {min_dect}")
    max_dect = cloaked_metrics_dfs[i]['u_dist_km_chng_per'].max()
    if max_dect < 0:
        print(f"{i}: Negative maximum u_dist_km_chng_per = {max_dect}")

    min_il = cloaked_metrics_dfs[i]['uid_n_point_id_chng_per'].min()
    if min_il < 0:
        print(f"{i}: Negative minimum uid_n_point_id_chng_per = {min_il}")
    max_il = cloaked_metrics_dfs[i]['uid_n_point_id_chng_per'].max()
    if max_il < 0:
        print(f"{i}: Negative maximum u_dist_km_chng_per = {max_il}")

    



#%%
corr_matrices = []  # To store all ordered correlation matrices
titles = []         # To store titles for plotting

label_mapping = {
    'uid_n_point_id_chng_per': 'Information loss',
    'u_dist_km_chng_per': 'Decrease in distance recorded',
    'rog_km_raw_chng_per': 'Change in RoG (%)',
    'u_mcp_area_m2_chng_per': 'Change in MCP (%)',
    'LocNum_jsd': 'JSD of LocNum',
    'duration_jsd': 'JSD of duration',
    'irank_jsd': 'JSD of i-rank'
}

ordered_labels = [
    'Information loss',
    'Decrease in distance recorded',
    'Change in RoG (%)',
    'Change in MCP (%)',
    'JSD of LocNum',
    'JSD of duration',
    'JSD of i-rank'
]

columns_to_drop = [
    'iteration', 'u_mcp_level', 'siglvl', 'u_dist_km_raw', 'u_dist_km',
    'u_mcp_area_m2_raw', 'u_mcp_area_m2', 'uid_n_point_id_raw',
    'uid_n_point_id', 'rog_km_raw', 'rog_km'
]

# Loop over all items in cloaked_metrics_dfs
for name, df in cloaked_metrics_dfs.items():
    df = df.copy()

    # Keep only numeric columns
    df_num = df.select_dtypes(include=['int', 'float'])

    # Drop unnecessary columns if they exist
    cols_to_drop_present = [col for col in columns_to_drop if col in df_num.columns]
    df_num.drop(columns=cols_to_drop_present, inplace=True)

    # Compute correlation
    corr = df_num.corr()

    # Rename and reorder
    corr_renamed = corr.rename(index=label_mapping, columns=label_mapping)
    corr_ordered = corr_renamed.reindex(index=ordered_labels, columns=ordered_labels)

    # Append to list
    corr_matrices.append(corr_ordered)
    titles.append(name)





#%% look up which matrix in the list belongs to which data sample
for i, title in enumerate(titles):
    print(f"{i}: {title}")

#%% 5: range(100, 151)_sigloc_2_UberMedia
corr_matrices[5].loc['Change in MCP (%)', 'JSD of i-rank']
#%% 8: range(100, 151)_sigloc_5_UberMedia
corr_matrices[8].loc['Change in MCP (%)', 'JSD of i-rank']
#%%2: range(100, 151)_sigloc_10_UberMedia
corr_matrices[2].loc['Change in MCP (%)', 'JSD of i-rank']



#%% 14: range(200, 301)_sigloc_2_UberMedia
print('200 to 300')
corr_matrices[14].loc['Change in MCP (%)', 'JSD of i-rank']
#%%17: range(200, 301)_sigloc_5_UberMedia
corr_matrices[17].loc['Change in MCP (%)', 'JSD of i-rank']
#%% 11: range(200, 301)_sigloc_10_UberMedia
corr_matrices[11].loc['Change in MCP (%)', 'JSD of i-rank']


#%%23: range(400, 501)_sigloc_2_UberMedia
print('400 to 500')
corr_matrices[23].loc['Change in MCP (%)', 'JSD of i-rank']
#%%26: range(400, 501)_sigloc_5_UberMedia
corr_matrices[26].loc['Change in MCP (%)', 'JSD of i-rank']
#%%20: range(400, 501)_sigloc_10_UberMedia
corr_matrices[20].loc['Change in MCP (%)', 'JSD of i-rank'] # negative

#%%
values = [
    corr_matrices[5].loc['Change in MCP (%)', 'JSD of i-rank'],
    corr_matrices[8].loc['Change in MCP (%)', 'JSD of i-rank'],
    corr_matrices[2].loc['Change in MCP (%)', 'JSD of i-rank'],
    corr_matrices[14].loc['Change in MCP (%)', 'JSD of i-rank'],
    corr_matrices[17].loc['Change in MCP (%)', 'JSD of i-rank'],
    corr_matrices[11].loc['Change in MCP (%)', 'JSD of i-rank'],
    #corr_matrices[23].loc['Change in MCP (%)', 'JSD of i-rank'],
    #corr_matrices[26].loc['Change in MCP (%)', 'JSD of i-rank']
]

min_val = min(values)
max_val = max(values)

print(f"Min: {min_val}")
print(f"Max: {max_val}")



#%%
''' matrices of interest
5: range(100, 151)_sigloc_2_UberMedia       vs  20: range(400, 501)_sigloc_10_UberMedia
3: range(100, 151)_sigloc_2_Geolife_Beijing vs  18: range(400, 501)_sigloc_10_Geolife_Beijing
4: range(100, 151)_sigloc_2_Geolife_all     vs  19: range(400, 501)_sigloc_10_Geolife_all
'''

corr_matrices_sel = [corr_matrices[5], corr_matrices[20], corr_matrices[3], corr_matrices[18], corr_matrices[4], corr_matrices[19]]  # Replace with your actual corr dataframes

print(corr_matrices_sel[0].equals(corr_matrices[5]))

#%% look at matrix
corr_matrices_sel[0].head()



#%%
import seaborn as sns
import numpy as np
import matplotlib.pyplot as plt

titles = [
    "irregular city level\n(2 significant locations\ncloaked at 100 to 150m)",
    "irregular city level\n(10 significant locations\ncloaked at 400 to 500m)",
    "regular city level\n(2 significant locations\ncloaked at 100 to 150m)",
    "regular city level\n(10 significant locations\ncloaked at 400 to 500m)",
    "regular intercity level\n(2 significant locations\ncloaked at 100 to 150m)",
    "regular intercity level\n(10 significant locations\ncloaked at 400 to 500m)"
]

subplot_labels = ['A', 'B', 'C', 'D', 'E', 'F']


#%% same colourramp applied to all correlation matrix
import seaborn as sns
import numpy as np
import matplotlib.pyplot as plt

# Step 1: Compute global min and max
all_vals = np.concatenate([corr.values.flatten() for corr in corr_matrices_sel])
vmin = np.min(all_vals)
vmax = np.max(all_vals)

# Set up figure and axes
fig, axes = plt.subplots(3, 2, figsize=(20, 25))
cbar_ax = fig.add_axes([0.865, 0.15, 0.015, 0.7])  # Shifted left to avoid title overlap

for i, (ax, corr, title, label) in enumerate(zip(axes.flatten(), corr_matrices_sel, titles, subplot_labels)):
    row, col = divmod(i, 2)  # For 3x2 layout

    mask = np.triu(np.ones_like(corr, dtype=bool))
    sns.heatmap(
        corr,
        annot=True,
        mask=mask,
        cmap='bwr_r',
        center=0,
        linewidths=.5,
        fmt=".2f",
        annot_kws={"size": 22},
        ax=ax,
        vmin=vmin,
        vmax=vmax,
        cbar=ax == axes[0, 0],
        cbar_ax=cbar_ax if ax == axes[0, 0] else None
    )

    # Only show y-axis labels on the left column
    if col != 0:
        ax.set_yticks([])
        ax.set_ylabel('')
    else:
        ax.tick_params(axis='y', labelsize=22)

    # Only show x-axis labels on the bottom row
    if row != 2:
        ax.set_xticks([])
        ax.set_xlabel('')
    else:
        ax.tick_params(axis='x', labelsize=22, labelrotation=45)
        for label_obj in ax.get_xticklabels():
            label_obj.set_ha('right')

    # Subplot label
    ax.text(-0.05, 1.05, label, transform=ax.transAxes,
            fontsize=22, fontweight='bold', va='top', ha='left')

    # Title
    ax.text(0.85, 1.05, title, transform=ax.transAxes,
            fontsize=24, fontweight='bold', va='top', ha='right')

# Tweak layout to avoid overlap
plt.subplots_adjust(left=0.05, right=0.89, top=0.95, bottom=0.05)
cbar_ax.tick_params(labelsize=22)

# Save and show
plt.savefig("//tsclient/R/AdvancedCloaking/output/final/plots/correlation/correlation_matrices_onelegend.svg", format='svg', dpi=600, bbox_inches='tight', pad_inches=0.2)
plt.show()



#%% matrix of all correlation matrices / landscape
# for the irregular sample, i.e. Auckland/UberMedina
#%% look up which matrix in the list belongs to which data sample
for i, title in enumerate(titles):
    print(f"{i}: {title}")
#%%

''' matrices of interest
5: range(100, 151)_sigloc_2_UberMedia
8: range(100, 151)_sigloc_5_UberMedia
2: range(100, 151)_sigloc_10_UberMedia


14: range(200, 301)_sigloc_2_UberMedia
17: range(200, 301)_sigloc_5_UberMedia
11: range(200, 301)_sigloc_10_UberMedia

23: range(400, 501)_sigloc_2_UberMedia   
26: range(400, 501)_sigloc_5_UberMedia
20: range(400, 501)_sigloc_10_UberMedia

'''

corr_matrices_sel_akl = [corr_matrices[5], corr_matrices[8], corr_matrices[2], 
                         corr_matrices[14], corr_matrices[17], corr_matrices[11],
                         corr_matrices[23], corr_matrices[26], corr_matrices[20],]  

print(corr_matrices_sel_akl[0].equals(corr_matrices[5]))



#%% GEOLIFE
for i, title in enumerate(titles):
    print(f"{i}: {title}")

#%% regular city level
#%% look up which matrix in the list belongs to which data sample

''' matrices of interest
3: range(100, 151)_sigloc_2_Geolife_Beijing
6: range(100, 151)_sigloc_5_Geolife_Beijing
0: range(100, 151)_sigloc_10_Geolife_Beijing

12: range(200, 301)_sigloc_2_Geolife_Beijing
15: range(200, 301)_sigloc_5_Geolife_Beijing
9: range(200, 301)_sigloc_10_Geolife_Beijing

21: range(400, 501)_sigloc_2_Geolife_Beijing
24: range(400, 501)_sigloc_5_Geolife_Beijing
18: range(400, 501)_sigloc_10_Geolife_Beijing
'''

corr_matrices_sel_beijing = [corr_matrices[3], corr_matrices[6], corr_matrices[0], 
                         corr_matrices[12], corr_matrices[15], corr_matrices[9],
                         corr_matrices[21], corr_matrices[24], corr_matrices[18],]  

print(corr_matrices_sel_beijing[0].equals(corr_matrices[3]))


#%% regular intercity level
''' matrices of interest
4: range(100, 151)_sigloc_2_Geolife_all
7: range(100, 151)_sigloc_5_Geolife_all
1: range(100, 151)_sigloc_10_Geolife_all

13: range(200, 301)_sigloc_2_Geolife_all
16: range(200, 301)_sigloc_5_Geolife_all
10: range(200, 301)_sigloc_10_Geolife_all

22: range(400, 501)_sigloc_2_Geolife_all
25: range(400, 501)_sigloc_5_Geolife_all
19: range(400, 501)_sigloc_10_Geolife_all
'''

corr_matrices_sel_geolife = [corr_matrices[4], corr_matrices[7], corr_matrices[1], 
                         corr_matrices[13], corr_matrices[16], corr_matrices[10],
                         corr_matrices[22], corr_matrices[25], corr_matrices[19],]  

print(corr_matrices_sel_geolife[0].equals(corr_matrices[4]))



#%% Compute global min/max across all
all_vals = np.concatenate([corr.values.flatten() for corr in corr_matrices])
global_vmin = np.min(all_vals)
global_vmax = np.max(all_vals)

#%%
import seaborn as sns
import numpy as np
import matplotlib.pyplot as plt

def plot_correlation_grid(
    corr_matrices_sel,
    titles,
    subplot_labels,
    fig_title,
    save_path,
    vmin=None,
    vmax=None
):
    # Compute global min/max if not provided
    if vmin is None or vmax is None:
        all_vals = np.concatenate([corr.values.flatten() for corr in corr_matrices_sel])
        vmin = np.min(all_vals)
        vmax = np.max(all_vals)

    # Setup 3x3 grid
    fig, axes = plt.subplots(3, 3, figsize=(24, 18))
    #cbar_ax = fig.add_axes([0.92, 0.15, 0.02, 0.7])  # Shared colorbar on right
    cbar_ax = fig.add_axes([0.89, 0.15, 0.015, 0.7]) # [left, bottom, width, height]

    for i, (ax, corr, title, label) in enumerate(zip(axes.flatten(), corr_matrices_sel, titles, subplot_labels)):
        row, col = divmod(i, 3)
        mask = np.triu(np.ones_like(corr, dtype=bool))

        sns.heatmap(
            corr,
            annot=True,
            mask=mask,
            cmap='bwr_r',
            center=0,
            linewidths=0.5,
            fmt=".2f",
            annot_kws={"size": 18},
            ax=ax,
            vmin=vmin,
            vmax=vmax,
            cbar=(ax == axes[0, 0]),
            cbar_ax=cbar_ax if ax == axes[0, 0] else None
        )

        # Axis ticks
        # Y-axis: only show ticks and labels on leftmost column
        if col != 0:
            ax.set_yticks([])
            ax.set_ylabel('')
        else:
            ax.tick_params(axis='y', labelsize=18)

        # X-axis: only show ticks and labels on bottom row
        if row != 2:
            ax.set_xticks([])
            ax.set_xlabel('')
        else:
            ax.tick_params(axis='x', labelsize=18)
            for label_obj in ax.get_xticklabels():
                label_obj.set_rotation(45)
                label_obj.set_ha('right')

        # Subplot label (A–I)
        ax.text(-0.05, 1.05, label, transform=ax.transAxes,
                fontsize=22, fontweight='bold', va='top', ha='left')

        # Subplot title
        ax.text(0.85, 1.05, title, transform=ax.transAxes,
                fontsize=20, fontweight='bold', va='top', ha='right')


    if fig_title:
        fig.suptitle(fig_title, fontsize=24, fontweight='bold', y=1.02)

    # Layout adjustment
    #plt.subplots_adjust(left=0.05, right=0.93, top=0.95, bottom=0.05, wspace=0.2, hspace=0.25)
    plt.subplots_adjust(left=0.05, right=0.91, top=0.95, bottom=0.05)
    cbar_ax.tick_params(labelsize=20)

    # Save with bbox_inches to prevent clipping
    plt.savefig(save_path, format='svg', dpi=600, bbox_inches='tight')
    plt.show()

#%%
plot_correlation_grid(
    corr_matrices_sel=corr_matrices_sel_akl,
    titles=[
    "2 significant locations\ncloaked at 100 to 150m",
    "5 significant locations\ncloaked at 100 to 150m",
    "10 significant locations\ncloaked at 100 to 150m",
    "2 significant locations\ncloaked at 200 to 300m",
    "5 significant locations\ncloaked at 200 to 300m",
    "10 significant locations\ncloaked at 200 to 300m",
    "2 significant locations\ncloaked at 400 to 500m",
    "5 significant locations\ncloaked at 400 to 500m",
    "10 significant locations\ncloaked at 400 to 500m",
    ],
    subplot_labels=['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I'],
    fig_title="Irregular City Level Data Sample",
    save_path="//tsclient/R/AdvancedCloaking/output/final/plots/correlation/correlation_matrices_onelegend_irregularcity.svg",
    vmin=global_vmin,
    vmax=global_vmax
)

plot_correlation_grid(
    corr_matrices_sel=corr_matrices_sel_beijing,
    titles=[
        "2 significant locations\ncloaked at 100 to 150m",
        "5 significant locations\ncloaked at 100 to 150m",
        "10 significant locations\ncloaked at 100 to 150m",
        "2 significant locations\ncloaked at 200 to 300m",
        "5 significant locations\ncloaked at 200 to 300m",
        "10 significant locations\ncloaked at 200 to 300m",
        "2 significant locations\ncloaked at 400 to 500m",
        "5 significant locations\ncloaked at 400 to 500m",
        "10 significant locations\ncloaked at 400 to 500m",
    ],
    subplot_labels=['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I'],
    fig_title="Regular City Level Data Sample",
    save_path="//tsclient/R/AdvancedCloaking/output/final/plots/correlation/correlation_matrices_onelegend_regularcity.svg",
    vmin=global_vmin,
    vmax=global_vmax
)

plot_correlation_grid(
    corr_matrices_sel=corr_matrices_sel_geolife,
    titles=[
        "2 significant locations\ncloaked at 100 to 150m",
        "5 significant locations\ncloaked at 100 to 150m",
        "10 significant locations\ncloaked at 100 to 150m",
        "2 significant locations\ncloaked at 200 to 300m",
        "5 significant locations\ncloaked at 200 to 300m",
        "10 significant locations\ncloaked at 200 to 300m",
        "2 significant locations\ncloaked at 400 to 500m",
        "5 significant locations\ncloaked at 400 to 500m",
        "10 significant locations\ncloaked at 400 to 500m",
    ],
    subplot_labels=['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I'],
    fig_title="Regular Intercity Level Data Sample",
    save_path="//tsclient/R/AdvancedCloaking/output/final/plots/correlation/correlation_matrices_onelegend_regularintercity.svg",
    vmin=global_vmin,
    vmax=global_vmax
)