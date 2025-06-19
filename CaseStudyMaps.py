#%%
import geopandas as gpd
import matplotlib.pyplot as plt
import contextily as ctx
import osmnx as ox


#%%
# Load the shapefile
shapefile_path = "D:/output_final/plots/maps/casestudy/data/Auckland_inner_city_boundary/Auckland_inner_city_boundary.shp"
akl = gpd.read_file(shapefile_path)
# reproject
akl_3857 = akl.to_crs(epsg=3857)





#%% Beijing CBD
shapefile_path = "D:/output_final/plots/maps/casestudy/data/BeijingCBD_hg548kt7784(1)/Beijing_studyarea.shp"
Bjng = gpd.read_file(shapefile_path)
# reproject
Bjng_3857 = Bjng.to_crs(epsg=3857)



#############################################################

##############
#%% urban overview
# -- Auckland Setup --
xmin_akl, ymin_akl, xmax_akl, ymax_akl = akl_3857.total_bounds
width_km_akl = (xmax_akl - xmin_akl) / 1000
height_km_akl = (ymax_akl - ymin_akl) / 1000
xmid_akl = (xmin_akl + xmax_akl) / 2
ymid_akl = (ymin_akl + ymax_akl) / 2

# -- Beijing Setup --
xmin_bj, ymin_bj, xmax_bj, ymax_bj = Bjng_roads_3857.total_bounds
width_km_bj = (xmax_bj - xmin_bj) / 1000
height_km_bj = (ymax_bj - ymin_bj) / 1000
xmid_bj = (xmin_bj + xmax_bj) / 2
ymid_bj = (ymin_bj + ymax_bj) / 2

# -- Calculate unified map extent (same width & height) --
max_width_km = max(width_km_akl, width_km_bj)
max_height_km = max(height_km_akl, height_km_bj)
max_width = max_width_km * 1000
max_height = max_height_km * 1000



#%% 
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import matplotlib.patheffects as path_effects
import contextily as ctx

# -- Global font size --
plt.rcParams.update({'font.size': 16})  # Global default

fig = plt.figure(figsize=(15, 5))  # Keep layout wide for 3 plots

# --- 1. Globe subplot ---
ax_globe = fig.add_axes([0.02, 0.1, 0.25, 0.8], projection=ccrs.Orthographic(central_longitude=160, central_latitude=-20))
ax_globe.coastlines()
ax_globe.set_global()
ax_globe.stock_img()

# Plot Auckland
ax_globe.plot(174.7633, -36.8485, 'ko', markersize=12, transform=ccrs.Geodetic())
txt_a = ax_globe.text(174.7633 + 5, -36.8485, "Tāmaki\nMakaurau\nAuckland", color='black', transform=ccrs.Geodetic(), fontsize=18)
txt_a.set_path_effects([
    path_effects.Stroke(linewidth=4, foreground='white'),
    path_effects.Normal()
])

# Plot Beijing
ax_globe.plot(116.4074, 39.9042, 'ko', markersize=12, transform=ccrs.Geodetic())
txt_b = ax_globe.text(116.4074 + 5, 39.9042, "Beijing", color='black', transform=ccrs.Geodetic(), fontsize=18)
txt_b.set_path_effects([
    path_effects.Stroke(linewidth=4, foreground='white'),
    path_effects.Normal()
])

# --- 2. Auckland Map ---
ax1 = fig.add_axes([0.30, 0.1, 0.33, 0.8])
akl_3857.plot(ax=ax1, facecolor='none', edgecolor='black', linewidth=0.8)

ax1.text(xmid_akl, ymid_akl - max_height * 0.57, f"{max_width_km:.1f} km",
         ha='center', va='top', fontsize=18)
ax1.text(xmid_akl - max_width * 0.57, ymid_akl, f"{max_height_km:.1f} km",
         ha='center', va='center', rotation=90, fontsize=18)


buffer_x = max_width * 0.05
buffer_y = max_height * 0.05
ax1.set_xlim(xmid_akl - max_width / 2 - buffer_x, xmid_akl + max_width / 2 + buffer_x)
ax1.set_ylim(ymid_akl - max_height / 2 - buffer_y, ymid_akl + max_height / 2 + buffer_y)
ax1.set_title("Tāmaki Makaurau Auckland,\nAotearoa New Zealand", fontsize=20)

ctx.add_basemap(ax1, source=ctx.providers.CartoDB.Positron, attribution=False)
ax1.tick_params(left=False, bottom=False, labelleft=False, labelbottom=False)
for spine in ax1.spines.values():
    spine.set_visible(True)
    spine.set_linewidth(1.2)
    spine.set_color('black')
ax1.text(0.02, 0.03, 'A', transform=ax1.transAxes,
         fontsize=22, fontweight='bold', va='bottom', ha='left',
         bbox=dict(facecolor='white', edgecolor='black', boxstyle='square,pad=0.35'))



# --- 3. Beijing Map ---
ax2 = fig.add_axes([0.64, 0.1, 0.33, 0.8])
Bjng_3857.plot(ax=ax2, facecolor='none', edgecolor='black', linewidth=1.2)

ax2.text(xmid_bj, ymid_bj - max_height * 0.57, f"{max_width_km:.1f} km",
         ha='center', va='top', fontsize=18)
ax2.text(xmid_bj + max_width * 0.58, ymid_bj, f"{max_height_km:.1f} km",
         ha='center', va='center', rotation=90, fontsize=18)

ax2.set_xlim(xmid_bj - max_width / 2 - buffer_x, xmid_bj + max_width / 2 + buffer_x)
ax2.set_ylim(ymid_bj - max_height / 2 - buffer_y, ymid_bj + max_height / 2 + buffer_y)
ax2.set_title("Beijing, China", fontsize=20)

ctx.add_basemap(ax2, source=ctx.providers.CartoDB.Positron, attribution=False)
ax2.tick_params(left=False, bottom=False, labelleft=False, labelbottom=False)
for spine in ax2.spines.values():
    spine.set_visible(True)
    spine.set_linewidth(1.2)
    spine.set_color('black')
ax2.text(0.02, 0.03, 'B', transform=ax2.transAxes,
         fontsize=22, fontweight='bold', va='bottom', ha='left',
         bbox=dict(facecolor='white', edgecolor='black', boxstyle='square,pad=0.35'))



plt.savefig("//tsclient/R/AdvancedCloaking/Figures/casestudy/CaseStudyMapsUrban_globe.svg", format="svg", dpi=600, bbox_inches='tight')
plt.savefig("//tsclient/R/AdvancedCloaking/Figures/casestudy/CaseStudyMapsUrban_globe.pdf", format="pdf", dpi=600, bbox_inches='tight')

plt.show()



#############################
#%% all of beijing and auckland downloaded from osm
import osmnx as ox
import geopandas as gpd
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import matplotlib.patheffects as path_effects
import contextily as ctx

# --- Download Auckland and Beijing boundaries from OSMnx ---
place_akl = "Auckland, New Zealand"
place_bj = "Beijing, China"

akl = ox.geocode_to_gdf(place_akl)
bj = ox.geocode_to_gdf(place_bj)

# --- Reproject to Web Mercator for plotting with contextily ---
akl_3857 = akl.to_crs(epsg=3857)
bj_3857 = bj.to_crs(epsg=3857)

#%% clip auckland to coastline
akl_3857.explore()
#%%
akl_cstl = gpd.read_file("D:\output_final\plots\maps\casestudy\data\kx-nz-coastlines-and-islands-polygons-topo-150k-GPKG(2)/nz-coastlines-and-islands-polygons-topo-150k.gpkg")
print(akl_cstl.crs)
#%%
akl_cstl_3857 = akl_cstl.to_crs(epsg=3857)
akl_cstl_3857.explore()
#%%
akl_cstl_3857_clipped = gpd.clip(akl_cstl_3857, akl_3857)
akl_cstl_3857_clipped.explore()
#%%
# Calculate bounds and midpoints for Auckland
xmin_akl, ymin_akl, xmax_akl, ymax_akl = akl_3857.total_bounds
width_km_akl = (xmax_akl - xmin_akl) / 1000
height_km_akl = (ymax_akl - ymin_akl) / 1000
xmid_akl = (xmin_akl + xmax_akl) / 2
ymid_akl = (ymin_akl + ymax_akl) / 2

# Calculate bounds and midpoints for Beijing
xmin_bj, ymin_bj, xmax_bj, ymax_bj = bj_3857.total_bounds
width_km_bj = (xmax_bj - xmin_bj) / 1000
height_km_bj = (ymax_bj - ymin_bj) / 1000
xmid_bj = (xmin_bj + xmax_bj) / 2
ymid_bj = (ymin_bj + ymax_bj) / 2

# Unified width and height (max of both)
max_width_km = max(width_km_akl, width_km_bj)
max_height_km = max(height_km_akl, height_km_bj)
max_width = max_width_km * 1000
max_height = max_height_km * 1000

buffer_x = max_width * 0.05
buffer_y = max_height * 0.05

# --- Start plotting ---
fig = plt.figure(figsize=(15, 5))

# 1) Globe with Auckland and Beijing points
ax_globe = fig.add_axes([0.02, 0.1, 0.25, 0.8], projection=ccrs.Orthographic(central_longitude=160, central_latitude=-20))
ax_globe.coastlines()
ax_globe.set_global()
ax_globe.stock_img()

# Plot points & labels with white outline
for lon, lat, name in [(174.7633, -36.8485, "Auckland"), (116.4074, 39.9042, "Beijing")]:
    ax_globe.plot(lon, lat, 'ko', markersize=8, transform=ccrs.Geodetic())
    txt = ax_globe.text(lon + 5, lat, name, color='black', transform=ccrs.Geodetic())
    txt.set_path_effects([
        path_effects.Stroke(linewidth=3, foreground='white'),
        path_effects.Normal()
    ])

# 2) Auckland boundary plot
ax1 = fig.add_axes([0.30, 0.1, 0.33, 0.8])
akl_cstl_3857_clipped.plot(ax=ax1, facecolor='none', edgecolor='black', linewidth=0.6)
ax1.set_xlim(xmid_akl - max_width / 2 - buffer_x, xmid_akl + max_width / 2 + buffer_x)
ax1.set_ylim(ymid_akl - max_height / 2 - buffer_y, ymid_akl + max_height / 2 + buffer_y)
ax1.set_title("Tāmaki Makaurau Auckland,\nAotearoa New Zealand", fontsize=12)
ctx.add_basemap(ax1, source=ctx.providers.CartoDB.Positron, attribution=False)
ax1.tick_params(left=False, bottom=False, labelleft=False, labelbottom=False)
for spine in ax1.spines.values():
    spine.set_visible(True)
    spine.set_linewidth(0.8)
    spine.set_color('black')
ax1.text(0.008, 0.01, 'A', transform=ax1.transAxes,
         fontsize=12, fontweight='bold', va='bottom', ha='left',
         bbox=dict(facecolor='white', edgecolor='black', boxstyle='square,pad=0.2'))

ax1.text(xmid_akl, ymid_akl - max_height * 0.57, f"{max_width_km:.1f} km", ha='center', va='top', fontsize=10)
ax1.text(xmid_akl - max_width * 0.57, ymid_akl, f"{max_height_km:.1f} km", ha='center', va='center', rotation=90, fontsize=10)

# 3) Beijing boundary plot
ax2 = fig.add_axes([0.64, 0.1, 0.33, 0.8])
bj_3857.plot(ax=ax2, facecolor='none', edgecolor='black', linewidth=1)
ax2.set_xlim(xmid_bj - max_width / 2 - buffer_x, xmid_bj + max_width / 2 + buffer_x)
ax2.set_ylim(ymid_bj - max_height / 2 - buffer_y, ymid_bj + max_height / 2 + buffer_y)
ax2.set_title("Beijing, China", fontsize=12)
ctx.add_basemap(ax2, source=ctx.providers.CartoDB.Positron, attribution=False)
ax2.tick_params(left=False, bottom=False, labelleft=False, labelbottom=False)
for spine in ax2.spines.values():
    spine.set_visible(True)
    spine.set_linewidth(0.8)
    spine.set_color('black')
ax2.text(0.008, 0.01, 'B', transform=ax2.transAxes,
         fontsize=12, fontweight='bold', va='bottom', ha='left',
         bbox=dict(facecolor='white', edgecolor='black', boxstyle='square,pad=0.2'))

ax2.text(xmid_bj, ymid_bj - max_height * 0.57, f"{max_width_km:.1f} km", ha='center', va='top', fontsize=10)
ax2.text(xmid_bj + max_width * 0.58, ymid_bj, f"{max_height_km:.1f} km", ha='center', va='center', rotation=90, fontsize=10)

plt.savefig("D:/output_final/plots/maps/casestudy/CaseStudyMapsBoundaryForClipping_globe.svg", format="svg", dpi=300)
plt.savefig("D:/output_final/plots/maps/casestudy/CaseStudyMapsBoundaryForClipping_globe.pdf", format="pdf", dpi=300)

plt.show()

