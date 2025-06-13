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




# function for jsd
create_cloaking_plot_jsd <- function(df, metric_col, ymetriclabel, my_comparisons, 
                                       sigtext = "p < 0.0001 between data samples with the same cloaking parameters",
                                       show_outliers = TRUE) {
  library(ggplot2)
  library(dplyr)
  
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
  
  pos_200_to_300 <- which(levels_order %in% c(
    "range(200, 301)_sigloc_2_UberMedia", "range(200, 301)_sigloc_2_Geolife_Beijing", "range(200, 301)_sigloc_2_Geolife_all",
    "range(200, 301)_sigloc_5_UberMedia", "range(200, 301)_sigloc_5_Geolife_Beijing", "range(200, 301)_sigloc_5_Geolife_all",
    "range(200, 301)_sigloc_10_UberMedia", "range(200, 301)_sigloc_10_Geolife_Beijing", "range(200, 301)_sigloc_10_Geolife_all"
  ))
  
  df$cloaking_method_sample <- factor(df$cloaking_method_sample, levels = levels_order)
  
  medians <- df %>%
    group_by(cloaking_method_sample, siglvl_sample_factor) %>%
    summarise(median_value = median(.data[[metric_col]], na.rm = TRUE), .groups = "drop")
  
  ymax <- max(df[[metric_col]], na.rm = TRUE)
  
  # Define outlier shape: if FALSE, use NA to hide outliers
  outlier_shape <- ifelse(show_outliers, 19, NA)
  
  plot <- ggplot(data = df, aes(x = cloaking_method_sample, y = .data[[metric_col]], fill = siglvl_sample_factor)) +
    geom_boxplot(outlier.shape = outlier_shape) +  # <- here
    scale_fill_manual(
      values = c("10_Beijing" = "#01665e", "10_Auckland" = "#8c510a", "10_GeolifeAll" = "#762a83", 
                 "5_Beijing" = "#5ab4ac", "5_Auckland" = "#d8b365", "5_GeolifeAll" = "#af8dc3",
                 "2_Beijing" = "#c7eae5", "2_Auckland" = "#f6e8c3", "2_GeolifeAll" = "#e7d4e8"),
      labels = c("10_GeolifeAll" = "Geolife, 10 sig loc", "10_Auckland" = "Auckland, 10 sig loc", "10_Beijing" = "Beijing, 10 sig loc",
                 "5_GeolifeAll" = "Geolife, 5 sig loc", "5_Auckland" = "Auckland, 5 sig loc", "5_Beijing" = "Beijing, 5 sig loc",
                 "2_GeolifeAll" = "Geolife, 2 sig loc", "2_Auckland" = "Auckland, 2 sig loc", "2_Beijing" = "Beijing, 2 sig loc")
    ) +
    theme_classic() +
    theme(
      axis.text.x = element_text(angle = 0, hjust = 0.5),
      panel.border = element_rect(color = "black", fill = NA, size = 1),
      axis.ticks.x = element_blank(),
      legend.position = "bottom",
      legend.box = "horizontal"
    ) +
    labs(x = "Cloaking distance (random)", y = ymetriclabel, fill = "Significance level \nand data sample") +
    annotate("text", x = 1, y = 0, label = sigtext, size = 3, hjust = 0) +
    scale_x_discrete(labels = c(
      "range(100, 151)_sigloc_2_UberMedia" = "", 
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
      "range(400, 501)_sigloc_10_Geolife_all" = ""
    )) +
    geom_vline(xintercept = pos_200_to_300[1] - 0.5, linetype = "dashed", color = "black", size = 0.8) +
    geom_vline(xintercept = pos_200_to_300[length(pos_200_to_300)] + 0.5, linetype = "dashed", color = "black", size = 0.8) +
    guides(fill = guide_legend(ncol = 3))
  
  if (grepl("jsd", metric_col, ignore.case = TRUE)) {
    plot <- plot + coord_cartesian(ylim = c(0, 1)) +
      geom_text(data = medians, aes(x = cloaking_method_sample, y = ymax + 0.05, label = round(median_value, 2)),
                position = position_dodge(width = 0.75), vjust = -0.5, size = 3.5, inherit.aes = FALSE)
  } else {
    plot <- plot + geom_text(data = medians, aes(x = cloaking_method_sample, y = ymax, label = round(median_value, 2)),
                             position = position_dodge(width = 0.75), vjust = -0.5, size = 3.5, inherit.aes = FALSE)
  }
  
  return(plot)
}


# function to manually adjust y axis limits and position of median labels
create_cloaking_plot_basic <- function(
    df, metric_col, ymetriclabel, my_comparisons, 
    sigtext = "p < 0.0001 between data samples with the same cloaking parameters", 
    show_outliers = TRUE, 
    y_limit = NULL, 
    y_lower = 0, 
    median_label_position = 0.95,
    sigtext_x = 1,
    sigtext_y = 0
) {
  library(ggplot2)
  library(dplyr)
  
  # Define order of factor levels
  levels_order <- c(
    "range(100, 151)_sigloc_2_UberMedia", "range(100, 151)_sigloc_2_Geolife_Beijing", "range(100, 151)_sigloc_2_Geolife_all",
    "range(100, 151)_sigloc_5_UberMedia", "range(100, 151)_sigloc_5_Geolife_Beijing", "range(100, 151)_sigloc_5_Geolife_all",
    "range(100, 151)_sigloc_10_UberMedia", "range(100, 151)_sigloc_10_Geolife_Beijing", "range(100, 151)_sigloc_10_Geolife_all", 
    "range(200, 301)_sigloc_2_UberMedia", "range(200, 301)_sigloc_2_Geolife_Beijing", "range(200, 301)_sigloc_2_Geolife_all",
    "range(200, 301)_sigloc_5_UberMedia", "range(200, 301)_sigloc_5_Geolife_Beijing", "range(200, 301)_sigloc_5_Geolife_all",
    "range(200, 301)_sigloc_10_UberMedia", "range(200, 301)_sigloc_10_Geolife_Beijing", "range(200, 301)_sigloc_10_Geolife_all", 
    "range(400, 501)_sigloc_2_UberMedia", "range(400, 501)_sigloc_2_Geolife_Beijing", "range(400, 501)_sigloc_2_Geolife_all",
    "range(400, 501)_sigloc_5_UberMedia", "range(400, 501)_sigloc_5_Geolife_Beijing", "range(400, 501)_sigloc_5_Geolife_all",
    "range(400, 501)_sigloc_10_UberMedia", "range(400, 501)_sigloc_10_Geolife_Beijing", "range(400, 501)_sigloc_10_Geolife_all"
  )
  
  pos_200_to_300 <- which(levels_order %in% c(
    "range(200, 301)_sigloc_2_UberMedia", "range(200, 301)_sigloc_2_Geolife_Beijing", "range(200, 301)_sigloc_2_Geolife_all",
    "range(200, 301)_sigloc_5_UberMedia", "range(200, 301)_sigloc_5_Geolife_Beijing", "range(200, 301)_sigloc_5_Geolife_all",
    "range(200, 301)_sigloc_10_UberMedia", "range(200, 301)_sigloc_10_Geolife_Beijing", "range(200, 301)_sigloc_10_Geolife_all"
  ))
  
  df$cloaking_method_sample <- factor(df$cloaking_method_sample, levels = levels_order)
  
  medians <- df %>%
    group_by(cloaking_method_sample, siglvl_sample_factor) %>%
    summarise(median_value = median(.data[[metric_col]], na.rm = TRUE), .groups = "drop")
  
  # Determine ymax
  if (!is.null(y_limit)) {
    ymax <- y_limit
  } else if (!show_outliers) {
    q3 <- quantile(df[[metric_col]], 0.75, na.rm = TRUE)
    iqr <- IQR(df[[metric_col]], na.rm = TRUE)
    ymax <- max(df[[metric_col]][df[[metric_col]] <= (q3 + 1.5 * iqr)], na.rm = TRUE)
  } else {
    ymax <- max(df[[metric_col]], na.rm = TRUE)
  }
  
  plot <- ggplot(data = df, aes(x = cloaking_method_sample, y = .data[[metric_col]], fill = siglvl_sample_factor)) +
    geom_boxplot(outlier.shape = ifelse(show_outliers, 19, NA)) +
    scale_fill_manual(
      values = c(
        "10_Beijing" = "#01665e", "10_Auckland" = "#8c510a", "10_GeolifeAll" = "#762a83", 
        "5_Beijing" = "#5ab4ac", "5_Auckland" = "#d8b365", "5_GeolifeAll" = "#af8dc3",
        "2_Beijing" = "#c7eae5", "2_Auckland" = "#f6e8c3", "2_GeolifeAll" = "#e7d4e8"
      ),
      labels = c(
        "10_GeolifeAll" = "Geolife, 10 sig loc", "10_Auckland" = "Auckland, 10 sig loc", "10_Beijing" = "Beijing, 10 sig loc",
        "5_GeolifeAll" = "Geolife, 5 sig loc", "5_Auckland" = "Auckland, 5 sig loc", "5_Beijing" = "Beijing, 5 sig loc",
        "2_GeolifeAll" = "Geolife, 2 sig loc", "2_Auckland" = "Auckland, 2 sig loc", "2_Beijing" = "Beijing, 2 sig loc"
      )
    ) +
    theme_classic() +
    theme(
      axis.text.x = element_text(angle = 0, hjust = 0.5),
      panel.border = element_rect(color = "black", fill = NA, size = 1),
      axis.ticks.x = element_blank(),
      legend.position = "bottom",
      legend.box = "horizontal"
    ) +
    labs(x = "Cloaking distance (random)", y = ymetriclabel, fill = "Significance level \nand data sample") +
    annotate("text", x = sigtext_x, y = sigtext_y, label = sigtext, size = 3, hjust = 0) +
    scale_x_discrete(labels = c(
      "range(100, 151)_sigloc_2_UberMedia" = "", "range(100, 151)_sigloc_2_Geolife_Beijing" = "", "range(100, 151)_sigloc_2_Geolife_all" = "",
      "range(100, 151)_sigloc_5_UberMedia" = "", "range(100, 151)_sigloc_5_Geolife_Beijing" = "100 to 150 m", "range(100, 151)_sigloc_5_Geolife_all" = "",
      "range(100, 151)_sigloc_10_UberMedia" = "", "range(100, 151)_sigloc_10_Geolife_Beijing" = "", "range(100, 151)_sigloc_10_Geolife_all" = "",
      "range(200, 301)_sigloc_2_UberMedia" = "", "range(200, 301)_sigloc_2_Geolife_Beijing" = "", "range(200, 301)_sigloc_2_Geolife_all" = "",
      "range(200, 301)_sigloc_5_UberMedia" = "", "range(200, 301)_sigloc_5_Geolife_Beijing" = "200 to 300 m", "range(200, 301)_sigloc_5_Geolife_all" = "",
      "range(200, 301)_sigloc_10_UberMedia" = "", "range(200, 301)_sigloc_10_Geolife_Beijing" = "", "range(200, 301)_sigloc_10_Geolife_all" = "",
      "range(400, 501)_sigloc_2_UberMedia" = "", "range(400, 501)_sigloc_2_Geolife_Beijing" = "", "range(400, 501)_sigloc_2_Geolife_all" = "",
      "range(400, 501)_sigloc_5_UberMedia" = "", "range(400, 501)_sigloc_5_Geolife_Beijing" = "400 to 500 m", "range(400, 501)_sigloc_5_Geolife_all" = "",
      "range(400, 501)_sigloc_10_UberMedia" = "", "range(400, 501)_sigloc_10_Geolife_Beijing" = "", "range(400, 501)_sigloc_10_Geolife_all" = ""
    )) +
    geom_vline(xintercept = pos_200_to_300[1] - 0.5, linetype = "dashed", color = "black", size = 0.8) +
    geom_vline(xintercept = pos_200_to_300[length(pos_200_to_300)] + 0.5, linetype = "dashed", color = "black", size = 0.8) +
    guides(fill = guide_legend(ncol = 3))
  
  # Y-axis scaling
  if (!is.null(y_limit)) {
    plot <- plot + coord_cartesian(ylim = c(y_lower, y_limit))
  } else if (grepl("jsd", metric_col, ignore.case = TRUE)) {
    plot <- plot + coord_cartesian(ylim = c(0, 1))
  }
  
  # Median labels
  plot <- plot + geom_text(
    data = medians,
    aes(x = cloaking_method_sample, y = ymax * median_label_position, label = round(median_value, 2)),
    position = position_dodge(width = 0.75),
    vjust = -0.5,
    size = 3.5,
    inherit.aes = FALSE
  )
  
  return(plot)
}






# getting boxplot for each metric
colnames(cloaked_metrics)
setwd("//tsclient/R/AdvancedCloaking/output/final/plots/")


#### boxplot for JSD metrics
# Add "A", "B", and "C" text labels to the plots
plot_A <- create_cloaking_plot_jsd(df = cloaked_metrics, metric_col = 'LocNum_jsd', ymetriclabel = 'JSD of LocNum', my_comparisons = my_comparisons) +
  theme(legend.position = "none", axis.title.x = element_blank()) +
  scale_x_discrete(labels = NULL) +
  annotation_custom(grob = grid::rectGrob(gp = grid::gpar(fill = "white", col = "black", lwd = 1)), xmin = 0, xmax = 1.3, ymin = 0.95, ymax = 1.15)+
  annotate("text", x = 1, y = 1, label = "A", size = 6, hjust = 1, vjust = 1, fontface = "bold")

plot_B <- create_cloaking_plot_jsd(df = cloaked_metrics, metric_col = 'duration_jsd', ymetriclabel = 'JSD of duration', my_comparisons = my_comparisons) +
  theme(legend.position = "none", axis.title.x = element_blank()) +
  scale_x_discrete(labels = NULL) +
  annotation_custom(grob = grid::rectGrob(gp = grid::gpar(fill = "white", col = "black", lwd = 1)), xmin = 0, xmax = 1.3, ymin = 0.95, ymax = 1.15)+
  annotate("text", x = 1, y = 1, label = "B", size = 6, hjust = 1, vjust = 1, fontface = "bold")

plot_C <- create_cloaking_plot_jsd(df = cloaked_metrics, metric_col = 'irank_jsd', ymetriclabel = 'JSD of i-rank', my_comparisons = my_comparisons, sigtext = "p < 0.05 between data samples with the same cloaking parameters, expect when comparing the regular samples cloaked at five and ten significant locations") +
  annotation_custom(grob = grid::rectGrob(gp = grid::gpar(fill = "white", col = "black", lwd = 1)), xmin = 0, xmax = 1.3, ymin = 0.95, ymax = 1.15)+
  annotate("text", x = 1, y = 1, label = "C", size = 6, hjust = 1, vjust = 1, fontface = "bold")+ 
  scale_fill_manual(
    values = c("10_Beijing" = "#01665e", "10_Auckland" = "#8c510a", "10_GeolifeAll" = "#762a83", 
               "5_Beijing" = "#5ab4ac", "5_Auckland" = "#d8b365", "5_GeolifeAll" = "#af8dc3",
               "2_Beijing" = "#c7eae5", "2_Auckland" = "#f6e8c3", "2_GeolifeAll" = "#e7d4e8"),
    labels = c("10_GeolifeAll" = "regular intercity level (10)", "10_Auckland" = "irregular city level (10)", "10_Beijing" = "regular city level (10)",
               "5_GeolifeAll" = "regular intercity level (5)", "5_Auckland" = "irregular city level (5)", "5_Beijing" = "regular city level (5)",
               "2_GeolifeAll" = "regular intercity level (2)", "2_Auckland" = "irregular city level (2)", "2_Beijing" = "regular city level (2)")
  )


# Combine the plots
jsd_combined_plot <- (plot_A / plot_B / plot_C) + plot_layout(heights = c(1, 1, 1))  # Equal height for all plots
jsd_combined_plot

# Save the combined plot as a PNG or PDF, set the appropriate dimensions for A4 landscape
ggsave("boxplots/sigBetweenSamples/svgs/bxplt_JSD_duration_sig.svg", plot = jsd_combined_plot, 
       width = 11.7,    # A4 width in inches (297 mm) / 9.6929134, # to fill a 24.6cm A4 landscape with 2.54 margins --> makes plot to short
       height = 8.3,    # A4 height in inches (210 mm) / 5.51181, # 14 cm
       units = "in",    # Specify units as inches
       dpi = 600)       # Resolution for better quality





#%% boxplots for information loss and traj length change
# remove outliers so that there is more room for median labels
whisker_limits <- cloaked_metrics %>%
  group_by(cloaking_method_sample) %>%
  summarise(
    q1 = quantile(.data[["uid_n_point_id_chng_per"]], 0.25, na.rm = TRUE),
    q3 = quantile(.data[["uid_n_point_id_chng_per"]], 0.75, na.rm = TRUE),
    iqr = q3 - q1,
    lower_whisker_limit = q1 - 1.5 * iqr,
    upper_whisker_limit = q3 + 1.5 * iqr,
    min_whisker_value = min(.data[["uid_n_point_id_chng_per"]][.data[["uid_n_point_id_chng_per"]] >= (q1 - 1.5 * iqr)], na.rm = TRUE),
    max_whisker_value = max(.data[["uid_n_point_id_chng_per"]][.data[["uid_n_point_id_chng_per"]] <= (q3 + 1.5 * iqr)], na.rm = TRUE),
    .groups = "drop"
  )

whisker_limits
max_max_whisker <- max(whisker_limits$max_whisker_value, na.rm = TRUE)
max_max_whisker <- ceiling(max_max_whisker / 100) * 100
max_max_whisker

min_whisker_value <- min(whisker_limits$min_whisker_value, na.rm = TRUE)
min_whisker_value <- round(min_whisker_value)
min_whisker_value

#cloaked_metrics$uid_n_point_id_chng_per <- cloaked_metrics$uid_n_point_id_chng_per * -1
plot_A_il <- create_cloaking_plot_basic(df=cloaked_metrics, metric_col='uid_n_point_id_chng_per', ymetriclabel='Information loss (%)', my_comparisons=my_comparisons, show_outliers = FALSE,
                                        y_limit = 110, median_label_position = 0.9) +
    theme(legend.position = "none", axis.title.x = element_blank()) +
  scale_x_discrete(labels = NULL) +
  annotation_custom(grob = grid::rectGrob(gp = grid::gpar(fill = "white", col = "black", lwd = 1)), xmin = 0, xmax = 1.5, ymin = 105, ymax = 120)+
  annotate("text", x = 1.25, y = 110, label = "A", size = 6, hjust = 1, vjust = .5, fontface = "bold")
plot_A_il



#cloaked_metrics$u_dist_km_chng_per <- cloaked_metrics$u_dist_km_chng_per * -1
whisker_limits <- cloaked_metrics %>%
  group_by(cloaking_method_sample) %>%
  summarise(
    q1 = quantile(.data[["u_dist_km_chng_per"]], 0.25, na.rm = TRUE),
    q3 = quantile(.data[["u_dist_km_chng_per"]], 0.75, na.rm = TRUE),
    iqr = q3 - q1,
    lower_whisker_limit = q1 - 1.5 * iqr,
    upper_whisker_limit = q3 + 1.5 * iqr,
    min_whisker_value = min(.data[["u_dist_km_chng_per"]][.data[["u_dist_km_chng_per"]] >= (q1 - 1.5 * iqr)], na.rm = TRUE),
    max_whisker_value = max(.data[["u_dist_km_chng_per"]][.data[["u_dist_km_chng_per"]] <= (q3 + 1.5 * iqr)], na.rm = TRUE),
    .groups = "drop"
  )

whisker_limits
max_max_whisker <- max(whisker_limits$max_whisker_value, na.rm = TRUE)
#max_max_whisker <- ceiling(max_max_whisker / 100) * 100
max_max_whisker

min_whisker_value <- min(whisker_limits$min_whisker_value, na.rm = TRUE)
min_whisker_value <- round(min_whisker_value)
min_whisker_value

plot_B_tc <- create_cloaking_plot_basic(df=cloaked_metrics, metric_col='u_dist_km_chng_per', ymetriclabel='Decrease in distance recorded (%)', my_comparisons=my_comparisons, show_outliers = FALSE, 
                                        y_limit = 60, median_label_position = 0.9) +
  annotation_custom(grob = grid::rectGrob(gp = grid::gpar(fill = "white", col = "black", lwd = 1)), xmin = 0, xmax = 1.5, ymin = 58, ymax = 105)+
  annotate("text", x = 1.25, y = 60, label = "B", size = 6, hjust = 1, vjust = .5, fontface = "bold")+ 
  scale_fill_manual(
    values = c("10_Beijing" = "#01665e", "10_Auckland" = "#8c510a", "10_GeolifeAll" = "#762a83", 
               "5_Beijing" = "#5ab4ac", "5_Auckland" = "#d8b365", "5_GeolifeAll" = "#af8dc3",
               "2_Beijing" = "#c7eae5", "2_Auckland" = "#f6e8c3", "2_GeolifeAll" = "#e7d4e8"),
    labels = c("10_GeolifeAll" = "regular intercity level (10)", "10_Auckland" = "irregular city level (10)", "10_Beijing" = "regular city level (10)",
               "5_GeolifeAll" = "regular intercity level (5)", "5_Auckland" = "irregular city level (5)", "5_Beijing" = "regular city level (5)",
               "2_GeolifeAll" = "regular intercity level (2)", "2_Auckland" = "irregular city level (2)", "2_Beijing" = "regular city level (2)")
  )

plot_B_tc

# Combine the plots
combined_plot_dd <- (plot_A_il / plot_B_tc ) + plot_layout(heights = c(1, 1))  # Equal height for all plots
combined_plot_dd

# Save the combined plot as a PNG or PDF, set the appropriate dimensions for A4 landscape
ggsave("boxplots/sigBetweenSamples/svgs/bxplt_combined_plot_dd.svg", plot = combined_plot_dd, 
       width = 11.7,    # A4 width in inches (297 mm) / 9.6929134, # to fill a 24.6cm A4 landscape with 2.54 margins --> makes plot to short
       height = 8.3,    # A4 height in inches (210 mm) / 5.51181, # 14 cm
       units = "in",    # Specify units as inches
       dpi = 600)       # Resolution for better quality




#%% boxplots for RoG and MCP
whisker_limits <- cloaked_metrics %>%
  group_by(cloaking_method_sample) %>%
  summarise(
    q1 = quantile(.data[["rog_km_raw_chng_per"]], 0.25, na.rm = TRUE),
    q3 = quantile(.data[["rog_km_raw_chng_per"]], 0.75, na.rm = TRUE),
    iqr = q3 - q1,
    lower_whisker_limit = q1 - 1.5 * iqr,
    upper_whisker_limit = q3 + 1.5 * iqr,
    min_whisker_value = min(.data[["rog_km_raw_chng_per"]][.data[["rog_km_raw_chng_per"]] >= (q1 - 1.5 * iqr)], na.rm = TRUE),
    max_whisker_value = max(.data[["rog_km_raw_chng_per"]][.data[["rog_km_raw_chng_per"]] <= (q3 + 1.5 * iqr)], na.rm = TRUE),
    .groups = "drop"
  )

whisker_limits
max_max_whisker <- max(whisker_limits$max_whisker_value, na.rm = TRUE)
max_max_whisker <- ceiling(max_max_whisker / 100) * 100
max_max_whisker

min_whisker_value <- min(whisker_limits$min_whisker_value, na.rm = TRUE)
min_whisker_value <- round(min_whisker_value)
min_whisker_value

plot_A_rog <- create_cloaking_plot_basic(df=cloaked_metrics, metric_col='rog_km_raw_chng_per', ymetriclabel='Change in radius of gyration', my_comparisons=my_comparisons, show_outliers = FALSE,
                                         y_lower = -30, y_limit = 130, median_label_position = 0.9,
                                         sigtext_y = -30) +
  theme(legend.position = "none", axis.title.x = element_blank()) +
  scale_x_discrete(labels = NULL) +
  annotation_custom(grob = grid::rectGrob(gp = grid::gpar(fill = "white", col = "black", lwd = 1)), xmin = 0, xmax = 1.5, ymin = 115, ymax = 150)+
  annotate("text", x = 1.25, y = 115, label = "A", size = 6, hjust = 1, vjust = -1, fontface = "bold")
plot_A_rog



whisker_limits <- cloaked_metrics %>%
  group_by(cloaking_method_sample) %>%
  summarise(
    q1 = quantile(.data[["u_mcp_area_m2_chng_per"]], 0.25, na.rm = TRUE),
    q3 = quantile(.data[["u_mcp_area_m2_chng_per"]], 0.75, na.rm = TRUE),
    iqr = q3 - q1,
    lower_whisker_limit = q1 - 1.5 * iqr,
    upper_whisker_limit = q3 + 1.5 * iqr,
    min_whisker_value = min(.data[["u_mcp_area_m2_chng_per"]][.data[["u_mcp_area_m2_chng_per"]] >= (q1 - 1.5 * iqr)], na.rm = TRUE),
    max_whisker_value = max(.data[["u_mcp_area_m2_chng_per"]][.data[["u_mcp_area_m2_chng_per"]] <= (q3 + 1.5 * iqr)], na.rm = TRUE),
    .groups = "drop"
  )

whisker_limits
max_max_whisker <- max(whisker_limits$max_whisker_value, na.rm = TRUE)
max_max_whisker <- ceiling(max_max_whisker / 100) * 100
max_max_whisker

min_whisker_value <- min(whisker_limits$min_whisker_value, na.rm = TRUE)
min_whisker_value <- round(min_whisker_value)
min_whisker_value

 

plot_B_mcp <- create_cloaking_plot_basic(df=cloaked_metrics, metric_col='u_mcp_area_m2_chng_per', ymetriclabel='Change in size of MCP (%)', my_comparisons=my_comparisons, show_outliers = FALSE, 
                                         y_lower = min_whisker_value, y_limit = max_max_whisker +100, median_label_position = 0.9,
                                         sigtext_y = -90) +
  annotation_custom(grob = grid::rectGrob(gp = grid::gpar(fill = "white", col = "black", lwd = 1)), xmin = 0, xmax = 1.5, ymin = 675, ymax = 750)+
  annotate("text", x = 1.25, y = max_max_whisker+100, label = "B", size = 6, hjust = 1, vjust = .5, fontface = "bold")+ 
  scale_fill_manual(
    values = c("10_Beijing" = "#01665e", "10_Auckland" = "#8c510a", "10_GeolifeAll" = "#762a83", 
               "5_Beijing" = "#5ab4ac", "5_Auckland" = "#d8b365", "5_GeolifeAll" = "#af8dc3",
               "2_Beijing" = "#c7eae5", "2_Auckland" = "#f6e8c3", "2_GeolifeAll" = "#e7d4e8"),
    labels = c("10_GeolifeAll" = "regular intercity level (10)", "10_Auckland" = "irregular city level (10)", "10_Beijing" = "regular city level (10)",
               "5_GeolifeAll" = "regular intercity level (5)", "5_Auckland" = "irregular city level (5)", "5_Beijing" = "regular city level (5)",
               "2_GeolifeAll" = "regular intercity level (2)", "2_Auckland" = "irregular city level (2)", "2_Beijing" = "regular city level (2)")
  )
plot_B_mcp


# Combine the plots
combined_plot_spe <- (plot_A_rog / plot_B_mcp ) + plot_layout(heights = c(1, 1))  # Equal height for all plots
combined_plot_spe

# Save the combined plot as a PNG or PDF, set the appropriate dimensions for A4 landscape
ggsave("boxplots/sigBetweenSamples/svgs/bxplt_combined_plot_spe.svg", plot = combined_plot_spe, 
       width = 11.7,    # A4 width in inches (297 mm) / 9.6929134, # to fill a 24.6cm A4 landscape with 2.54 margins --> makes plot to short
       height = 8.3,    # A4 height in inches (210 mm) / 5.51181, # 14 cm
       units = "in",    # Specify units as inches
       dpi = 600)       # Resolution for better quality





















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

