#%% load libraries and data
library(adehabitatHR)
library(sp)
library(arrow)
library(dplyr)

setwd("E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/")



#%% function to get mcp
get_mcp_t <- function(path_to_folder, mcp_per=95, areaunit="km2") {
  
  # empty list to store mcps
  mcp_list = list()
  
  # read data
  file_list <- list.files(path_to_folder, pattern = "*.csv", full.names = TRUE)
  # for each file aka user
  for (file in file_list) {
    # Read the CSV file
    t <- read.csv(file, header = TRUE)
    print(unique(t$uid))
  
    #create SpatialPointDataset
    # define the coordinates
    coordinates(t) <- ~ lng + lat
    # set the crs
    proj4string(t) <- CRS("+proj=longlat +datum=WGS84")
    # transform to 2193
    t_2193 <- spTransform(t, CRS("EPSG:2193"))
    
    #remove NZL column so that uid is next to coordinates as id
    t_2193$nzl <- NULL 
  
    # SPLIT DF BY CLOAKING METHOD
    cloaking_parameters <- unique(t_2193$cloaking_method)
    # for each cloaking method (for each user)
    for (cp in cloaking_parameters) {
      #subset df
      subset_df <- t_2193[t_2193$cloaking_method == cp, ]
      print(paste("processing cloaking method:", cp))
    
      # get MCP
      #[,1] is the coordinates column
      mcp_95_km2 <- mcp(subset_df[,1], percent = mcp_per, unin = "m", unout = areaunit)
      mcp_95_km2_df <- as.data.frame(mcp_95_km2)
      
      # add cloaking method to df
      mcp_95_km2_df$mcp_per <- mcp_per
      mcp_95_km2_df$cloaking_method <- cp
      mcp_95_km2_df$user_id <- unique(t$uid)
      
      # unique key to store results: uid plus cloaking method
      u_cp <- paste(unique(t$uid), cp, sep = "_")
      # append mcp to list
      mcp_list[[u_cp]] <- mcp_95_km2_df
    }
  }
  
  # concat list
  mcp_df <- do.call(rbind, mcp_list)
  # reset index
  mcp_df <- mcp_df[ , drop = FALSE]
  row.names(mcp_df) <- NULL
  
  return(mcp_df)  
}

#%%


#%% mcp for range(100,150)
mcp_95_u_km2_r100150 <- get_mcp_t("after10r/range100150/CloakedTrajectories_cr100150_r10/")
write_parquet(mcp_95_u_km2_r100150, "mcp_metric/mcp_95_u_km2_r100150.parquet")


#%% mcp for range(200,300)
mcp_95_u_km2_r200300 <- get_mcp_t("after50r/CloakedTrajectories_50r_range200300/")
write_parquet(mcp_95_u_km2_r200300, "mcp_metric/mcp_95_u_km2_r200300.parquet")


#%% mcp for range(400,500)
mcp_95_u_km2_r400500<- get_mcp_t("after10r/range400500/cloaked_traj/r10_cloaked_t_2024-09-20-11-22-08/")
write_parquet(mcp_95_u_km2_r400500, "mcp_metric/mcp_95_u_km2_r400500.parquet")

