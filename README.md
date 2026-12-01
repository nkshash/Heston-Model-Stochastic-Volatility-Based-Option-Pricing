# Heston Model | Stochastic Volatility-Based Nifty Option Pricing

## Project description

This project studies European option pricing, starting with the mathematical foundations of stochastic modeling, then using Black–Scholes as a baseline and Heston as a stochastic-volatility model. The goal is to apply and compare these models using NIFTY option data.

## New to these topics?

Start with the theory notes before exploring the code and results:

- [Brownian Motion](docs/Brownian%20Motion.md) — Introduction to Brownian motion and its role in financial models.
- [Geometric Brownian Motion](docs/Geometric%20Brownian%20Motion.md) — How drift and volatility model asset-price movements.
- [Black–Scholes Model](docs/Black%E2%80%93Scholes%20model.md) — European option pricing theory, formulas, and assumptions.
- [Option Greeks](docs/option_geeks.md) — Delta, Gamma, Theta, and Vega as measures of option-price sensitivity.
- [Monte Carlo Option Pricing Theory](docs/Monte%20Carlo%20Option%20Pricing%20Theory.md) — Risk-neutral valuation by simulation and the interpretation of sampling error.
- [Correlated Brownian Motion](docs/Correlated%20Brownian%20Motion.md) — Correlated asset and variance shocks in stochastic-volatility models.
- [Heston Option Pricing](docs/Heston%20Option%20Pricing.md) — Heston stochastic volatility, characteristic functions, and Fourier pricing.
- [Volatility](docs/Volatility.md) — Heston variance dynamics and the implied-volatility surface.

## NIFTY market data and drift inputs

The NIFTY option inputs were collected from NSE historical derivatives data. For each trading date, I downloaded the F&O bhavcopy from the [NSE All Reports page](https://www.nseindia.com/all-reports-derivatives) and selected the NIFTY index option contracts needed for the analysis. The bhavcopy contains end-of-day contract fields such as expiry, strike, option type, close price, volume, and open interest. I matched the option observations by underlying, trade date, expiry, strike, and CE/PE type, and kept the relevant contract prices for the model.

For the underlying and carry inputs, I used NIFTY futures prices and the historical NIFTY 50 dividend-yield series from [NSE Indices Historical Data](https://www.niftyindices.com/reports/historical-data). The [NSE dividend-yield methodology](https://www.nseindia.com/static/products-services/indices-dividend-yield-percent) describes the index yield as an aggregate based on constituent dividends. The historical table reports `Div Yield%`; I converted this percentage into the `bs d` input used in the Black–Scholes calculations as:

```text
d = ln(1 + Div Yield% / 100)
```
For example, a `Div Yield%` of `1.50` gives `d = ln(1 + 1.50/100) = 0.014889`. This is the transformed yield value used in the `bs d` column, rather than the cash dividend amount.

The futures price provides the futures-implied risk-neutral carry, or asset drift, over time to expiry `T`:

```text
μ_futures = ln(F / S) / T
```

where `F` is the NIFTY futures price, `S` is the contemporaneous NIFTY spot index level, and `T` is the year fraction to the futures expiry. With a continuously compounded risk-free rate `r` and the transformed dividend input `d`, cost of carry gives:

```text
F = S × exp((r − d) × T)
μ = r − d = ln(F / S) / T
d = ln(1 + Div Yield% / 100)
```


I therefore used the futures/spot relationship to estimate the risk-neutral drift and the transformed historical NIFTY dividend yield as the dividend input; `r − d` is the equivalent risk-neutral drift when using the rate and dividend-yield inputs directly. Keep dates and expiries aligned across the spot, futures, rate, dividend yield, and option observations. Futures carry can also reflect market frictions and discrete dividend expectations, so it is an implied estimate for that maturity rather than a forecast of the index's real-world return.

### Data sources

- [NSE F&O reports and historical bhavcopy downloads](https://www.nseindia.com/all-reports-derivatives)
- [NSE Indices historical index data, including dividend yield](https://www.niftyindices.com/reports/historical-data)
- [NSE Indices dividend-yield methodology](https://www.nseindia.com/static/products-services/indices-dividend-yield-percent)
- [NSE NIFTY 50 underlying information](https://www.nseindia.com/static/products-services/equity-derivatives-underlying-information-nifty-50)

## Heston Model Fit and Results

### Theory

The Heston model describes the underlying price \(S_t\) and its instantaneous variance \(v_t\) under a risk-neutral measure:

\[
 dS_t = (r-q)S_t\,dt + \sqrt{v_t}S_t\,dW_t^{S},\qquad
 dv_t = \kappa(\theta-v_t)\,dt + \sigma\sqrt{v_t}\,dW_t^{v},
\]

where the Brownian shocks have correlation \(\rho\). The parameters are `v0` (initial variance), `kappa` (variance mean-reversion speed), `theta` (long-run variance), `sigma` (volatility of variance), and `rho` (price/variance correlation). Option values are computed from the Heston characteristic function using Fourier integration; puts are obtained using put-call parity. The implied-volatility reports invert the resulting Heston prices through Black–Scholes.

The script calibrates the five parameters to training option quotes by bounded nonlinear least squares. Its objective uses price residuals divided by spot. The saved daily MAE and RMSE are in option-price points, and bias is model price minus market price.

### Code

The fit implementation is [Heston_Model_Fit.py](result/heston_reports/Heston_Model_Fit.py). It uses NumPy, pandas, SciPy, PyTorch, and Plotly. PyTorch represents complex-valued Fourier calculations as CPU tensors and prices batches of option quotes efficiently; gradients are not used. SciPy `least_squares` adjusts the five Heston parameters to minimize the spot-normalized pricing residuals within specified bounds. The script reads `./data/test.csv` for calibration and `./data/validate.csv` for held-out validation. It tries ten initial parameter guesses and keeps the candidate with the lowest calibration cost.

The source script writes its reports to a `results` directory beside itself and writes the two validation CSVs to its current working directory. The supplied artifacts are in `result/heston_reports/` in this project.

### Results

Open these local report URLs from the project folder:

- [Call implied-volatility surface]([./results/Implied%20Volatility_ce_by_heston.html](https://nkshash.github.io/Heston-Model-Stochastic-Volatility-Based-Option-Pricing/results/Implied%20Volatility_ce_by_heston.html))
- [Put implied-volatility surface]([./results/Implied%20Volatility_pe_by_heston.html](https://nkshash.github.io/Heston-Model-Stochastic-Volatility-Based-Option-Pricing/results/Implied%20Volatility_pe_by_heston.html))
- [Call market vs. Heston validation plot]([./results/validation_ce_market_vs_heston.html](https://nkshash.github.io/Heston-Model-Stochastic-Volatility-Based-Option-Pricing/results/validation_ce_market_vs_heston.html))
- [Put market vs. Heston validation plot]([./results/validation_pe_market_vs_heston.html](https://nkshash.github.io/Heston-Model-Stochastic-Volatility-Based-Option-Pricing/results/validation_pe_market_vs_heston.html))

The supporting tables are [daily fit parameters and calibration errors](results/heston_reports/daily_heston_fit_results.csv), [supplied validation error summary](results/heston_reports/validation_option_error_summary.csv), and [supplied per-option validation valuations](results/heston_reports/validation_option_valuation.csv). The `daily_option_error_summary.csv` and `daily_option_valuation.csv` files are separate artifacts with blank model-price/error fields; the numerical validation analysis below uses the supplied `validation_*.csv` files.

### Error Analysis

#### Calibration errors and plots

The fit-results table contains 56 dates (2026-08-31 through 2026-11-19), with 52 successful optimizer runs and 4 that reached the 100-evaluation limit. Across dates, the mean daily MAE is **8.03 points** (median **7.20**) and mean daily RMSE is **11.84 points** (median **11.19**). Mean signed bias is **−0.58 points**, indicating slight average underpricing; individual dates vary substantially, with MAE from **3.47 to 20.33** and RMSE from **4.61 to 26.28** points. These are unweighted averages of daily calibration metrics, not pooled quote-level errors.

The CE and PE market-vs-Heston plots compare model prices with market prices against a 45-degree equality line. Points close to the line indicate smaller errors; points above it indicate overpricing, and points below it indicate underpricing. This visual pattern is consistent with the negative aggregate bias in the supplied validation data, while the plots can help locate outliers and systematic differences across price levels.

#### Valuation errors

The supplied validation valuation file contains **3,178 quotes** across five dates (2026-11-20 to 2026-11-27). Pooling quote-level errors gives an overall **MAE of 11.81 points**, **RMSE of 16.93 points**, **bias of −5.42 points**, and **median absolute error of 7.47 points**. Since `error = model_price − market_price`, the negative bias indicates average underpricing.

| Option | Quotes | MAE (points) | RMSE (points) | Bias (points) |
| --- | ---: | ---: | ---: | ---: |
| Calls (CE) | 1,441 | 14.74 | 19.69 | −4.85 |
| Puts (PE) | 1,737 | 9.38 | 14.25 | −5.88 |
| All | 3,178 | 11.81 | 16.93 | −5.42 |

Calls have the larger average absolute and squared errors; both option types have negative average bias. Daily errors vary: call MAE ranges from 10.17 to 19.70 points, while put MAE ranges from 5.21 to 18.15 points. The separate `daily_option_valuation.csv` and `daily_option_error_summary.csv` artifacts remain blank in their model/error columns; the numerical validation metrics above come from the supplied `validation_option_valuation.csv` and `validation_option_error_summary.csv` files.

