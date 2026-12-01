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
