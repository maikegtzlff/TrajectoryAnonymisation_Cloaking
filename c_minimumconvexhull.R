#https://cran.r-project.org/web/packages/adehabitatHR/vignettes/adehabitatHR.pdf
setwd("D:/DataProcessing/CloakingTrajectories/substeps_exported/output/UberNear/displacement/mcp")
c_dist_stp_r10 <- read.csv("c_dist_stp_r10.csv", header = TRUE)
head(c_dist_stp_r10)

# drop clusters with less than 4 different stop geometries - otherwise mcp will not work
# https://www.youtube.com/watch?v=dsPsRPZiOC0
# create a cluster id list for clusters with at least 5 observations
# At least 5 relocations are required to fit an home range
library(tidyverse)
library(magrittr) # for function "extract2"
clstrlst <- c_dist_stp_r10 %>% group_by(cluster_id) %>% summarize(n=n()) %>% arrange(n) %>% filter(n>=5) %>% dplyr::select(cluster_id) %>% extract2(1) %>% as.character()
# filter the clusters df to include only those over 4 observations
c_dist_stp_r10_5 <- c_dist_stp_r10 %>% filter(cluster_id %in% clstrlst) %>% droplevels()
#clstr


# convert xy data into spatial
library(sp)
spdf <- SpatialPointsDataFrame(coordinates(cbind(c_dist_stp_r10_5$lng_2193, c_dist_stp_r10_5$lat_2193)),
                               data = c_dist_stp_r10_5, proj4string = CRS("+init=EPSG:2193"))
library(adehabitatHR)
spdf_95mcp <- mcp(spdf[,11], percent=95,  unin = "m", unout = "m2")
# 6 warning messages: In Polygon(as.matrix(xy.bord)) : less than 4 coordinates in polygon

library(sf)
sfdf_95mcp = st_as_sf(spdf_95mcp)
#head(sfdf_95mcp) # df now has a geometry columns
st_crs(sfdf_95mcp) = 2193
#summary(sfdf_95mcp)
#st_geometry(sfdf_95mcp)

# export MCP
st_write(sfdf_95mcp, "sfdf_95mcp.gpkg", driver='GPKG')
