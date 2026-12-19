# CDISC 方法输出块清单（原理提炼）

> 来源：cdisc-org/analysis-concepts 39 个方法定义（AC/DC 框架）。
> 仅提炼"方法→应输出哪些结果块"的原理，不照搬官方模型文件。
> 用途：TLF 内容级核验——翻译产物是否生成了 SAS 默认打印的对应块。

## 方法 → 输出块映射

### M.ANCOVA — ANCOVA

- 类别: General Linear Models
- 块 `fit_statistics`: AIC, BIC, minus2LogL, R_squared
- 块 `type3_tests`: SS, df_num, df_den, MS, F_statistic, p_value
- 块 `parameter_estimates`: coefficient, SE, t_statistic, p_value, CI_lower, CI_upper, df
- 块 `ls_means`: estimate, SE, CI_lower, CI_upper, df
- 块 `contrasts`: estimate, SE, CI_lower, CI_upper, t_statistic, p_value, df
- 块 `covariance_parameters`: estimate
- 假设: Independence of observations; Normality of residuals; Homogeneity of regression slopes (if no covariate:fixed_effect interaction)

### M.ANOVA — ANOVA

- 类别: General Linear Models
- 块 `fit_statistics`: R_squared, AIC
- 块 `type3_tests`: SS, df, MS, F_statistic, p_value
- 块 `ls_means`: estimate, SE, CI_lower, CI_upper, df
- 块 `contrasts`: estimate, SE, CI_lower, CI_upper, t_statistic, p_value, df
- 假设: Independence of observations; Normality within groups; Homogeneity of variance

### M.CMH — Cochran-Mantel-Haenszel Test

- 类别: Categorical Data Analysis
- 块 `test_result`: chi_squared, p_value, df
- 块 `association_measures`: odds_ratio, CI_lower, CI_upper
- 块 `homogeneity_test`: chi_squared, p_value, df
- 假设: Independence within strata; Homogeneous odds ratios across strata (for common OR interpretation)

### M.ChiSquaredTest — Chi-squared Test

- 类别: Categorical Data Analysis
- 块 `test_result`: chi_squared, p_value, df
- 假设: Independence of observations; Expected cell counts >= 5

### M.CoefficientOfVariation — Coefficient of Variation

- 类别: Dispersion
- 块 `computed_value`: cv

### M.Count — Count

- 类别: Counting
- 块 `computed_value`: n

### M.CoxPH — Cox Proportional Hazards

- 类别: Survival Models
- 块 `fit_statistics`: minus2LogL, AIC, BIC, concordance
- 块 `global_tests`: chi_squared, p_value, df
- 块 `type3_tests`: chi_squared, p_value, df
- 块 `parameter_estimates`: coefficient, SE, z_statistic, p_value, hazard_ratio, CI_lower, CI_upper
- 块 `hazard_ratio_estimates`: hazard_ratio, CI_lower, CI_upper
- 假设: Proportional hazards; Non-informative censoring; Independence of survival times

### M.CumulativeCount — Cumulative Count

- 类别: Counting
- 块 `computed_value`: cumulative_n, cumulative_pct

### M.CumulativeFrequency — Cumulative Frequency

- 类别: Counting
- 块 `computed_value`: cumulative_n, cumulative_pct

### M.FisherExactTest — Fisher's Exact Test

- 类别: Categorical Data Analysis
- 块 `test_result`: p_value
- 块 `association_measures`: odds_ratio, CI_lower, CI_upper
- 假设: Independence of observations; Fixed marginal totals

### M.Frequency — Frequency

- 类别: Counting
- 块 `computed_value`: frequency, n

### M.GeometricCV — Geometric Coefficient of Variation

- 类别: Dispersion
- 块 `computed_value`: geometric_cv
- 假设: All values must be positive

### M.GeometricMean — Geometric Mean

- 类别: Central Tendency
- 块 `computed_value`: geometric_mean
- 假设: All values must be positive

### M.HarmonicMean — Harmonic Mean

- 类别: Central Tendency
- 块 `computed_value`: harmonic_mean
- 假设: All values must be non-zero

### M.InterquartileRange — Interquartile Range

- 类别: Dispersion
- 块 `computed_value`: iqr

### M.KaplanMeier — Kaplan-Meier Estimator

- 类别: Survival Models
- 块 `event_summary`: n_risk, n_event, n_censored
- 块 `survival_table`: n_risk, n_event, n_censored, survival_prob, SE, CI_lower, CI_upper
- 块 `median_survival`: median, CI_lower, CI_upper
- 块 `landmark_estimates`: survival_prob, SE, CI_lower, CI_upper
- 假设: Non-informative censoring; Independence of survival times

### M.Kurtosis — Kurtosis

- 类别: Shape
- 块 `computed_value`: kurtosis

### M.LogRankTest — Log-rank Test

- 类别: Survival Models
- 块 `test_result`: chi_squared, p_value, df
- 假设: Non-informative censoring; Proportional hazards (for optimal power)

### M.LogisticRegression — Logistic Regression

- 类别: Generalized Linear Models
- 块 `fit_statistics`: AIC, BIC, minus2LogL, concordance
- 块 `type3_tests`: chi_squared, p_value, df
- 块 `parameter_estimates`: coefficient, SE, z_statistic, p_value, CI_lower, CI_upper, odds_ratio
- 块 `odds_ratio_estimates`: odds_ratio, CI_lower, CI_upper
- 假设: Independence of observations; Linear relationship between log-odds and predictors; No multicollinearity

### M.MANOVA — Multivariate Analysis of Variance

- 类别: General Linear Models
- 块 `multivariate_tests`: estimate, F_statistic, p_value, df_num, df_den
- 块 `type3_tests`: F_statistic, p_value, df_num, df_den
- 块 `parameter_estimates`: coefficient, SE, t_statistic, p_value, CI_lower, CI_upper, df
- 假设: Multivariate normality of residuals; Homogeneity of covariance matrices; Independence of observations

### M.MMRM — Mixed Model for Repeated Measures

- 类别: Repeated Measures
- 块 `fit_statistics`: AIC, BIC, minus2LogL
- 块 `type3_tests`: F_statistic, p_value, df_num, df_den
- 块 `parameter_estimates`: coefficient, SE, t_statistic, p_value, CI_lower, CI_upper, df
- 块 `ls_means`: 
- 块 `contrasts`: 
- 块 `covariance_parameters`: estimate, SE
- 假设: Missing at Random (MAR); Multivariate normality of residuals; Correct specification of covariance structure

### M.Maximum — Maximum

- 类别: Extremes
- 块 `computed_value`: max

### M.Mean — Arithmetic Mean

- 类别: Central Tendency
- 块 `computed_value`: mean

### M.Median — Median

- 类别: Central Tendency
- 块 `computed_value`: median

### M.Minimum — Minimum

- 类别: Extremes
- 块 `computed_value`: min

### M.Mode — Mode

- 类别: Central Tendency
- 块 `computed_value`: mode

### M.OneSampleTTest — One-sample t-test

- 类别: General Linear Models
- 块 `test_result`: t_statistic, p_value, df
- 块 `point_estimate`: mean, SE, CI_lower, CI_upper
- 假设: Normality of data (or large sample size); Independence of observations

### M.PairedTTest — Paired t-test

- 类别: General Linear Models
- 块 `test_result`: t_statistic, p_value, df
- 块 `point_estimate`: estimate, SE, CI_lower, CI_upper
- 假设: Differences are normally distributed; Pairs are independent

### M.Percentile — Percentile

- 类别: Quantile
- 块 `computed_value`: percentile

### M.Proportion — Proportion

- 类别: Counting
- 块 `computed_value`: proportion, pct, CI_lower, CI_upper

### M.Quartile — Quartile

- 类别: Quantile
- 块 `computed_value`: Q1, Q3

### M.Range — Range

- 类别: Dispersion
- 块 `computed_value`: range

### M.Skewness — Skewness

- 类别: Shape
- 块 `computed_value`: skewness

### M.StandardDeviation — Standard Deviation

- 类别: Dispersion
- 块 `computed_value`: sd

### M.Sum — Sum

- 类别: Extremes
- 块 `computed_value`: sum

### M.TrimmedMean — Trimmed Mean

- 类别: Central Tendency
- 块 `computed_value`: trimmed_mean

### M.TwoSampleTTest — Two-sample t-test

- 类别: General Linear Models
- 块 `test_result`: t_statistic, p_value, df
- 块 `ls_means`: mean, SE, CI_lower, CI_upper
- 块 `contrasts`: estimate, SE, CI_lower, CI_upper, t_statistic, p_value, df
- 假设: Normality within groups; Independence of observations; Equal variances (if var_equal=true)

### M.Variance — Variance

- 类别: Dispersion
- 块 `computed_value`: variance

### M.WinsorizedMean — Winsorized Mean

- 类别: Central Tendency
- 块 `computed_value`: winsorized_mean
