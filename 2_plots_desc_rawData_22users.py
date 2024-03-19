#%%
len(t_2193_sig_desc) # number of trajectory points
#%%
t_2193_sig_desc.groupby(['stop_segment'])['nzl'].count() # number of stop segments

#%%
t_2193_sig_desc.tid.nunique()
#%%
t_2193_sig_desc.uid.nunique()


#%%
print(t_2193_sig_desc.datetime_akl_tz.min())
print(t_2193_sig_desc.datetime_akl_tz.max())

#%%
t_2193_sig_desc.columns

#%%
t_2193_sig_desc['dataSample'].unique()
#%%
t_2193_sig_desc.u_median_traj_sampling_s
#%%
print(t_2193_sig_desc.traj_sampling_s.min())
print(t_2193_sig_desc.traj_sampling_s.max())
print(t_2193_sig_desc.traj_sampling_s.median())

# histogram without outliers
fig, ax = plt.subplots()
sns.histplot(data=t_2193_sig_desc, x='traj_sampling_s', ax=ax, binwidth=5)
plt.axvline(x=t_2193_sig_desc.traj_sampling_s.median(), color='red', linestyle='--')
ax.text(0.15, 0.98, f'median: {int(round(t_2193_sig_desc.traj_sampling_s.median(),0))}s', ha="left", va="top", transform=ax.transAxes, color = 'red')
ax.ticklabel_format(style='plain', axis='y')
ax.set_xlim(0, 60)
ax.set(xlabel='trajectory sampling interval in seconds')
# add thousands seperator
ax.get_yaxis().set_major_formatter(
matplotlib.ticker.FuncFormatter(lambda x, p: format(int(x), ',')))


#%%
print(round(t_2193_sig_desc.u_radius_of_gyration_km.min(),2))
print(round(t_2193_sig_desc.u_radius_of_gyration_km.max(),2))
print(round(t_2193_sig_desc.u_radius_of_gyration_km.median(),2))

fig, ax = plt.subplots()
sns.histplot(data=t_2193_sig_desc, x='u_radius_of_gyration_km', ax=ax, binwidth=5)
ax.set_xlim(0, 100)
ax.set(xlabel='Radius of gyration (km) by an individual')
ax.text(0.425, 0.98, f'median: {round(t_2193_sig_desc.u_radius_of_gyration_km.median(),2)}km', ha="left", va="top", transform=ax.transAxes, color = 'red')
plt.axvline(x=t_2193_sig_desc.u_radius_of_gyration_km.median(), color='red', linestyle='--')
# add thousands seperator
ax.get_yaxis().set_major_formatter(
matplotlib.ticker.FuncFormatter(lambda x, p: format(int(x), ',')))

#%%
print(round(t_2193_sig_desc.t_l_m.min(),2))
print(round(t_2193_sig_desc.t_l_m.max(),2))
print(round(t_2193_sig_desc.t_l_m.median(),2))

#sns.histplot(data=t_2193_sig_desc, x='t_l_m')
fig, ax = plt.subplots()
sns.histplot(data=t_2193_sig_desc, x='traj_length_km', ax=ax, binwidth = 20) #, kde=True)
ax.set(xlabel='Trajectory length (km)')
ax.set_xlim(0, 500)
ax.text(0.18, 0.98, f'median: {round(t_2193_sig_desc.traj_length_km.median(),1)}km', ha="left", va="top", transform=ax.transAxes, color = 'red')
plt.axvline(x=t_2193_sig_desc.traj_length_km.median(), color='red', linestyle='--')
# add thousands seperator
ax.get_yaxis().set_major_formatter(
matplotlib.ticker.FuncFormatter(lambda x, p: format(int(x), ',')))


# %%
