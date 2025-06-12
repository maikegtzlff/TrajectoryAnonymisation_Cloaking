# https://r-graph-gallery.com/265-grouped-boxplot-with-ggplot2.html
# https://rpubs.com/ecomattp/1137343

rm(list = ls()) # clearing global environment

#install.packages("ggpubr")
#install.packages("rlang")
#remove.packages("cli")
#install.packages("cli")
#packageVersion("cli") # 3.6.1 is the minimum required for ggpubr - 3.6.1 installed on mac, 3.6.2 on windows
# 3.6.2 on windows needed for stat_compare_means function to work

library(dplyr)
library(ggplot2)
library(arrow)
library(cli)
library(rlang)
library(ggpubr)

cloaked_metrics <- read_parquet('D:/output_final/cloaking_metrics/combined/threeSamples_cloaking_metrics.parquet')
cloaked_metrics %>%
  group_by(cloaking_method_sample) %>%
  summarise(unique_count = n_distinct(uid)) # 93 for Geolife, 99 for UberMedia, 90 for Beijing
print(cloaked_metrics)

# new column for fill
unique(cloaked_metrics$cloaking_method_sample)
cloaked_metrics$sample <- sub(".*_", "", cloaked_metrics$cloaking_method_sample)
cloaked_metrics$sample <- gsub("full", "Geolife", cloaked_metrics$sample)
cloaked_metrics$sample <- gsub("UberMedia", "Auckland", cloaked_metrics$sample)
cloaked_metrics$sample[cloaked_metrics$sample == 'all'] <- 'GeolifeAll'
unique(cloaked_metrics$sample)

cloaked_metrics$siglvl_sample <- paste(cloaked_metrics$siglvl, cloaked_metrics$sample, sep = "_")
unique(cloaked_metrics$siglvl_sample)

# grouped boxplot
unique(cloaked_metrics$og_cloaking_range)

# factor to outline order of boxplots
cloaked_metrics$siglvl_sample_factor <- factor(cloaked_metrics$siglvl_sample, levels = c('2_Auckland', '2_Beijing', '2_GeolifeAll',
                                                                                               '5_Auckland', '5_Beijing', '5_GeolifeAll',
                                                                                               '10_Auckland', '10_Beijing', '10_GeolifeAll'))  



### comparing UberMedia to Geolife 
### normal distribution? ### 
# Kolmogorov-Smirnov test / not suitable because of duplicate values
# shapiro.test / not suitable because sample size must be between 3 and 5000

## function to test whether metric is normally distributed or not
library(nortest)

cramer_von_mises_test <- function(df, column_name) {
  # Ensure the column is numeric
  df[[column_name]] <- as.numeric(df[[column_name]])
  
  # Perform normality check using Cramer-von Mises test
  normality_check <- df %>%
    group_by(cloaking_method_sample) %>%
    summarise(
      n = n(),  # Count the number of observations in each group
      cramer_von_mises = list(cvm.test(df[[column_name]])),  # Cramer-von Mises test
      .groups = 'drop'  # Drop grouping structure after summarising
    ) %>%
    mutate(
      cramer_p_value = sapply(cramer_von_mises, function(x) x$p.value),  # Extract p-values for Cramer-von Mises
      cramer_result = ifelse(cramer_p_value < 0.05, "Not Normal", "Normal")  # Cramer-von Mises result
    )
  
  # Return the result
  return(normality_check)
}

colnames(cloaked_metrics)

result_duration_jsd <- cramer_von_mises_test(cloaked_metrics, 'duration_jsd')
result_LocNum_jsd <- cramer_von_mises_test(cloaked_metrics, 'LocNum_jsd')
result_irank_jsd <- cramer_von_mises_test(cloaked_metrics, 'irank_jsd')
result_u_dist_km_chng_per <- cramer_von_mises_test(cloaked_metrics, 'u_dist_km_chng_per')
result_rog_km_raw_chng_per <- cramer_von_mises_test(cloaked_metrics, 'rog_km_raw_chng_per')
result_u_mcp_area_m2_chng_per <- cramer_von_mises_test(cloaked_metrics, 'u_mcp_area_m2_chng_per')
resultuid_n_point_id_chng_per <- cramer_von_mises_test(cloaked_metrics, 'uid_n_point_id_chng_per')

unique(result_duration_jsd$cramer_result) # not normal
unique(result_LocNum_jsd$cramer_result) # not normal
unique(result_irank_jsd$cramer_result) # not normal
unique(result_u_dist_km_chng_per$cramer_result) # not normal
unique(result_rog_km_raw_chng_per$cramer_result) # not normal
unique(result_u_mcp_area_m2_chng_per$cramer_result) # not normal
unique(resultuid_n_point_id_chng_per$cramer_result) # not normal
# no metric, no matter the parameter settings, has a normal distribution


unique(cloaked_metrics$cloaking_method_sample)
my_comparisons = list(# 100 to 150m cloaking range
                      # 10 significant locations
                      c("range(100, 151)_sigloc_10_UberMedia" , "range(100, 151)_sigloc_10_Geolife_Beijing"),
                      c("range(100, 151)_sigloc_10_Geolife_Beijing" , "range(100, 151)_sigloc_10_Geolife_all"),
                      c("range(100, 151)_sigloc_10_UberMedia" , "range(100, 151)_sigloc_10_Geolife_all"),
                      # 5 signficant locations
                      c("range(100, 151)_sigloc_5_UberMedia" , "range(100, 151)_sigloc_5_Geolife_Beijing"),
                      c("range(100, 151)_sigloc_5_Geolife_Beijing" , "range(100, 151)_sigloc_5_Geolife_all"),
                      c("range(100, 151)_sigloc_5_UberMedia" , "range(100, 151)_sigloc_5_Geolife_all"),
                      # 2 signficant locations
                      c("range(100, 151)_sigloc_2_UberMedia" , "range(100, 151)_sigloc_2_Geolife_Beijing"),
                      c("range(100, 151)_sigloc_2_Geolife_Beijing" , "range(100, 151)_sigloc_2_Geolife_all"),
                      c("range(100, 151)_sigloc_2_UberMedia" , "range(100, 151)_sigloc_2_Geolife_all"),
                      
                      # 200 to 300m cloaking range
                      # 10 significant locations
                      c("range(200, 301)_sigloc_10_UberMedia" , "range(200, 301)_sigloc_10_Geolife_Beijing"),
                      c("range(200, 301)_sigloc_10_Geolife_Beijing" , "range(200, 301)_sigloc_10_Geolife_all"),
                      c("range(200, 301)_sigloc_10_UberMedia" , "range(200, 301)_sigloc_10_Geolife_all"),
                      # 5 signficant locations
                      c("range(200, 301)_sigloc_5_UberMedia" , "range(200, 301)_sigloc_5_Geolife_Beijing"),
                      c("range(200, 301)_sigloc_5_Geolife_Beijing" , "range(200, 301)_sigloc_5_Geolife_all"),
                      c("range(200, 301)_sigloc_5_UberMedia" , "range(200, 301)_sigloc_5_Geolife_all"),
                      # 2 signficant locations
                      c("range(200, 301)_sigloc_2_UberMedia" , "range(200, 301)_sigloc_2_Geolife_Beijing"),
                      c("range(200, 301)_sigloc_2_Geolife_Beijing" , "range(200, 301)_sigloc_2_Geolife_all"),
                      c("range(200, 301)_sigloc_2_UberMedia" , "range(200, 301)_sigloc_2_Geolife_all"),
                      
                      # 400 to 500m cloaking range
                      # 10 significant locations
                      c("range(400, 501)_sigloc_10_UberMedia" , "range(400, 501)_sigloc_10_Geolife_Beijing"),
                      c("range(400, 501)_sigloc_10_Geolife_Beijing" , "range(400, 501)_sigloc_10_Geolife_all"),
                      c("range(400, 501)_sigloc_10_UberMedia" , "range(400, 501)_sigloc_10_Geolife_all"),
                      # 5 signficant locations
                      c("range(400, 501)_sigloc_5_UberMedia" , "range(400, 501)_sigloc_5_Geolife_Beijing"),
                      c("range(400, 501)_sigloc_5_Geolife_Beijing" , "range(400, 501)_sigloc_5_Geolife_all"),
                      c("range(400, 501)_sigloc_5_UberMedia" , "range(400, 501)_sigloc_5_Geolife_all"),
                      # 2 signficant locations
                      c("range(400, 501)_sigloc_2_UberMedia" , "range(400, 501)_sigloc_2_Geolife_Beijing"),
                      c("range(400, 501)_sigloc_2_Geolife_Beijing" , "range(400, 501)_sigloc_2_Geolife_all"),
                      c("range(400, 501)_sigloc_2_UberMedia" , "range(400, 501)_sigloc_2_Geolife_all")
                    )



cloaked_metrics$siglvl_sample_factor <- factor(cloaked_metrics$siglvl_sample, levels = c('2_Auckland', '2_Beijing', '2_GeolifeAll',
                                                                                               '5_Auckland', '5_Beijing', '5_GeolifeAll',
                                                                                               '10_Auckland', '10_Beijing', '10_GeolifeAll')) 
unique(cloaked_metrics$siglvl_sample)


# final boxplot code
create_cloaking_plot <- function(df, metric_col, ymetriclabel, my_comparisons) {
  # factor levels
  levels_order <- c("range(100, 151)_sigloc_2_UberMedia", "range(100, 151)_sigloc_2_Geolife_Beijing", "range(100, 151)_sigloc_2_Geolife_all",
                    "range(100, 151)_sigloc_5_UberMedia", "range(100, 151)_sigloc_5_Geolife_Beijing", "range(100, 151)_sigloc_5_Geolife_all",
                    "range(100, 151)_sigloc_10_UberMedia", "range(100, 151)_sigloc_10_Geolife_Beijing", "range(100, 151)_sigloc_10_Geolife_all", 
                    
                    "range(200, 301)_sigloc_2_UberMedia", "range(200, 301)_sigloc_2_Geolife_Beijing", "range(200, 301)_sigloc_2_Geolife_all",
                    "range(200, 301)_sigloc_5_UberMedia", "range(200, 301)_sigloc_5_Geolife_Beijing", "range(200, 301)_sigloc_5_Geolife_all",
                    "range(200, 301)_sigloc_10_UberMedia", "range(200, 301)_sigloc_10_Geolife_Beijing", "range(200, 301)_sigloc_10_Geolife_all", 
                    
                    "range(400, 501)_sigloc_2_UberMedia", "range(400, 501)_sigloc_2_Geolife_Beijing", "range(400, 501)_sigloc_2_Geolife_all",
                    "range(400, 501)_sigloc_5_UberMedia", "range(400, 501)_sigloc_5_Geolife_Beijing", "range(400, 501)_sigloc_5_Geolife_all",
                    "range(400, 501)_sigloc_10_UberMedia", "range(400, 501)_sigloc_10_Geolife_Beijing", "range(400, 501)_sigloc_10_Geolife_all")
  
  # get positions of "200 to 300 m" for vertical line
  pos_200_to_300 <- which(levels_order == "range(200, 301)_sigloc_2_UberMedia" | 
                            levels_order == "range(200, 301)_sigloc_2_Geolife_Beijing" | 
                            levels_order == "range(200, 301)_sigloc_2_Geolife_all" |
                            
                            levels_order == "range(200, 301)_sigloc_5_UberMedia" |
                            levels_order == "range(200, 301)_sigloc_5_Geolife_Beijing" | 
                            levels_order == "range(200, 301)_sigloc_5_Geolife_all" |
                            
                            levels_order == "range(200, 301)_sigloc_10_UberMedia" |
                            levels_order == "range(200, 301)_sigloc_10_Geolife_Beijing" | 
                            levels_order == "range(200, 301)_sigloc_10_Geolife_all")
  
  # boxplot
  ggplot(data = df, aes(x = factor(cloaking_method_sample, levels = levels_order),
                        y = .data[[metric_col]], fill = siglvl_sample_factor)) +
    geom_boxplot() +
    scale_fill_manual(values = c("10_Beijing" = "#01665e", "10_Auckland" = "#8c510a", "10_GeolifeAll" = "#762a83", 
                                 "5_Beijing" = "#5ab4ac", "5_Auckland" = "#d8b365", "5_GeolifeAll" = "#af8dc3",
                                 "2_Beijing" = "#c7eae5", "2_Auckland" = "#f6e8c3", "2_GeolifeAll" = "#e7d4e8"),
                      labels = c("10_GeolifeAll" = "Geolife, 10 sig loc", "10_Auckland" = "Auckland, 10 sig loc", "10_Beijing" = "Beijing, 10 sig loc",
                                 "5_GeolifeAll" = "Geolife, 5 sig loc", "5_Auckland" = "Auckland, 5 sig loc", "5_Beijing" = "Beijing, 5 sig loc",
                                 "2_GeolifeAll" = "Geolife, 2 sig loc", "2_Auckland" = "Auckland, 2 sig loc", "2_Beijing" = "Beijing, 2 sig loc")) +
    theme_classic() +
    theme(axis.text.x = element_text(angle = 45, hjust = 1)) +
    labs(x = "Cloaking distance (random)", y = ymetriclabel, fill = "Significance level \nand data sample") +
    stat_compare_means(comparisons = my_comparisons, method = "wilcox.test", label = "p.signif") +
    annotate("text", x = 1, y = 0, label = "Mann-Whitney significance level: * p < 0.05, ** p < 0.01, *** p < 0.001, **** p < 0.0001", size = 3, hjust = 0) +
    # reordering levels of cloaking_method_sample and adding custom labels
    scale_x_discrete(labels = c("range(100, 151)_sigloc_2_UberMedia" = "", 
                                "range(100, 151)_sigloc_2_Geolife_Beijing" = "",
                                "range(100, 151)_sigloc_2_Geolife_all" = "",
                                "range(100, 151)_sigloc_5_UberMedia" = "", 
                                "range(100, 151)_sigloc_5_Geolife_Beijing" = "100 to 150 m",
                                "range(100, 151)_sigloc_5_Geolife_all" = "",
                                "range(100, 151)_sigloc_10_UberMedia" = "",
                                "range(100, 151)_sigloc_10_Geolife_Beijing" = "",
                                "range(100, 151)_sigloc_10_Geolife_all" = "",
                                
                                "range(200, 301)_sigloc_2_UberMedia" = "", 
                                "range(200, 301)_sigloc_2_Geolife_Beijing" = "",
                                "range(200, 301)_sigloc_2_Geolife_all" = "",
                                "range(200, 301)_sigloc_5_UberMedia" = "", 
                                "range(200, 301)_sigloc_5_Geolife_Beijing" = "200 to 300 m",
                                "range(200, 301)_sigloc_5_Geolife_all" = "",
                                "range(200, 301)_sigloc_10_UberMedia" = "", 
                                "range(200, 301)_sigloc_10_Geolife_Beijing" = "", 
                                "range(200, 301)_sigloc_10_Geolife_all" = "", 
                                
                                "range(400, 501)_sigloc_2_UberMedia" = "",
                                "range(400, 501)_sigloc_2_Geolife_Beijing" = "",
                                "range(400, 501)_sigloc_2_Geolife_all" = "",
                                "range(400, 501)_sigloc_5_UberMedia" = "",
                                "range(400, 501)_sigloc_5_Geolife_Beijing" = "400 to 500 m",
                                "range(400, 501)_sigloc_5_Geolife_all" = "",
                                "range(400, 501)_sigloc_10_UberMedia" = "",
                                "range(400, 501)_sigloc_10_Geolife_Beijing" = "",
                                "range(400, 501)_sigloc_10_Geolife_all" = "")) +
    # adding median to plot
    stat_summary(fun = median, geom = "text", aes(label = round(..y.., 2)), 
                 position = position_dodge(width = 0.75), vjust = -0.5, size = 3.5) +
    # add vertical lines before and after "200 to 300 m"
    geom_vline(xintercept = pos_200_to_300[1] - 0.5, linetype = "dashed", color = "black", size = 0.8) +  # Line before 200 to 300 m
    geom_vline(xintercept = pos_200_to_300[length(pos_200_to_300)] + 0.5, linetype = "dashed", color = "black", size = 0.8)    # Line after 200 to 300 m
}


create_cloaking_plot_basic <- function(df, metric_col, ymetriclabel, my_comparisons) {
  # factor levels
  levels_order <- c("range(100, 151)_sigloc_2_UberMedia", "range(100, 151)_sigloc_2_Geolife_Beijing", "range(100, 151)_sigloc_2_Geolife_all",
                    "range(100, 151)_sigloc_5_UberMedia", "range(100, 151)_sigloc_5_Geolife_Beijing", "range(100, 151)_sigloc_5_Geolife_all",
                    "range(100, 151)_sigloc_10_UberMedia", "range(100, 151)_sigloc_10_Geolife_Beijing", "range(100, 151)_sigloc_10_Geolife_all", 
                    
                    "range(200, 301)_sigloc_2_UberMedia", "range(200, 301)_sigloc_2_Geolife_Beijing", "range(200, 301)_sigloc_2_Geolife_all",
                    "range(200, 301)_sigloc_5_UberMedia", "range(200, 301)_sigloc_5_Geolife_Beijing", "range(200, 301)_sigloc_5_Geolife_all",
                    "range(200, 301)_sigloc_10_UberMedia", "range(200, 301)_sigloc_10_Geolife_Beijing", "range(200, 301)_sigloc_10_Geolife_all", 
                    
                    "range(400, 501)_sigloc_2_UberMedia", "range(400, 501)_sigloc_2_Geolife_Beijing", "range(400, 501)_sigloc_2_Geolife_all",
                    "range(400, 501)_sigloc_5_UberMedia", "range(400, 501)_sigloc_5_Geolife_Beijing", "range(400, 501)_sigloc_5_Geolife_all",
                    "range(400, 501)_sigloc_10_UberMedia", "range(400, 501)_sigloc_10_Geolife_Beijing", "range(400, 501)_sigloc_10_Geolife_all")
  
  # get positions of "200 to 300 m" for vertical line
  pos_200_to_300 <- which(levels_order == "range(200, 301)_sigloc_2_UberMedia" | 
                            levels_order == "range(200, 301)_sigloc_2_Geolife_Beijing" | 
                            levels_order == "range(200, 301)_sigloc_2_Geolife_all" |
                            
                            levels_order == "range(200, 301)_sigloc_5_UberMedia" |
                            levels_order == "range(200, 301)_sigloc_5_Geolife_Beijing" | 
                            levels_order == "range(200, 301)_sigloc_5_Geolife_all" |
                            
                            levels_order == "range(200, 301)_sigloc_10_UberMedia" |
                            levels_order == "range(200, 301)_sigloc_10_Geolife_Beijing" | 
                            levels_order == "range(200, 301)_sigloc_10_Geolife_all")
  
  # boxplot
  ggplot(data = df, aes(x = factor(cloaking_method_sample, levels = levels_order),
                        y = .data[[metric_col]], fill = siglvl_sample_factor)) +
    geom_boxplot() +
    scale_fill_manual(values = c("10_Beijing" = "#01665e", "10_Auckland" = "#8c510a", "10_GeolifeAll" = "#762a83", 
                                 "5_Beijing" = "#5ab4ac", "5_Auckland" = "#d8b365", "5_GeolifeAll" = "#af8dc3",
                                 "2_Beijing" = "#c7eae5", "2_Auckland" = "#f6e8c3", "2_GeolifeAll" = "#e7d4e8"),
                      labels = c("10_GeolifeAll" = "Geolife, 10 sig loc", "10_Auckland" = "Auckland, 10 sig loc", "10_Beijing" = "Beijing, 10 sig loc",
                                 "5_GeolifeAll" = "Geolife, 5 sig loc", "5_Auckland" = "Auckland, 5 sig loc", "5_Beijing" = "Beijing, 5 sig loc",
                                 "2_GeolifeAll" = "Geolife, 2 sig loc", "2_Auckland" = "Auckland, 2 sig loc", "2_Beijing" = "Beijing, 2 sig loc")) +
    theme_classic() +
    theme(axis.text.x = element_text(angle = 45, hjust = 1)) +
    labs(x = "Cloaking distance (random)", y = ymetriclabel, fill = "Significance level \nand data sample") +
    #stat_compare_means(comparisons = my_comparisons, method = "wilcox.test", label = "p.signif") +
    #annotate("text", x = 1, y = 0, label = "Mann-Whitney significance level: * p < 0.05, ** p < 0.01, *** p < 0.001, **** p < 0.0001", size = 3, hjust = 0) +
    annotate("text", x = 1, y = 0, label = "Mann-Whitney significance level p < 0.0001 between data samples with the same cloaking parameters", size = 3, hjust = 0) +
    
    # reordering levels of cloaking_method_sample and adding custom labels
    scale_x_discrete(labels = c("range(100, 151)_sigloc_2_UberMedia" = "", 
                                "range(100, 151)_sigloc_2_Geolife_Beijing" = "",
                                "range(100, 151)_sigloc_2_Geolife_all" = "",
                                "range(100, 151)_sigloc_5_UberMedia" = "", 
                                "range(100, 151)_sigloc_5_Geolife_Beijing" = "100 to 150 m",
                                "range(100, 151)_sigloc_5_Geolife_all" = "",
                                "range(100, 151)_sigloc_10_UberMedia" = "",
                                "range(100, 151)_sigloc_10_Geolife_Beijing" = "",
                                "range(100, 151)_sigloc_10_Geolife_all" = "",
                                
                                "range(200, 301)_sigloc_2_UberMedia" = "", 
                                "range(200, 301)_sigloc_2_Geolife_Beijing" = "",
                                "range(200, 301)_sigloc_2_Geolife_all" = "",
                                "range(200, 301)_sigloc_5_UberMedia" = "", 
                                "range(200, 301)_sigloc_5_Geolife_Beijing" = "200 to 300 m",
                                "range(200, 301)_sigloc_5_Geolife_all" = "",
                                "range(200, 301)_sigloc_10_UberMedia" = "", 
                                "range(200, 301)_sigloc_10_Geolife_Beijing" = "", 
                                "range(200, 301)_sigloc_10_Geolife_all" = "", 
                                
                                "range(400, 501)_sigloc_2_UberMedia" = "",
                                "range(400, 501)_sigloc_2_Geolife_Beijing" = "",
                                "range(400, 501)_sigloc_2_Geolife_all" = "",
                                "range(400, 501)_sigloc_5_UberMedia" = "",
                                "range(400, 501)_sigloc_5_Geolife_Beijing" = "400 to 500 m",
                                "range(400, 501)_sigloc_5_Geolife_all" = "",
                                "range(400, 501)_sigloc_10_UberMedia" = "",
                                "range(400, 501)_sigloc_10_Geolife_Beijing" = "",
                                "range(400, 501)_sigloc_10_Geolife_all" = "")) +
    # adding median to plot
    stat_summary(fun = median, geom = "text", aes(label = round(..y.., 2)), 
                 position = position_dodge(width = 0.75), vjust = -0.5, size = 3.5) +
    # add vertical lines before and after "200 to 300 m"
    geom_vline(xintercept = pos_200_to_300[1] - 0.5, linetype = "dashed", color = "black", size = 0.8) +  # Line before 200 to 300 m
    geom_vline(xintercept = pos_200_to_300[length(pos_200_to_300)] + 0.5, linetype = "dashed", color = "black", size = 0.8)    # Line after 200 to 300 m
}


create_cloaking_plot_basic_o <- function(df, metric_col, ymetriclabel, my_comparisons, show_outliers = TRUE) {
  # factor levels
  levels_order <- c("range(100, 151)_sigloc_2_UberMedia", "range(100, 151)_sigloc_2_Geolife_Beijing", "range(100, 151)_sigloc_2_Geolife_all",
                    "range(100, 151)_sigloc_5_UberMedia", "range(100, 151)_sigloc_5_Geolife_Beijing", "range(100, 151)_sigloc_5_Geolife_all",
                    "range(100, 151)_sigloc_10_UberMedia", "range(100, 151)_sigloc_10_Geolife_Beijing", "range(100, 151)_sigloc_10_Geolife_all", 
                    
                    "range(200, 301)_sigloc_2_UberMedia", "range(200, 301)_sigloc_2_Geolife_Beijing", "range(200, 301)_sigloc_2_Geolife_all",
                    "range(200, 301)_sigloc_5_UberMedia", "range(200, 301)_sigloc_5_Geolife_Beijing", "range(200, 301)_sigloc_5_Geolife_all",
                    "range(200, 301)_sigloc_10_UberMedia", "range(200, 301)_sigloc_10_Geolife_Beijing", "range(200, 301)_sigloc_10_Geolife_all", 
                    
                    "range(400, 501)_sigloc_2_UberMedia", "range(400, 501)_sigloc_2_Geolife_Beijing", "range(400, 501)_sigloc_2_Geolife_all",
                    "range(400, 501)_sigloc_5_UberMedia", "range(400, 501)_sigloc_5_Geolife_Beijing", "range(400, 501)_sigloc_5_Geolife_all",
                    "range(400, 501)_sigloc_10_UberMedia", "range(400, 501)_sigloc_10_Geolife_Beijing", "range(400, 501)_sigloc_10_Geolife_all")
  
  # get positions of "200 to 300 m" for vertical line
  pos_200_to_300 <- which(levels_order == "range(200, 301)_sigloc_2_UberMedia" | 
                            levels_order == "range(200, 301)_sigloc_2_Geolife_Beijing" | 
                            levels_order == "range(200, 301)_sigloc_2_Geolife_all" |
                            
                            levels_order == "range(200, 301)_sigloc_5_UberMedia" |
                            levels_order == "range(200, 301)_sigloc_5_Geolife_Beijing" | 
                            levels_order == "range(200, 301)_sigloc_5_Geolife_all" |
                            
                            levels_order == "range(200, 301)_sigloc_10_UberMedia" |
                            levels_order == "range(200, 301)_sigloc_10_Geolife_Beijing" | 
                            levels_order == "range(200, 301)_sigloc_10_Geolife_all")
  
  # Calculate y-axis limits to remove excessive space (excluding outliers)
  ylims <- range(df[[metric_col]], na.rm = TRUE)
  if (!show_outliers) {
    p <- ggplot(data = df, aes(x = factor(cloaking_method_sample),
                                            y = .data[[metric_col]], fill = siglvl_sample_factor)) +
      geom_boxplot() 
    
    boxplot_stats <- ggplot_build(p)$data[[1]]
    print(max(boxplot_stats$ymin))
    print(max(boxplot_stats$ymax))
    # set limits to exclude outliers, i.e., include whiskers only plus a buffer
    ylims <- c(max(boxplot_stats$ymin)-20, max(boxplot_stats$ymax)+10)

  }
  
  # Boxplot
  ggplot(data = df, aes(x = factor(cloaking_method_sample, levels = levels_order),
                        y = .data[[metric_col]], fill = siglvl_sample_factor)) +
    geom_boxplot(outlier.shape = ifelse(show_outliers, 16, NA)) +
    scale_fill_manual(values = c("10_Beijing" = "#01665e", "10_Auckland" = "#8c510a", "10_GeolifeAll" = "#762a83", 
                                 "5_Beijing" = "#5ab4ac", "5_Auckland" = "#d8b365", "5_GeolifeAll" = "#af8dc3",
                                 "2_Beijing" = "#c7eae5", "2_Auckland" = "#f6e8c3", "2_GeolifeAll" = "#e7d4e8"),
                      labels = c("10_GeolifeAll" = "Geolife, 10 sig loc", "10_Auckland" = "Auckland, 10 sig loc", "10_Beijing" = "Beijing, 10 sig loc",
                                 "5_GeolifeAll" = "Geolife, 5 sig loc", "5_Auckland" = "Auckland, 5 sig loc", "5_Beijing" = "Beijing, 5 sig loc",
                                 "2_GeolifeAll" = "Geolife, 2 sig loc", "2_Auckland" = "Auckland, 2 sig loc", "2_Beijing" = "Beijing, 2 sig loc")) +
    theme_classic() +
    theme(axis.text.x = element_text(angle = 45, hjust = 1)) +
    labs(x = "Cloaking distance (random)", y = ymetriclabel, fill = "Significance level \nand data sample") +
    annotate("text", x = 1, y = -10, label = "Mann-Whitney significance level p < 0.0001 between data samples with the same cloaking parameters", size = 3, hjust = 0) +
    scale_x_discrete(labels = c("range(100, 151)_sigloc_2_UberMedia" = "", 
                                "range(100, 151)_sigloc_2_Geolife_Beijing" = "",
                                "range(100, 151)_sigloc_2_Geolife_all" = "",
                                "range(100, 151)_sigloc_5_UberMedia" = "", 
                                "range(100, 151)_sigloc_5_Geolife_Beijing" = "100 to 150 m",
                                "range(100, 151)_sigloc_5_Geolife_all" = "",
                                "range(100, 151)_sigloc_10_UberMedia" = "",
                                "range(100, 151)_sigloc_10_Geolife_Beijing" = "",
                                "range(100, 151)_sigloc_10_Geolife_all" = "",
                                
                                "range(200, 301)_sigloc_2_UberMedia" = "", 
                                "range(200, 301)_sigloc_2_Geolife_Beijing" = "",
                                "range(200, 301)_sigloc_2_Geolife_all" = "",
                                "range(200, 301)_sigloc_5_UberMedia" = "", 
                                "range(200, 301)_sigloc_5_Geolife_Beijing" = "200 to 300 m",
                                "range(200, 301)_sigloc_5_Geolife_all" = "",
                                "range(200, 301)_sigloc_10_UberMedia" = "", 
                                "range(200, 301)_sigloc_10_Geolife_Beijing" = "", 
                                "range(200, 301)_sigloc_10_Geolife_all" = "", 
                                
                                "range(400, 501)_sigloc_2_UberMedia" = "",
                                "range(400, 501)_sigloc_2_Geolife_Beijing" = "",
                                "range(400, 501)_sigloc_2_Geolife_all" = "",
                                "range(400, 501)_sigloc_5_UberMedia" = "",
                                "range(400, 501)_sigloc_5_Geolife_Beijing" = "400 to 500 m",
                                "range(400, 501)_sigloc_5_Geolife_all" = "",
                                "range(400, 501)_sigloc_10_UberMedia" = "",
                                "range(400, 501)_sigloc_10_Geolife_Beijing" = "",
                                "range(400, 501)_sigloc_10_Geolife_all" = "")) +
    stat_summary(fun = median, geom = "text", aes(label = round(..y.., 2)), 
                 position = position_dodge(width = 0.75), vjust = 0.5, hjust = 0.5, size = 3.5, angle = 90, color = "red", fontface="bold") +  # Set median text color to white
    geom_vline(xintercept = pos_200_to_300[1] - 0.5, linetype = "dashed", color = "black", size = 0.8) +  # Line before 200 to 300 m
    geom_vline(xintercept = pos_200_to_300[length(pos_200_to_300)] + 0.5, linetype = "dashed", color = "black", size = 0.8) +    # Line after 200 to 300 m
    coord_cartesian(ylim = ylims)  # zoom in to whiskers
}



# getting boxplot for each metric
colnames(cloaked_metrics)
# function only changes label of y axis - can't fix function
setwd("//tsclient/R/AdvancedCloaking/output/final/plots/")

p <- create_cloaking_plot(df=cloaked_metrics, metric_col='duration_jsd', ymetriclabel='JSD of duration', my_comparisons=my_comparisons)
p
ggsave("boxplots/sigBetweenSamples/bxplt_JSD_duration_sig.png", plot = p, width = 13.33, height = 7.5, dpi = 300)
p <- create_cloaking_plot_basic(df=cloaked_metrics, metric_col='duration_jsd', ymetriclabel='JSD of duration', my_comparisons=my_comparisons)
p
ggsave("boxplots/sigBetweenSamples/bxplt_JSD_duration.png", plot = p, width = 13.33, height = 7.5, dpi = 300)

p <- create_cloaking_plot(df=cloaked_metrics, metric_col='LocNum_jsd', ymetriclabel='JSD of LocNum', my_comparisons=my_comparisons)
p
ggsave("boxplots/sigBetweenSamples/bxplt_JSD_LocNum_sig.png", plot = p, width = 13.33, height = 7.5, dpi = 300)
p <- create_cloaking_plot_basic(df=cloaked_metrics, metric_col='LocNum_jsd', ymetriclabel='JSD of LocNum', my_comparisons=my_comparisons)
p
ggsave("boxplots/sigBetweenSamples/bxplt_JSD_LocNum.png", plot = p, width = 13.33, height = 7.5, dpi = 300)

p <- create_cloaking_plot(df=cloaked_metrics, metric_col='irank_jsd', ymetriclabel='JSD of i-rank', my_comparisons=my_comparisons)
p
ggsave("boxplots/sigBetweenSamples/bxplt_JSD_irank_sig.png", plot = p, width = 13.33, height = 7.5, dpi = 300)

#cloaked_metrics$u_dist_km_chng_per <- cloaked_metrics$u_dist_km_chng_per * -1
p <- create_cloaking_plot(df=cloaked_metrics, metric_col='u_dist_km_chng_per', ymetriclabel='Decrease in distance recorded (%)', my_comparisons=my_comparisons)
p
ggsave("boxplots/sigBetweenSamples/bxplt_u_dist_km_chng_per_sig.png", plot = p, width = 13.33, height = 7.5, dpi = 300)
p <- create_cloaking_plot_basic(df=cloaked_metrics, metric_col='u_dist_km_chng_per', ymetriclabel='Decrease in distance recorded (%)', my_comparisons=my_comparisons)
p
ggsave("boxplots/sigBetweenSamples/bxplt_u_dist_km_chng_per.png", plot = p, width = 13.33, height = 7.5, dpi = 300)



#cloaked_metrics$uid_n_point_id_chng_per <- cloaked_metrics$uid_n_point_id_chng_per * -1
p <- create_cloaking_plot(df=cloaked_metrics, metric_col='uid_n_point_id_chng_per', ymetriclabel='Information loss (%)', my_comparisons=my_comparisons)
p
ggsave("boxplots/sigBetweenSamples/bxplt_uid_n_point_id_chng_per_sig.png", plot = p, width = 13.33, height = 7.5, dpi = 300)
p <- create_cloaking_plot_basic(df=cloaked_metrics, metric_col='uid_n_point_id_chng_per', ymetriclabel='Information loss (%)', my_comparisons=my_comparisons)
p
ggsave("boxplots/sigBetweenSamples/bxplt_uid_n_point_id_chng_per.png", plot = p, width = 13.33, height = 7.5, dpi = 300)


# must adjust scale of y axis / remove outliers
p <- create_cloaking_plot_basic_o(df=cloaked_metrics, metric_col='rog_km_raw_chng_per', ymetriclabel='Change in radius of gyration', my_comparisons=my_comparisons, show_outliers=FALSE)
p
ggsave("boxplots/sigBetweenSamples/bxplt_rog_km_raw_chng_per.png", plot = p, width = 13.33, height = 7.5, dpi = 300)

# something wrong with MCP
p <- create_cloaking_plot_basic_o(df=cloaked_metrics, metric_col='u_mcp_area_m2_chng_per', ymetriclabel='Change in size of MCP (%)', my_comparisons=my_comparisons, show_outliers=FALSE)
p
ggsave("boxplots/sigBetweenSamples/bxplt_u_mcp_area_m2_chng_per.png", plot = p, width = 13.33, height = 7.5, dpi = 300)


#### looking at ranges and shifts in median
calculate_percentiles_by_group <- function(df, group_col, metric_col) {
  # Calculate the 25th (q25), median (q50), and 75th (q75) percentiles by group
  result <- df %>%
    group_by(.data[[group_col]]) %>%
    summarise(
      q25 = quantile(.data[[metric_col]], 0.25, na.rm = TRUE),
      median_q50 = quantile(.data[[metric_col]], 0.5, na.rm = TRUE),  # Median
      q75 = quantile(.data[[metric_col]], 0.75, na.rm = TRUE)
    ) %>%
    ungroup()  # Remove the grouping
  
  # Calculate the range (q75 - q25)
  result$range = result$q75 - result$q25
  
  # Return the result
  return(result)
}


colnames(cloaked_metrics)

informationloss_range = calculate_percentiles_by_group(cloaked_metrics, 'cloaking_method_sample' , 'uid_n_point_id_chng_per')
write.csv(informationloss_range, file = 'boxplots/sigBetweenSamples/ranges/informationloss_ranges.csv', row.names = FALSE)

decreaseKM_ranges = calculate_percentiles_by_group(cloaked_metrics, 'cloaking_method_sample' , 'u_dist_km_chng_per')
write.csv(decreaseKM_ranges, file = 'boxplots/sigBetweenSamples/ranges/decreaseDistanceRecorded_ranges.csv', row.names = FALSE)

changeRoG_ranges = calculate_percentiles_by_group(cloaked_metrics, 'cloaking_method_sample' , 'rog_km_raw_chng_per')
write.csv(changeRoG_ranges, file = 'boxplots/sigBetweenSamples/ranges/changeRoG_ranges.csv', row.names = FALSE)

changeMCP_ranges = calculate_percentiles_by_group(cloaked_metrics, 'cloaking_method_sample' , 'u_mcp_area_m2_chng_per')
write.csv(changeMCP_ranges, file = 'boxplots/sigBetweenSamples/ranges/changeMCP_ranges.csv', row.names = FALSE)


DurationJSD_ranges = calculate_percentiles_by_group(cloaked_metrics, 'cloaking_method_sample' , 'duration_jsd')
write.csv(DurationJSD_ranges, file = 'boxplots/sigBetweenSamples/ranges/DurationJSD_ranges.csv', row.names = FALSE)


LocNumJSD_ranges = calculate_percentiles_by_group(cloaked_metrics, 'cloaking_method_sample' , 'LocNum_jsd')
write.csv(LocNumJSD_ranges, file = 'boxplots/sigBetweenSamples/ranges/LocNumJSD_ranges.csv', row.names = FALSE)

irankJSD_ranges = calculate_percentiles_by_group(cloaked_metrics, 'cloaking_method_sample' , 'irank_jsd')
write.csv(irankJSD_ranges, file = 'boxplots/sigBetweenSamples/ranges/irankJSD_ranges.csv', row.names = FALSE)

######################################
# looking at data samples individually
create_cloaking_plot_s <- function(df, metric_col, ymetriclabel, my_comparisons) {
  # factor levels
  levels_order <- c("range(100, 151)_sigloc_2_UberMedia", "range(100, 151)_sigloc_2_Geolife_Beijing", "range(100, 151)_sigloc_2_Geolife_all",
                    "range(100, 151)_sigloc_5_UberMedia", "range(100, 151)_sigloc_5_Geolife_Beijing", "range(100, 151)_sigloc_5_Geolife_all",
                    "range(100, 151)_sigloc_10_UberMedia", "range(100, 151)_sigloc_10_Geolife_Beijing", "range(100, 151)_sigloc_10_Geolife_all", 
                    
                    "range(200, 301)_sigloc_2_UberMedia", "range(200, 301)_sigloc_2_Geolife_Beijing", "range(200, 301)_sigloc_2_Geolife_all",
                    "range(200, 301)_sigloc_5_UberMedia", "range(200, 301)_sigloc_5_Geolife_Beijing", "range(200, 301)_sigloc_5_Geolife_all",
                    "range(200, 301)_sigloc_10_UberMedia", "range(200, 301)_sigloc_10_Geolife_Beijing", "range(200, 301)_sigloc_10_Geolife_all", 
                    
                    "range(400, 501)_sigloc_2_UberMedia", "range(400, 501)_sigloc_2_Geolife_Beijing", "range(400, 501)_sigloc_2_Geolife_all",
                    "range(400, 501)_sigloc_5_UberMedia", "range(400, 501)_sigloc_5_Geolife_Beijing", "range(400, 501)_sigloc_5_Geolife_all",
                    "range(400, 501)_sigloc_10_UberMedia", "range(400, 501)_sigloc_10_Geolife_Beijing", "range(400, 501)_sigloc_10_Geolife_all")
  

  # boxplot
  ggplot(data = df, aes(x = factor(cloaking_method_sample, levels = levels_order),
                        y = .data[[metric_col]], fill = siglvl_sample_factor)) +
    geom_boxplot() +
    scale_fill_manual(values = c("10_Beijing" = "#01665e", "10_Auckland" = "#8c510a", "10_GeolifeAll" = "#762a83", 
                                 "5_Beijing" = "#5ab4ac", "5_Auckland" = "#d8b365", "5_GeolifeAll" = "#af8dc3",
                                 "2_Beijing" = "#c7eae5", "2_Auckland" = "#f6e8c3", "2_GeolifeAll" = "#e7d4e8"),
                      labels = c("10_GeolifeAll" = "Geolife, 10 sig loc", "10_Auckland" = "Auckland, 10 sig loc", "10_Beijing" = "Beijing, 10 sig loc",
                                 "5_GeolifeAll" = "Geolife, 5 sig loc", "5_Auckland" = "Auckland, 5 sig loc", "5_Beijing" = "Beijing, 5 sig loc",
                                 "2_GeolifeAll" = "Geolife, 2 sig loc", "2_Auckland" = "Auckland, 2 sig loc", "2_Beijing" = "Beijing, 2 sig loc")) +
    theme_classic() +
    theme(axis.text.x = element_text(angle = 45, hjust = 1)) +
    labs(x = "Cloaking distance (random)", y = ymetriclabel, fill = "Significance level \nand data sample") +
    stat_compare_means(comparisons = my_comparisons, method = "wilcox.test", label = "p.signif") +
    annotate("text", x = 1, y = 0, label = "Mann-Whitney significance level: * p < 0.05, ** p < 0.01, *** p < 0.001, **** p < 0.0001", size = 3, hjust = 0) +
    # reordering levels of cloaking_method_sample and adding custom labels
    scale_x_discrete(labels = c("range(100, 151)_sigloc_2_UberMedia" = "100 to 150 m", 
                                "range(100, 151)_sigloc_2_Geolife_Beijing" = "100 to 150 m",
                                "range(100, 151)_sigloc_2_Geolife_all" = "100 to 150 m",
                                "range(100, 151)_sigloc_5_UberMedia" = "100 to 150 m", 
                                "range(100, 151)_sigloc_5_Geolife_Beijing" = "100 to 150 m",
                                "range(100, 151)_sigloc_5_Geolife_all" = "100 to 150 m",
                                "range(100, 151)_sigloc_10_UberMedia" = "100 to 150 m",
                                "range(100, 151)_sigloc_10_Geolife_Beijing" = "100 to 150 m",
                                "range(100, 151)_sigloc_10_Geolife_all" = "100 to 150 m",
                                
                                "range(200, 301)_sigloc_2_UberMedia" = "200 to 300 m", 
                                "range(200, 301)_sigloc_2_Geolife_Beijing" = "200 to 300 m",
                                "range(200, 301)_sigloc_2_Geolife_all" = "200 to 300 m",
                                "range(200, 301)_sigloc_5_UberMedia" = "200 to 300 m", 
                                "range(200, 301)_sigloc_5_Geolife_Beijing" = "200 to 300 m",
                                "range(200, 301)_sigloc_5_Geolife_all" = "200 to 300 m",
                                "range(200, 301)_sigloc_10_UberMedia" = "200 to 300 m", 
                                "range(200, 301)_sigloc_10_Geolife_Beijing" = "200 to 300 m", 
                                "range(200, 301)_sigloc_10_Geolife_all" = "200 to 300 m", 
                                
                                "range(400, 501)_sigloc_2_UberMedia" = "400 to 500 m",
                                "range(400, 501)_sigloc_2_Geolife_Beijing" = "400 to 500 m",
                                "range(400, 501)_sigloc_2_Geolife_all" = "400 to 500 m",
                                "range(400, 501)_sigloc_5_UberMedia" = "400 to 500 m",
                                "range(400, 501)_sigloc_5_Geolife_Beijing" = "400 to 500 m",
                                "range(400, 501)_sigloc_5_Geolife_all" = "400 to 500 m",
                                "range(400, 501)_sigloc_10_UberMedia" = "400 to 500 m",
                                "range(400, 501)_sigloc_10_Geolife_Beijing" = "400 to 500 m",
                                "range(400, 501)_sigloc_10_Geolife_all" = "400 to 500 m")) +
    # adding median to plot
    stat_summary(fun = median, geom = "text", aes(label = round(..y.., 2)), 
                 position = position_dodge(width = 0.75), vjust = -0.5, size = 3.5) 
    
    
}




# Auckland

colnames(cloaked_metrics)

unique(cloaked_metrics$sample)

akl_cloaked_metrics <- cloaked_metrics %>%
  filter(sample == "Auckland")

my_comparisons_akl = list(# 100 to 150m cloaking range
                          c("range(100, 151)_sigloc_2_UberMedia" , "range(100, 151)_sigloc_5_UberMedia"),
                          c("range(100, 151)_sigloc_2_UberMedia" , "range(100, 151)_sigloc_10_UberMedia"),
                          c("range(100, 151)_sigloc_5_UberMedia" , "range(100, 151)_sigloc_10_UberMedia"),
                          
                          # 200 to 3000m cloaking range
                          c("range(200, 301)_sigloc_2_UberMedia" , "range(200, 301)_sigloc_5_UberMedia"),
                          c("range(200, 301)_sigloc_2_UberMedia" , "range(200, 301)_sigloc_10_UberMedia"),
                          c("range(200, 301)_sigloc_5_UberMedia" , "range(200, 301)_sigloc_10_UberMedia"),
                          
                          # 400 to 5000m cloaking range
                          c("range(400, 501)_sigloc_2_UberMedia" , "range(400, 501)_sigloc_5_UberMedia"),
                          c("range(400, 501)_sigloc_2_UberMedia" , "range(400, 501)_sigloc_10_UberMedia"),
                          c("range(400, 501)_sigloc_5_UberMedia" , "range(400, 501)_sigloc_10_UberMedia"),
                          
                          # same lelvel of signficance, but cloaked at increasing cloaking range
                          # 2 sig loc
                          c("range(100, 151)_sigloc_2_UberMedia" , "range(200, 301)_sigloc_2_UberMedia"),
                          c("range(100, 151)_sigloc_2_UberMedia" , "range(400, 501)_sigloc_2_UberMedia"),
                          c("range(200, 301)_sigloc_2_UberMedia" , "range(400, 501)_sigloc_2_UberMedia"),
                          # 5 sig loc
                          c("range(100, 151)_sigloc_5_UberMedia" , "range(200, 301)_sigloc_5_UberMedia"),
                          c("range(100, 151)_sigloc_5_UberMedia" , "range(400, 501)_sigloc_5_UberMedia"),
                          c("range(200, 301)_sigloc_5_UberMedia" , "range(400, 501)_sigloc_5_UberMedia"),
                          # 10 sig loc
                          c("range(100, 151)_sigloc_10_UberMedia" , "range(200, 301)_sigloc_10_UberMedia"),
                          c("range(100, 151)_sigloc_10_UberMedia" , "range(400, 501)_sigloc_10_UberMedia"),
                          c("range(200, 301)_sigloc_10_UberMedia" , "range(400, 501)_sigloc_10_UberMedia")
)

create_cloaking_plot_basic_s_o <- function(df, metric_col, ymetriclabel, my_comparisons, show_outliers = TRUE) {
  # factor levels
  levels_order <- c("range(100, 151)_sigloc_2_UberMedia", "range(100, 151)_sigloc_2_Geolife_Beijing", "range(100, 151)_sigloc_2_Geolife_all",
                    "range(100, 151)_sigloc_5_UberMedia", "range(100, 151)_sigloc_5_Geolife_Beijing", "range(100, 151)_sigloc_5_Geolife_all",
                    "range(100, 151)_sigloc_10_UberMedia", "range(100, 151)_sigloc_10_Geolife_Beijing", "range(100, 151)_sigloc_10_Geolife_all", 
                    
                    "range(200, 301)_sigloc_2_UberMedia", "range(200, 301)_sigloc_2_Geolife_Beijing", "range(200, 301)_sigloc_2_Geolife_all",
                    "range(200, 301)_sigloc_5_UberMedia", "range(200, 301)_sigloc_5_Geolife_Beijing", "range(200, 301)_sigloc_5_Geolife_all",
                    "range(200, 301)_sigloc_10_UberMedia", "range(200, 301)_sigloc_10_Geolife_Beijing", "range(200, 301)_sigloc_10_Geolife_all", 
                    
                    "range(400, 501)_sigloc_2_UberMedia", "range(400, 501)_sigloc_2_Geolife_Beijing", "range(400, 501)_sigloc_2_Geolife_all",
                    "range(400, 501)_sigloc_5_UberMedia", "range(400, 501)_sigloc_5_Geolife_Beijing", "range(400, 501)_sigloc_5_Geolife_all",
                    "range(400, 501)_sigloc_10_UberMedia", "range(400, 501)_sigloc_10_Geolife_Beijing", "range(400, 501)_sigloc_10_Geolife_all")
  
  # Calculate y-axis limits to remove excessive space (excluding outliers)
  ylims <- range(df[[metric_col]], na.rm = TRUE)
  if (!show_outliers) {
    box_stats <- boxplot.stats(df[[metric_col]])
    ylims <- box_stats$stats[c(1, 5)]
  }
  
  # Boxplot
  ggplot(data = df, aes(x = factor(cloaking_method_sample, levels = levels_order),
                        y = .data[[metric_col]], fill = siglvl_sample_factor)) +
    geom_boxplot(outlier.shape = ifelse(show_outliers, 16, NA)) +
    scale_fill_manual(values = c("10_Beijing" = "#01665e", "10_Auckland" = "#8c510a", "10_GeolifeAll" = "#762a83", 
                                 "5_Beijing" = "#5ab4ac", "5_Auckland" = "#d8b365", "5_GeolifeAll" = "#af8dc3",
                                 "2_Beijing" = "#c7eae5", "2_Auckland" = "#f6e8c3", "2_GeolifeAll" = "#e7d4e8"),
                      labels = c("10_GeolifeAll" = "Geolife, 10 sig loc", "10_Auckland" = "Auckland, 10 sig loc", "10_Beijing" = "Beijing, 10 sig loc",
                                 "5_GeolifeAll" = "Geolife, 5 sig loc", "5_Auckland" = "Auckland, 5 sig loc", "5_Beijing" = "Beijing, 5 sig loc",
                                 "2_GeolifeAll" = "Geolife, 2 sig loc", "2_Auckland" = "Auckland, 2 sig loc", "2_Beijing" = "Beijing, 2 sig loc")) +
    theme_classic() +
    theme(axis.text.x = element_text(angle = 45, hjust = 1)) +
    labs(x = "Cloaking distance (random)", y = ymetriclabel, fill = "Significance level \nand data sample") +
    #stat_compare_means(comparisons = my_comparisons, method = "wilcox.test", label = "p.signif") +    
    # annotate("text", x = 1, y = -10, label = "Mann-Whitney significance level p < 0.0001 between data samples with the same cloaking parameters", size = 3, hjust = 0) + 
    #annotate("text", x = 1, y = 0, label = "Mann-Whitney significance level: * p < 0.05, ** p < 0.01, *** p < 0.001, **** p < 0.0001", size = 3, hjust = 0) +    
    scale_x_discrete(labels = c("range(100, 151)_sigloc_2_UberMedia" = "", 
                                "range(100, 151)_sigloc_2_Geolife_Beijing" = "",
                                "range(100, 151)_sigloc_2_Geolife_all" = "",
                                "range(100, 151)_sigloc_5_UberMedia" = "100 to 150 m", 
                                "range(100, 151)_sigloc_5_Geolife_Beijing" = "100 to 150 m",
                                "range(100, 151)_sigloc_5_Geolife_all" = "100 to 150 m",
                                "range(100, 151)_sigloc_10_UberMedia" = "",
                                "range(100, 151)_sigloc_10_Geolife_Beijing" = "",
                                "range(100, 151)_sigloc_10_Geolife_all" = "",
                                
                                "range(200, 301)_sigloc_2_UberMedia" = "", 
                                "range(200, 301)_sigloc_2_Geolife_Beijing" = "",
                                "range(200, 301)_sigloc_2_Geolife_all" = "",
                                "range(200, 301)_sigloc_5_UberMedia" = "200 to 300 m", 
                                "range(200, 301)_sigloc_5_Geolife_Beijing" = "200 to 300 m",
                                "range(200, 301)_sigloc_5_Geolife_all" = "200 to 300 m",
                                "range(200, 301)_sigloc_10_UberMedia" = "", 
                                "range(200, 301)_sigloc_10_Geolife_Beijing" = "", 
                                "range(200, 301)_sigloc_10_Geolife_all" = "", 
                                
                                "range(400, 501)_sigloc_2_UberMedia" = "",
                                "range(400, 501)_sigloc_2_Geolife_Beijing" = "",
                                "range(400, 501)_sigloc_2_Geolife_all" = "",
                                "range(400, 501)_sigloc_5_UberMedia" = "400 to 500 m",
                                "range(400, 501)_sigloc_5_Geolife_Beijing" = "400 to 500 m",
                                "range(400, 501)_sigloc_5_Geolife_all" = "400 to 500 m",
                                "range(400, 501)_sigloc_10_UberMedia" = "",
                                "range(400, 501)_sigloc_10_Geolife_Beijing" = "",
                                "range(400, 501)_sigloc_10_Geolife_all" = "")) +
    stat_summary(fun = median, geom = "text", aes(label = round(..y.., 2)), 
                 position = position_dodge(width = 0.75), vjust = 0.5, hjust = 0.5, size = 3.5, fontface="bold") +  # Set median text color to white
    coord_cartesian(ylim = ylims)  # zoom in to whiskers
}

colnames(akl_cloaked_metrics)

# 1 metric_col='LocNum_jsd', ymetriclabel='JSD of LocNum'
p <- create_cloaking_plot_s(df=akl_cloaked_metrics, metric_col='LocNum_jsd', ymetriclabel='JSD of LocNum', my_comparisons=my_comparisons_akl)
p  
ggsave("boxplots/sigBetweenParameters/Auckland/bxplt_akl_LocNum_jsd.png", plot = p, width = 13.33, height = 7.5, dpi = 300)

# 2 metric_col='irank_jsd', ymetriclabel='JSD of i-rank'
p <- create_cloaking_plot_s(df=akl_cloaked_metrics, metric_col='irank_jsd', ymetriclabel='JSD of i-rank', my_comparisons=my_comparisons_akl)
p  
ggsave("boxplots/sigBetweenParameters/Auckland/bxplt_akl_irank_jsd.png", plot = p, width = 13.33, height = 7.5, dpi = 300)

# 3 metric_col='duration_jsd', ymetriclabel='JSD of duration'
p <- create_cloaking_plot_s(df=akl_cloaked_metrics, metric_col='duration_jsd', ymetriclabel='JSD of i-duration', my_comparisons=my_comparisons_akl)
p  
ggsave("boxplots/sigBetweenParameters/Auckland/bxplt_akl_duration_jsd.png", plot = p, width = 13.33, height = 7.5, dpi = 300)

# 4 metric_col='u_dist_km_chng_per', ymetriclabel='Decrease in distance recorded (%)'
#akl_cloaked_metrics$u_dist_km_chng_per <- akl_cloaked_metrics$u_dist_km_chng_per * -1
p <- create_cloaking_plot_s(df=akl_cloaked_metrics, metric_col='u_dist_km_chng_per', ymetriclabel='Decrease in distance recorded (%)', my_comparisons=my_comparisons_akl)
p  
ggsave("boxplots/sigBetweenParameters/Auckland/bxplt_akl_u_dist_km_chng_per.png", plot = p, width = 13.33, height = 7.5, dpi = 300)

# 5 metric_col='uid_n_point_id_chng_per', ymetriclabel='Information loss (%)'
#akl_cloaked_metrics$uid_n_point_id_chng_per <- akl_cloaked_metrics$uid_n_point_id_chng_per * -1
p <- create_cloaking_plot_s(df=akl_cloaked_metrics, metric_col='uid_n_point_id_chng_per', ymetriclabel='Information loss (%)', my_comparisons=my_comparisons_akl)
p  
ggsave("boxplots/sigBetweenParameters/Auckland/bxplt_akl_uid_n_point_id_chng_per.png", plot = p, width = 13.33, height = 7.5, dpi = 300)


# 6 metric_col='rog_km_raw_chng_per', ymetriclabel='Change in radius of gyration'
create_cloaking_plot_s(df=akl_cloaked_metrics, metric_col='rog_km_raw_chng_per', ymetriclabel='Change in radius of gyration', my_comparisons=my_comparisons_akl)
# all significant with ****, i.e., p < 0.0001
p <- create_cloaking_plot_basic_s_o(akl_cloaked_metrics, 'rog_km_raw_chng_per', 'Change in radius of gyration', my_comparisons_akl, show_outliers = FALSE)
p <- p  +  annotate("text", x = 1, y = -30, label = "Mann-Whitney significance level p < 0.0001", size = 3, hjust = 0) 

ggsave("boxplots/sigBetweenParameters/Auckland/bxplt_akl_rog_km_raw_chng_per.png", plot = p, width = 13.33, height = 7.5, dpi = 300)

# 7 metric_col='u_mcp_area_m2_chng_per', ymetriclabel='Change in size of MCP (%)'
create_cloaking_plot_s(df=akl_cloaked_metrics, metric_col='u_mcp_area_m2_chng_per', ymetriclabel='Change in size of MCP (%)', my_comparisons=my_comparisons_akl)
p <- create_cloaking_plot_basic_s_o(df=akl_cloaked_metrics, metric_col='u_mcp_area_m2_chng_per', ymetriclabel='Change in size of MCP (%)', my_comparisons=my_comparisons_akl, show_outliers=FALSE)
p <- p   +  annotate("text", x = 1, y = -100, label = "Mann-Whitney significance level p < 0.0001, except p < 0.001 for 2 vs 5 at 100 to 150m and 2 sig loc at 100 to 150 vs 200 to 300m", size = 3, hjust = 0) 
p
ggsave("boxplots/sigBetweenParameters/Auckland/bxplt_akl_u_mcp_area_m2_chng_per.png", plot = p, width = 13.33, height = 7.5, dpi = 300)



#### Beijing
beijing_cloaked_metrics <- cloaked_metrics %>%
  filter(sample == "Beijing")

my_comparisons_beijing = list(# 100 to 150m cloaking range
                              c("range(100, 151)_sigloc_2_Geolife_Beijing" , "range(100, 151)_sigloc_5_Geolife_Beijing"),
                              c("range(100, 151)_sigloc_2_Geolife_Beijing" , "range(100, 151)_sigloc_10_Geolife_Beijing"),
                              c("range(100, 151)_sigloc_5_Geolife_Beijing" , "range(100, 151)_sigloc_10_Geolife_Beijing"),
                              
                              # 200 to 3000m cloaking range
                              c("range(200, 301)_sigloc_2_Geolife_Beijing" , "range(200, 301)_sigloc_5_Geolife_Beijing"),
                              c("range(200, 301)_sigloc_2_Geolife_Beijing" , "range(200, 301)_sigloc_10_Geolife_Beijing"),
                              c("range(200, 301)_sigloc_5_Geolife_Beijing" , "range(200, 301)_sigloc_10_Geolife_Beijing"),
                              
                              # 400 to 5000m cloaking range
                              c("range(400, 501)_sigloc_2_Geolife_Beijing" , "range(400, 501)_sigloc_5_Geolife_Beijing"),
                              c("range(400, 501)_sigloc_2_Geolife_Beijing" , "range(400, 501)_sigloc_10_Geolife_Beijing"),
                              c("range(400, 501)_sigloc_5_Geolife_Beijing" , "range(400, 501)_sigloc_10_Geolife_Beijing"),
                              
                              # same lelvel of signficance, but cloaked at increasing cloaking range
                              # 2 sig loc
                              c("range(100, 151)_sigloc_2_Geolife_Beijing" , "range(200, 301)_sigloc_2_Geolife_Beijing"),
                              c("range(100, 151)_sigloc_2_Geolife_Beijing" , "range(400, 501)_sigloc_2_Geolife_Beijing"),
                              c("range(200, 301)_sigloc_2_Geolife_Beijing" , "range(400, 501)_sigloc_2_Geolife_Beijing"),
                              # 5 sig loc
                              c("range(100, 151)_sigloc_5_Geolife_Beijing" , "range(200, 301)_sigloc_5_Geolife_Beijing"),
                              c("range(100, 151)_sigloc_5_Geolife_Beijing" , "range(400, 501)_sigloc_5_Geolife_Beijing"),
                              c("range(200, 301)_sigloc_5_Geolife_Beijing" , "range(400, 501)_sigloc_5_Geolife_Beijing"),
                              # 10 sig loc
                              c("range(100, 151)_sigloc_10_Geolife_Beijing" , "range(200, 301)_sigloc_10_Geolife_Beijing"),
                              c("range(100, 151)_sigloc_10_Geolife_Beijing" , "range(400, 501)_sigloc_10_Geolife_Beijing"),
                              c("range(200, 301)_sigloc_10_Geolife_Beijing" , "range(400, 501)_sigloc_10_Geolife_Beijing")
)

unique(beijing_cloaked_metrics$cloaking_method_sample)

beijing_cloaked_metrics %>%
  group_by(cloaking_method_sample) %>%
  summarise(count = n(), .groups = 'drop')  # 9,000 per group, should not be too small for Mann-Whitney test

# 1 metric_col='LocNum_jsd', ymetriclabel='JSD of LocNum'
create_cloaking_plot_s(df=beijing_cloaked_metrics, metric_col='LocNum_jsd', ymetriclabel='JSD of LocNum', my_comparisons=my_comparisons_beijing)
p  
ggsave("boxplots/sigBetweenParameters/Beijing/bxplt_beijing_LocNum_jsd.png", plot = p, width = 13.33, height = 7.5, dpi = 300)

# 2 metric_col='irank_jsd', ymetriclabel='JSD of i-rank'
p <- create_cloaking_plot_s(df=beijing_cloaked_metrics, metric_col='irank_jsd', ymetriclabel='JSD of i-rank', my_comparisons=my_comparisons_beijing)
p  
ggsave("boxplots/sigBetweenParameters/Beijing/bxplt_akl_irank_jsd.png", plot = p, width = 13.33, height = 7.5, dpi = 300)

# 3 metric_col='duration_jsd', ymetriclabel='JSD of duration'
p <- create_cloaking_plot_s(df=beijing_cloaked_metrics, metric_col='duration_jsd', ymetriclabel='JSD of i-duration', my_comparisons=my_comparisons_beijing)
p  
ggsave("boxplots/sigBetweenParameters/Beijing/bxplt_Beijing_duration_jsd.png", plot = p, width = 13.33, height = 7.5, dpi = 300)

# 4 metric_col='u_dist_km_chng_per', ymetriclabel='Decrease in distance recorded (%)'
beijing_cloaked_metrics$u_dist_km_chng_per <- beijing_cloaked_metrics$u_dist_km_chng_per * -1
p <- create_cloaking_plot_s(df=beijing_cloaked_metrics, metric_col='u_dist_km_chng_per', ymetriclabel='Decrease in distance recorded (%)', my_comparisons=my_comparisons_beijing)
p  
ggsave("boxplots/sigBetweenParameters/Beijing/bxplt_beijing_u_dist_km_chng_per.png", plot = p, width = 13.33, height = 7.5, dpi = 300)

p <- create_cloaking_plot_basic_s_o(df=beijing_cloaked_metrics, metric_col='u_dist_km_chng_per', ymetriclabel='Decrease in distance recorded (%)', my_comparisons=my_comparisons_beijing, show_outliers=FALSE)
p <- p   +  annotate("text", x = 1, y = 0, label = "Mann-Whitney significance level p < 0.0001 within the same cloaking range", size = 3, hjust = 0) 
p
ggsave("boxplots/sigBetweenParameters/Auckland/bxplt_akl_u_mcp_area_m2_chng_per_noOutliers.png", plot = p, width = 13.33, height = 7.5, dpi = 300)





# 5 metric_col='uid_n_point_id_chng_per', ymetriclabel='Information loss (%)'
beijing_cloaked_metrics$uid_n_point_id_chng_per <- beijing_cloaked_metrics$uid_n_point_id_chng_per * -1
p <- create_cloaking_plot_s(df=beijing_cloaked_metrics, metric_col='uid_n_point_id_chng_per', ymetriclabel='Information loss (%)', my_comparisons=my_comparisons_beijing)
p  
ggsave("boxplots/sigBetweenParameters/Beijing/bxplt_beijing_uid_n_point_id_chng_per.png", plot = p, width = 13.33, height = 7.5, dpi = 300)


# 6 metric_col='rog_km_raw_chng_per', ymetriclabel='Change in radius of gyration'
p <- create_cloaking_plot_s(df=beijing_cloaked_metrics, metric_col='rog_km_raw_chng_per', ymetriclabel='Change in radius of gyration', my_comparisons=my_comparisons_beijing)
p  
ggsave("boxplots/sigBetweenParameters/Beijing/bxplt_beijing_rog_km_raw_chng_per.png", plot = p, width = 13.33, height = 7.5, dpi = 300)


p <- create_cloaking_plot_basic_s_o(df=beijing_cloaked_metrics, metric_col='rog_km_raw_chng_per', ymetriclabel='Change in radius of gyration', my_comparisons=my_comparisons_beijing, show_outliers=FALSE)
p
p <- p   +  annotate("text", x = 1, y = -15, label = "Mann-Whitney significance level p < 0.0001 within the same cloaking range, not between 5 and 10 locations", size = 3, hjust = 0) 
p
ggsave("boxplots/sigBetweenParameters/Auckland/bxplt_beijing_rog_km_raw_chng_per_OutliersRemoved.png", plot = p, width = 13.33, height = 7.5, dpi = 300)


# 7 metric_col='u_mcp_area_m2_chng_per', ymetriclabel='Change in size of MCP (%)'
p <- create_cloaking_plot_s(df=beijing_cloaked_metrics, metric_col='u_mcp_area_m2_chng_per', ymetriclabel='Change in size of MCP (%)', my_comparisons=my_comparisons_beijing)
p  
ggsave("boxplots/sigBetweenParameters/Beijing/bxplt_beijing_u_mcp_area_m2_chng_per.png", plot = p, width = 13.33, height = 7.5, dpi = 300)


p <- create_cloaking_plot_basic_s_o(df=beijing_cloaked_metrics, metric_col='u_mcp_area_m2_chng_per', ymetriclabel='Change in size of MCP (%)', my_comparisons=my_comparisons_beijing, show_outliers=FALSE)
p
p <- p   +  annotate("text", x = 1, y = -25, label = "Mann-Whitney significance level p < 0.0001 within the same cloaking range, not between 5 and 10 locations", size = 3, hjust = 0) 
p
ggsave("boxplots/sigBetweenParameters/Auckland/bxplt_beijing_u_mcp_area_m2_chng_per_OutliersRemoved.png", plot = p, width = 13.33, height = 7.5, dpi = 300)



### Geolife all
unique(cloaked_metrics$sample)

Geolife_cloaked_metrics <- cloaked_metrics %>%
  filter(sample == "GeolifeAll")

unique(Geolife_cloaked_metrics$cloaking_method)
unique(Geolife_cloaked_metrics$cloaking_method_sample)

my_comparisons_GeolifeAll = list(
  # 100 to 150m cloaking range
  c("range(100, 151)_sigloc_2_Geolife_all" , "range(100, 151)_sigloc_5_Geolife_all"),
  c("range(100, 151)_sigloc_2_Geolife_all" , "range(100, 151)_sigloc_10_Geolife_all"),
  c("range(100, 151)_sigloc_5_Geolife_all" , "range(100, 151)_sigloc_10_Geolife_all"),
  
  # 200 to 3000m cloaking range
  c("range(200, 301)_sigloc_2_Geolife_all" , "range(200, 301)_sigloc_5_Geolife_all"),
  c("range(200, 301)_sigloc_2_Geolife_all" , "range(200, 301)_sigloc_10_Geolife_all"),
  c("range(200, 301)_sigloc_5_Geolife_all" , "range(200, 301)_sigloc_10_Geolife_all"),
  
  # 400 to 5000m cloaking range
  c("range(400, 501)_sigloc_2_Geolife_all" , "range(400, 501)_sigloc_5_Geolife_all"),
  c("range(400, 501)_sigloc_2_Geolife_all" , "range(400, 501)_sigloc_10_Geolife_all"),
  c("range(400, 501)_sigloc_5_Geolife_all" , "range(400, 501)_sigloc_10_Geolife_all"),
  
  # same lelvel of signficance, but cloaked at increasing cloaking range
  # 2 sig loc
  c("range(100, 151)_sigloc_2_Geolife_all" , "range(200, 301)_sigloc_2_Geolife_all"),
  c("range(100, 151)_sigloc_2_Geolife_all" , "range(400, 501)_sigloc_2_Geolife_all"),
  c("range(200, 301)_sigloc_2_Geolife_all" , "range(400, 501)_sigloc_2_Geolife_all"),
  # 5 sig loc
  c("range(100, 151)_sigloc_5_Geolife_all" , "range(200, 301)_sigloc_5_Geolife_all"),
  c("range(100, 151)_sigloc_5_Geolife_all" , "range(400, 501)_sigloc_5_Geolife_all"),
  c("range(200, 301)_sigloc_5_Geolife_all" , "range(400, 501)_sigloc_5_Geolife_all"),
  # 10 sig loc
  c("range(100, 151)_sigloc_10_Geolife_all" , "range(200, 301)_sigloc_10_Geolife_all"),
  c("range(100, 151)_sigloc_10_Geolife_all" , "range(400, 501)_sigloc_10_Geolife_all"),
  c("range(200, 301)_sigloc_10_Geolife_all" , "range(400, 501)_sigloc_10_Geolife_all")
)


# 1 metric_col='LocNum_jsd', ymetriclabel='JSD of LocNum'
p <- create_cloaking_plot_s(df=Geolife_cloaked_metrics, metric_col='LocNum_jsd', ymetriclabel='JSD of LocNum', my_comparisons=my_comparisons_GeolifeAll)
p  
ggsave("boxplots/sigBetweenParameters/GeolifeAll/bxplt_GeolifeAll_LocNum_jsd.png", plot = p, width = 13.33, height = 7.5, dpi = 300)

# 2 metric_col='irank_jsd', ymetriclabel='JSD of i-rank'
p <- create_cloaking_plot_s(df=Geolife_cloaked_metrics, metric_col='irank_jsd', ymetriclabel='JSD of i-rank', my_comparisons=my_comparisons_GeolifeAll)
p  
ggsave("boxplots/sigBetweenParameters/GeolifeAll/bxplt_GeolifeAll_irank_jsd.png", plot = p, width = 13.33, height = 7.5, dpi = 300)

# 3 metric_col='duration_jsd', ymetriclabel='JSD of duration'
p <- create_cloaking_plot_s(df=Geolife_cloaked_metrics, metric_col='duration_jsd', ymetriclabel='JSD of duration', my_comparisons=my_comparisons_GeolifeAll)
p  
ggsave("boxplots/sigBetweenParameters/GeolifeAll/bxplt_GeolifeAll_duration_jsd.png", plot = p, width = 13.33, height = 7.5, dpi = 300)

# 4 metric_col='u_dist_km_chng_per', ymetriclabel='Decrease in distance recorded (%)'
Geolife_cloaked_metrics$u_dist_km_chng_per <- Geolife_cloaked_metrics$u_dist_km_chng_per * -1
p <- create_cloaking_plot_s(df=Geolife_cloaked_metrics, metric_col='u_dist_km_chng_per', ymetriclabel='Decrease in distance recorded (%)', my_comparisons=my_comparisons_GeolifeAll)
p  
ggsave("boxplots/sigBetweenParameters/GeolifeAll/bxplt_GeolifeAll_u_dist_km_chng_per.png", plot = p, width = 13.33, height = 7.5, dpi = 300)


p <- create_cloaking_plot_basic_s_o(df=Geolife_cloaked_metrics, metric_col='u_dist_km_chng_per', ymetriclabel='Decrease in distance recorded (%)', my_comparisons=my_comparisons_GeolifeAll, show_outliers=FALSE)
p
p <- p   +  annotate("text", x = 1, y = 0, label = "Mann-Whitney significance level p < 0.0001 within the same cloaking range", size = 3, hjust = 0) 
p
ggsave("boxplots/sigBetweenParameters/Auckland/bxplt_GeolifeAll_u_dist_km_chng_per_outliersRemoved.png", plot = p, width = 13.33, height = 7.5, dpi = 300)



# 5 metric_col='uid_n_point_id_chng_per', ymetriclabel='Information loss (%)'
Geolife_cloaked_metrics$uid_n_point_id_chng_per <- Geolife_cloaked_metrics$uid_n_point_id_chng_per * -1
p <- create_cloaking_plot_s(df=Geolife_cloaked_metrics, metric_col='uid_n_point_id_chng_per', ymetriclabel='Information loss (%)', my_comparisons=my_comparisons_GeolifeAll)
p  
ggsave("boxplots/sigBetweenParameters/GeolifeAll/bxplt_GeolifeAll_uid_n_point_id_chng_per.png", plot = p, width = 13.33, height = 7.5, dpi = 300)


# 6 metric_col='rog_km_raw_chng_per', ymetriclabel='Change in radius of gyration'
p <- create_cloaking_plot_s(df=Geolife_cloaked_metrics, metric_col='rog_km_raw_chng_per', ymetriclabel='Change in radius of gyration', my_comparisons=my_comparisons_GeolifeAll)
p  
ggsave("boxplots/sigBetweenParameters/GeolifeAll/bxplt_GeolifeAll_rog_km_raw_chng_per.png", plot = p, width = 13.33, height = 7.5, dpi = 300)

p <- create_cloaking_plot_basic_s_o(df=Geolife_cloaked_metrics, metric_col='rog_km_raw_chng_per', ymetriclabel='Change in radius of gyration', my_comparisons=my_comparisons_GeolifeAll, show_outliers=FALSE)
p
p <- p   +  annotate("text", x = 1, y = -15, label = "Mann-Whitney: no significance", size = 3, hjust = 0) 
p
ggsave("boxplots/sigBetweenParameters/Auckland/bxplt_GeolifeAll_rog_km_raw_chng_per_outliersRemoved.png", plot = p, width = 13.33, height = 7.5, dpi = 300)



# 7 metric_col='u_mcp_area_m2_chng_per', ymetriclabel='Change in size of MCP (%)'
p <- create_cloaking_plot_s(df=Geolife_cloaked_metrics, metric_col='u_mcp_area_m2_chng_per', ymetriclabel='Change in size of MCP (%)', my_comparisons=my_comparisons_GeolifeAll)
p  
ggsave("boxplots/sigBetweenParameters/GeolifeAll/bxplt_GeolifeAll_u_mcp_area_m2_chng_per.png", plot = p, width = 13.33, height = 7.5, dpi = 300)

p <- create_cloaking_plot_basic_s_o(df=Geolife_cloaked_metrics, metric_col='u_mcp_area_m2_chng_per', ymetriclabel='Change in size of MCP (%)', my_comparisons=my_comparisons_GeolifeAll, show_outliers=FALSE)
p
p <- p   +  annotate("text", x = 1, y = -6, label = "Mann-Whitney significance level p < 0.001 between 2 and 5 locations and p < 0.001 between 2 and 10 locations, within any cloaking range. ", size = 3, hjust = 0) 
p
ggsave("boxplots/sigBetweenParameters/Auckland/bxplt_GeolifeAll_u_mcp_area_m2_chng_per_outiersRemoved.png", plot = p, width = 13.33, height = 7.5, dpi = 300)

