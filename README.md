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

## Heston stochastic-volatility model

### Theory


The Heston model allows both the asset price and its instantaneous variance to change randomly:

```text
dSₜ = (r − q)Sₜ dt + √vₜ Sₜ dW₁
dvₜ = κ(θ − vₜ)dt + ξ√vₜ dW₂
dW₁ dW₂ = ρdt
```

`Sₜ` is the asset price and `vₜ` is instantaneous variance; instantaneous volatility is `√vₜ`. The parameters are the risk-free rate `r`, continuous dividend yield `q`, mean-reversion speed `κ`, long-run variance `θ`, volatility of variance `ξ` (vol-of-vol), and correlation `ρ` between the asset and variance shocks. Under risk-neutral pricing, the asset drift is `r − q`. Negative `ρ` links falling asset-price shocks with rising variance shocks, a feature often used to represent equity-market leverage effects.

The script calibrates the five parameters to training option quotes by bounded nonlinear least squares. Its objective uses price residuals divided by spot. The saved daily MAE and RMSE are in option-price points, and bias is model price minus market price.

### Code

The fit implementation is [Heston_Model_Fit.py](result/heston_reports/Heston_Model_Fit.py). It uses NumPy, pandas, SciPy, PyTorch, and Plotly. PyTorch represents complex-valued Fourier calculations as CPU tensors and prices batches of option quotes efficiently; gradients are not used. SciPy `least_squares` adjusts the five Heston parameters to minimize the spot-normalized pricing residuals within specified bounds. The script reads `./data/test.csv` for calibration and `./data/validate.csv` for held-out validation. It tries ten initial parameter guesses and keeps the candidate with the lowest calibration cost.

The source script writes its reports to a `results` directory beside itself and writes the two validation CSVs to its current working directory. The supplied artifacts are in `result/heston_reports/` in this project.


#### Heston Characteristic Function and Scalar Pricer

This note explains the `heston_cf` and `heston_price` functions used to calculate European option prices under the Heston stochastic-volatility model.

#### 1. Model theory

Under the risk-neutral measure, the underlying price $\(S_t\)$ and instantaneous variance $\(v_t\)$ are modeled as

$[
dS_t = (r-q)S_t\,dt + \sqrt{v_t}S_t\,dW_t^S,
\qquad
dv_t = \kappa(\theta-v_t)\,dt + \sigma\sqrt{v_t}\,dW_t^v,
\]$

with correlated Brownian shocks

$[
dW_t^S\,dW_t^v = \rho\,dt.
\]$

Here, $\(r\)$ is the continuously compounded risk-free rate, $\(q\)$ is the continuous dividend yield, and the parameter vector is

$[
(v_0,\kappa,\theta,\sigma,\rho),
\]$

where $\(v_0\)$ is the initial variance, $\(\kappa\)$ is the speed at which variance reverts toward its long-run level, $\(\theta\)$, $\(\sigma\)$ is the volatility of variance, and $\(\rho\)$ is the correlation between the price and variance shocks. The input `T` is time to expiry in years.

#### 2. `heston_cf`: characteristic function

The characteristic function of the log price at expiry is

$\[
\phi(u) = \mathbb{E}\!\left[e^{iu\log S_T}\right],
\]$

where \(u\) can be real or complex. The Heston model has a closed-form expression

$\[
\phi(u) = \exp\!\left(C(u,T) + D(u,T)v_0\right).
\]$

The function calculates this expression and returns a complex value (or a complex NumPy array if `u` is an array):

```python
def heston_cf(u, S, T, r, q, params):
    v0, kappa, theta, sigma, rho = params
    u = np.asarray(u, dtype=complex)

    iu = 1j * u
    b = kappa - rho * sigma * iu
    d = np.sqrt(b**2 + sigma**2 * (u**2 + iu))

    # Select the square-root branch used in the characteristic function.
    d = np.where(d.real < 0, -d, d)

    g = (b - d) / (b + d)
    exp_dt = np.exp(-d * T)

    C = (
        iu * (np.log(S) + (r - q) * T)
        + (kappa * theta / sigma**2)
        * ((b - d) * T - 2 * np.log((1 - g * exp_dt) / (1 - g)))
    )

    D = (
        (b - d) / sigma**2
        * (1 - exp_dt) / (1 - g * exp_dt)
    )

    return np.exp(C + D * v0)
```

#### Meaning of the calculations

- `iu = 1j * u` forms $\(iu\)$, the Fourier argument used in the characteristic function.
- `b` and `d` are intermediate terms derived from the variance dynamics and the correlation $\(\rho\)$. `d` contains a complex square root.
- The sign adjustment on `d` chooses a consistent square-root branch. This matters because complex logarithms and square roots are multivalued; inconsistent branches can create discontinuities or unstable prices.
- `g` and `exp_dt` are intermediate terms used to express the time-dependent solution compactly.
- `C` contains the deterministic log-spot and risk-neutral carry $\((r-q)T\)$, together with the long-run variance contribution.
- `D * v0` captures how the starting variance affects the distribution of the log price at expiry.
- The final exponential is the characteristic function value $\(\phi(u)\)$.

`heston_cf(-1j, S, T, r, q, params)` evaluates the function at \(u=-i\). Since $\(e^{(-i)i\log S_T}=S_T\)$, this value is the risk-neutral expected terminal spot, $\(\mathbb{E}[S_T]\)$, used to normalize the first Fourier probability below.

### 3. `heston_price`: Fourier price of a call or put

The scalar pricer uses the Heston characteristic function and the Fourier representation of European option prices. It first computes two risk-neutral probabilities:
$$
P_1 = \frac{1}{2} + \frac{1}{\pi}\int_0^\infty
\mathrm{Re}\left[
\frac{e^{-iu\log K}\phi(u-i)}{iu\,\phi(-i)}
\right]\.du
$$

$$
P_2 = \frac{1}{2} + \frac{1}{\pi}\int_0^\infty
\mathrm{Re}\left[
\frac{e^{-iu\log K}\phi(u)}{iu}
\right]\.du
$$


Here, $K$ is the strike. $P_2$ is associated with the risk-neutral probability of finishing above the strike; $P_1$ is the corresponding probability under the share-price-weighted measure. The call price is then

$$C = S e^{-qT}P_1 - K e^{-rT}P_2$$

The function's implementation is:

```python
def heston_price(S, K, T, r, q, option_type, params):
    def integrand_p2(u):
        if abs(u) < 1e-12:
            return 0.0
        phi = heston_cf(u, S, T, r, q, params)
        return np.real(np.exp(-1j * u * np.log(K)) * phi / (1j * u))

    phi_minus_i = heston_cf(-1j, S, T, r, q, params)

    def integrand_p1(u):
        if abs(u) < 1e-12:
            return 0.0
        phi = heston_cf(u - 1j, S, T, r, q, params)
        return np.real(
            np.exp(-1j * u * np.log(K)) * phi / (1j * u * phi_minus_i)
        )

    integral_p1, _ = quad(integrand_p1, 0, np.inf, limit=300)
    integral_p2, _ = quad(integrand_p2, 0, np.inf, limit=300)

    p1 = 0.5 + integral_p1 / np.pi
    p2 = 0.5 + integral_p2 / np.pi

    call = S * np.exp(-q * T) * p1 - K * np.exp(-r * T) * p2

    if option_type == "CE":
        return call
    elif option_type == "PE":
        return call - S * np.exp(-q * T) + K * np.exp(-r * T)
    else:
        raise ValueError("option_type must be 'CE' or 'PE'")
```

#### Step-by-step

1. `integrand_p2` evaluates the real-valued Fourier integrand for \(P_2\). `integrand_p1` evaluates the integrand for \(P_1\), shifting the characteristic-function argument from \(u\) to \(u-i\) and dividing by `phi_minus_i`.
2. At \(u=0\), the displayed integrands have a denominator `1j * u`. The limiting values are handled analytically by the probability formula's \(1/2\) term, so the code returns `0.0` for values extremely close to zero to avoid division by zero.
3. `scipy.integrate.quad` numerically integrates each real-valued integrand over \([0,\infty)\). `limit=300` sets the maximum number of adaptive subdivisions; the returned integration error estimates are ignored in this implementation.
4. Dividing each integral by \(\pi\) and adding \(1/2\) gives `p1` and `p2`.
5. The call formula discounts the expected stock and strike cash flows at the dividend yield and risk-free rate, respectively.
6. For a put (`"PE"`), the function applies put-call parity:

   $[
   P = C - S e^{-qT} + K e^{-rT}.
   \]$

7. Any option label other than `"CE"` or `"PE"` raises a `ValueError`.

#### 4. Inputs and numerical considerations

| Input | Meaning | Expected form |
| --- | --- | --- |
| `S` | Current underlying spot price | Positive scalar |
| `K` | Option strike price | Positive scalar |
| `T` | Time to expiry | Nonnegative years; positive for the Fourier calculation |
| `r` | Continuously compounded risk-free rate | Annual decimal rate |
| `q` | Continuous dividend yield | Annual decimal yield |
| `option_type` | Contract side | `"CE"` for call or `"PE"` for put |
| `params` | Heston parameters | `(v0, kappa, theta, sigma, rho)` |

The code expects positive `S`, `K`, and model parameters with `sigma > 0`. The calibration script supplies bounded parameter values. Rates must use the same annual convention as `T` in years. Fourier integration is numerical, so results can depend on integration accuracy and parameter regimes. In particular, the code does not inspect or report the error estimates returned by `quad`; high-accuracy applications should monitor those estimates and compare prices with independent checks such as put-call parity and no-arbitrage bounds.


### Results

Open these local report URLs from the project folder:

- [Call implied-volatility surface](https://nkshash.github.io/Heston-Model-Stochastic-Volatility-Based-Option-Pricing/results/Implied%20Volatility_ce_by_heston.html)
- [Put implied-volatility surface](https://nkshash.github.io/Heston-Model-Stochastic-Volatility-Based-Option-Pricing/results/Implied%20Volatility_pe_by_heston.html)
- [Call market vs. Heston validation plot](https://nkshash.github.io/Heston-Model-Stochastic-Volatility-Based-Option-Pricing/results/validation_ce_market_vs_heston.html)
- [Put market vs. Heston validation plot](https://nkshash.github.io/Heston-Model-Stochastic-Volatility-Based-Option-Pricing/results/validation_pe_market_vs_heston.html)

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

