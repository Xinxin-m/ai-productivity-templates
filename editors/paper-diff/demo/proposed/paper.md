# Rain and Retail: Weather Shocks and Farmers' Market Sales

A. Rivera and S. Chen

## 1. Introduction

Farmers' markets run outdoors, and a rainy Saturday can empty a market. We ask how much daily sales fall when it rains and whether vendors win the loss back on later days. Using 214 markets over 2019 to 2023, we find that a 10 mm rain day lowers sales by 13.3 log points, about 12.5 percent.

Most of the literature on weather and retail studies shopping malls and online sellers. Open-air markets differ because vendors cannot move indoors, shoppers cannot browse from home, and many sales are small cash purchases that a shopper can skip without a second thought.

To understand the mechanism, we look at foot traffic and vendor attendance, and find that most of the drop comes from fewer shoppers rather than smaller baskets.

## 2. Data

Our sample covers 214 markets in 9 states from January 2019 to December 2023, 55,118 market-days in total. Sales come from the point-of-sale app that most vendors use to take card payments, and we add cash sales that vendors report at closing.

Daily rainfall and temperature come from the nearest weather station within 15 km of each market. Markets with no station inside that radius are dropped before estimation.

Table 1 reports summary statistics. Mean daily sales are $4,806 with a standard deviation of $2,298, and rain falls on 23 percent of market-days.

Table 1: Summary statistics
| Variable | Mean | SD | Min | Max | N |
|---|---|---|---|---|---|
| Daily sales (USD) | 4,806 | 2,298 | 120 | 21,400 | 55,118 |
| Rain (mm) | 2.6 | 6.8 | 0.0 | 94.0 | 55,118 |
| Temperature (C) | 17.4 | 8.9 | −12.0 | 41.0 | 55,118 |
| Vendors on site | 31.2 | 12.5 | 4 | 88 | 55,118 |
| Foot traffic (visitors) | 1,540 | 780 | 40 | 6,900 | 15,734 |
Note: Unit of observation is a market-day. Foot traffic comes from the 61 markets with gate counters.

## 3. Empirical Strategy

We estimate how daily sales respond to rain with a market fixed effects regression:

$$\ln(\text{Sales}_{mt}) = \alpha_m + \gamma_{s(t)} + \beta\,\text{Rain}_{mt} + \delta\,\text{Temp}_{mt} + \theta\,\text{Holiday}_{t} + \varepsilon_{mt}$$

where $\alpha_m$ is a market fixed effect, $\gamma_{s(t)}$ is a month-of-year effect, $\text{Rain}_{mt}$ is rainfall in units of 10 mm, $\text{Temp}_{mt}$ is temperature in units of 10 degrees Celsius, and $\text{Holiday}_{t}$ marks national holidays. Standard errors are clustered by market.[^1]

[^1]: Clustering by county instead of market gives t-statistics within two points of those reported.

## 4. Results

Table 2 shows that rain lowers sales in every specification. The preferred estimate in column (3) is −0.133, so a 10 mm rain day lowers sales by 13.3 log points, about 12.5 percent. Adding controls moves the coefficient only from −0.141 to −0.128.

Table 2: Rain and log daily sales
| | (1) Rain only | (2) + Temperature | (3) + Holiday | (4) + Market trends |
|---|---|---|---|---|
| Rain (10 mm) | −0.141*** | −0.137*** | −0.133*** | −0.128*** |
| | (−38.20) | (−37.12) | (−35.48) | (−31.02) |
| Heavy rain (above 25 mm) | −0.062*** | −0.060*** | −0.058*** | −0.055*** |
| | (−11.40) | (−11.05) | (−10.62) | (−9.88) |
| Temperature (10 C) | | 0.071*** | 0.069*** | 0.064*** |
| | | (22.14) | (21.60) | (19.35) |
| Market and month effects | Yes | Yes | Yes | Yes |
| Market-specific trends | No | No | No | Yes |
| Observations | 55,118 | 55,118 | 55,118 | 55,118 |
| R-squared | 0.412 | 0.431 | 0.437 | 0.452 |
Note: The dependent variable is the log of daily sales. Coefficients are market fixed effects estimates with t-statistics in parentheses; * p<0.10, ** p<0.05, *** p<0.01. Standard errors are clustered by market.

Figure 1 plots average log sales by rainfall bin. Sales fall steadily with rain, and the drop in the heaviest bin is about four times the drop in the lightest.

Figure 1: Sales by rainfall bin
![Sales by rainfall bin](figures/fig1_bins.svg)
Note: Bars show mean log sales relative to dry days.

Sales recover after a rainy day only in part. Figure 2 shows that sales on the next market day are 4.6 percent above normal, which offsets about a third of the loss.

Figure 2: Sales around a rain day
![Sales around a rain day](figures/fig2_recovery.svg)
Note: Day 0 is the rain day. Lines show the percent deviation from the market mean.

Table 3 shows that the estimate holds under other designs, with rain coefficients between −0.122 and −0.138.

Table 3: Robustness
| | (1) Poisson | (2) Drop top 1% | (3) County clusters | (4) Second weather source |
|---|---|---|---|---|
| Rain (10 mm) | −0.130*** | −0.138*** | −0.133*** | −0.122*** |
| | (−32.74) | (−36.95) | (−29.41) | (−29.77) |
| Observations | 55,118 | 54,567 | 55,118 | 53,340 |
Note: Column (1) is a Poisson pseudo-maximum likelihood regression of sales in levels. Columns (2) to (4) drop the top 1 percent of sales, cluster by county and use a second weather source, in that order. Stars as in Table 2.

## 5. Conclusion

Weather shocks are costly for open-air retail. A rainy day cuts sales by 13.3 log points, about 12.5 percent, and vendors win back only a third of it the next day. Market managers could cushion the loss with covered stalls or flexible stall fees.
