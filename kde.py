#%%
import seaborn as sns

#%%
random_sigloc_4326 = random_sigloc.to_crs(4326)
random_sigloc_4326['x_4326'] = random_sigloc_4326['geometry'].apply(lambda point: point.x)
random_sigloc_4326['y_4326'] = random_sigloc_4326['geometry'].apply(lambda point: point.y)


# Create the KDE plot and capture the axes object
ax = sns.kdeplot(
    data=random_sigloc_4326, x="x_4326", y="y_4326", levels=[0.95]
)

# Access the contour collection from the plot
contours = ax.collections[0]

# List to store extracted polygons
polygons = []

# Extract paths (polygons) for each contour level
for path in contours.get_paths():
    # Convert each contour's vertices into a shapely Polygon
    polygon = Polygon(path.vertices)
    
    # Check if the polygon is valid (it can be useful for cleaning up any invalid geometries)
    if polygon.is_valid:
        polygons.append(polygon)

# Create a GeoDataFrame from the polygons list
gdf = gpd.GeoDataFrame(geometry=polygons)

# Optionally set a coordinate reference system (CRS), e.g., EPSG:4326 for lat/lon
gdf.set_crs("EPSG:4326", allow_override=True, inplace=True)

# Show the GeoDataFrame
print(gdf)

m = gdf.explore(tiles='CartoDB Positron')
random_sigloc_4326.explore(m=m, color='red') # all points in KDE when KDE is set to 0.05
m
#%% add geometry of KDE to gdf
random_sigloc_4326['geometry_KDE'] = gdf['geometry'].unique()[0]
random_sigloc_4326.head()