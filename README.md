# Nifty Option Pricing: Black–Scholes and Heston Stochastic Volatility Models

## Project description

This project is all about pricing European options. It starts with the math behind stochastic modeling, uses Black–Scholes as a simple baseline, and then moves on to Heston, which lets volatility move randomly. The end goal is to put both models to work on real NIFTY option data and see how they compare.

## New to these topics?

If these ideas are new to you, don't worry. I'd suggest reading the theory notes first, before diving into the code and results:

- [Brownian Motion](docs/Brownian%20Motion.md) — Introduction to Brownian motion and its role in financial models.
- [Geometric Brownian Motion](docs/Geometric%20Brownian%20Motion.md) — How drift and volatility model asset-price movements.
- [Black–Scholes Model](docs/Black%E2%80%93Scholes%20model.md) — European option pricing theory, formulas, and assumptions.
- [Option Greeks](docs/option_geeks.md) — Delta, Gamma, Theta, and Vega as measures of option-price sensitivity.
- [Monte Carlo Option Pricing Theory](docs/Monte%20Carlo%20Option%20Pricing%20Theory.md) — Risk-neutral valuation by simulation and the interpretation of sampling error.
- [Correlated Brownian Motion](docs/Correlated%20Brownian%20Motion.md) — Correlated asset and variance shocks in stochastic-volatility models.
- [Heston Option Pricing](docs/Heston%20Option%20Pricing.md) — Heston stochastic volatility, characteristic functions, and Fourier pricing.
- [Volatility](docs/Volatility.md) — Heston variance dynamics and the implied-volatility surface.

## NIFTY market data and drift inputs

I collected the NIFTY option inputs from NSE's historical derivatives data. For each trading date, I downloaded the F&O bhavcopy from the [NSE All Reports page](https://www.nseindia.com/all-reports-derivatives) and picked out the NIFTY index option contracts I needed. The bhavcopy gives end-of-day details for each contract, such as expiry, strike, option type, close price, volume, and open interest. I matched the option observations by underlying, trade date, expiry, strike, and CE/PE type, and kept the relevant contract prices for the model.

I used the NSE **settle price** as the market option price in both calibration and validation.

I built the rate and carry inputs in two ways and report results for both. Both start from the same futures-implied drift, so the forward is identical. Only the split into `r` and `d` differs.

### Futures-implied drift (both methods)

Futures data files:

- [23 November 2026 futures](data/FUTIDX_NIFTY_29-Aug-2026_TO_29-Nov-2026_23_nov.csv)
- [29 December 2026 futures](data/FUTIDX_NIFTY_29-Aug-2026_TO_29-Nov-2026_29_dec.csv)

```text
drift = ln(F / S) / T
F = S × exp((r − d) × T),  so  drift = r − d
```

`F` is the NIFTY futures settle price, `S` is the underlying value, and `T` is calendar days to the **futures** expiry divided by 365. Each option expiry takes its drift from one futures contract:

| Option expiry | Futures used for drift | 
|---|---|
| 17 Nov and 23 Nov 2026 | 23 November futures |
| 1, 8, 15 and 22 Dec 2026 | 29 December futures |
| 29 Dec 2026, trade dates 31 Aug to 29 Sep | 23 November futures |
| 29 Dec 2026, trade dates from 30 Sep | 29 December futures |

Using one contract's drift for another expiry assumes the annualised carry is the same across those maturities. This is a simplification.

### Method A: dividend yield and futures-implied rate



Dividend yield file: [NIFTY 50 dividend yield](data/NIFTY%2050-yield-29-05-2026-to-29-11-2026.csv)

The dividend input comes from the historical NIFTY 50 `Div Yield%` series on [NSE Indices Historical Data](https://www.niftyindices.com/reports/historical-data):

```text
d = ln(1 + Div Yield% / 100)
r = drift + d
```

For example, a yield of `1.50%` gives `d = 0.014889`. Here `r` is a futures-implied rate, not a money-market risk-free rate. It can be negative, especially near expiry, because a small futures basis is magnified when annualised (the lowest value is about −10.6%).

### Method B: T-bill rate and implied carry

```text
r = ln(1 + y × 91/365) × 365/91
d = r − drift
```

`y` is the 3-month T-bill rate (as a decimal) for the trading date. Dates without a quote use the latest earlier one (8 November uses 6 November). Here `d` is an **implied carry yield**: it reflects dividends and the futures basis, and the NSE dividend yield is not used. It ranges from about −2.9% to 10.7% in training and reaches 17.7% in validation.

T-bill rate file: [3-month T-bill rates](data/t-bill.csv), source: [FBIL](https://www.fbil.org.in/#/home)

| | Method A | Method B |
|---|---|---|
| Training file | [`data/test.csv`](data/test.csv) | [`data/train_tbill.csv`](data/Train_tbill.csv) |
| Validation file | [`data/validate.csv`](data/validate.csv) | [`data/validate_tbill.csv`](data/validate_tbill.csv) |

Training data: 13,707 quotes, 31 August to 19 November 2026, expiries 17 November to 29 December 2026. Validation data: 3,178 quotes, 20 to 27 November 2026.

### Data sources

- [NSE F&O reports and historical bhavcopy downloads](https://www.nseindia.com/all-reports-derivatives)
- [NSE Indices historical index data, including dividend yield](https://www.niftyindices.com/reports/historical-data)
- [NSE Indices dividend-yield methodology](https://www.nseindia.com/static/products-services/indices-dividend-yield-percent)
- [NSE NIFTY 50 underlying information](https://www.nseindia.com/static/products-services/equity-derivatives-underlying-information-nifty-50)
- [FBIL (T-bill benchmark rates)](https://www.fbil.org.in/#/home)


## Method Comparison (validation, 3,178 quotes)

MAE, RMSE and bias are in option-price points. Bias is model price minus market price.

| Model | Method | Option type | MAE | RMSE | Bias |
|---|---|---|---:|---:|---:|
| Heston | A | CE | 14.74 | 19.69 | −4.85 |
| Heston | A | PE | 9.38 | 14.25 | −5.88 |
| Heston | A | **All** | **11.81** | **16.93** | **−5.42** |
| Heston | B | CE | 14.71 | 19.67 | −4.75 |
| Heston | B | PE | 9.29 | 14.05 | −5.79 |
| Heston | B | **All** | **11.75** | **16.83** | **−5.32** |
| Black–Scholes | A | CE | 20.73 | 27.50 | −17.39 |
| Black–Scholes | A | PE | 23.54 | 31.16 | −23.01 |
| Black–Scholes | A | **All** | **22.27** | **29.56** | **−20.46** |
| Black–Scholes | B | CE | 20.98 | 27.81 | −17.73 |
| Black–Scholes | B | PE | 23.79 | 31.51 | −23.26 |
| Black–Scholes | B | **All** | **22.52** | **29.89** | **−20.75** |

Heston's median absolute error is 7.47 points under Method A and 7.46 under Method B. The differences between methods are small, as expected with an unchanged forward.

Heston parameters under Method B are approximately `v0 = 0.0258`, `kappa = 5.06`, `theta = 0.0057`, `sigma = 0.621`, `rho = −0.382`, with a training cost of 0.0076941 from each of the ten starting points. The Feller condition (`2 × kappa × theta ≥ sigma²`) is not satisfied.

**Method A output files:**
 
- [`validation_option_valuation.csv`](results/validation_option_valuation.csv) - Quote-level market prices, model prices, and pricing errors.
- [`validation_option_error_summary.csv`](results/validation_option_error_summary.csv) - Daily and aggregate valuation error metrics.

**Method B output files:**
 
- [`validation_option_valuation_updated.csv`](results/validation_option_valuation_updated.csv) - Quote-level market prices, model prices, and pricing errors.
- [`validation_option_error_summary_updated.csv`](results/validation_option_error_summary_updated.csv) - Daily and aggregate valuation error metrics.

> **Note:** Unless stated otherwise, the detailed tables, charts and surfaces below use Method A. Overall validation errors for Methods A and B differ only slightly.

## Heston stochastic-volatility model

### Theory


The big idea behind Heston is that both the asset price and its instantaneous variance are allowed to change randomly:

```text
dSₜ = (r − q)Sₜ dt + √vₜ Sₜ dW₁
dvₜ = κ(θ − vₜ)dt + ξ√vₜ dW₂
dW₁ dW₂ = ρdt
```

Here, `Sₜ` is the asset price and `vₜ` is the instantaneous variance (so the instantaneous volatility is `√vₜ`). The parameters are the risk-free rate `r`, continuous dividend yield `q`, mean-reversion speed `κ`, long-run variance `θ`, volatility of variance `ξ` (vol-of-vol), and the correlation `ρ` between the asset and variance shocks. Under risk-neutral pricing, the asset drift is `r − q`. A negative `ρ` means that falling asset-price shocks tend to come with rising variance shocks, which is often used to capture the leverage effect seen in equity markets.

The script calibrates the five parameters to the training option quotes using bounded nonlinear least squares, with price residuals divided by spot as the objective. The saved daily MAE and RMSE are in option-price points, and bias means model price minus market price.

## Implementation code

You'll find the fitting code in [Heston_Model_Fit.py](Heston_Model_Fit.py). It uses NumPy, pandas, SciPy, PyTorch, and Plotly. PyTorch handles the complex-valued Fourier calculations as CPU tensors and prices batches of option quotes efficiently (we don't use gradients). SciPy's `least_squares` then adjusts the five Heston parameters, within set bounds, to shrink the spot-normalized pricing residuals. The script reads its calibration and validation files from the paths set in the code; point these to the files for Method A or Method B. It tries ten different initial parameter guesses and keeps whichever ends up with the lowest calibration cost.

When you run the source script, it writes its reports to a `results` directory beside itself and saves the two validation CSVs to your current working directory. All the result files supplied with this project are in the `results/` folder.


## Heston Characteristic Function and Scalar Pricer

> **A note on notation:** we write the Heston volatility of variance as $\xi$ (xi) and keep $\sigma$ for the Black–Scholes volatility, following a notation commonly used in the research literature, so the two are never confused. In the Heston code, the variable named `sigma` is this same $\xi$.

This section walks through the `heston_cf` and `heston_price` functions, which calculate European option prices under the Heston stochastic-volatility model.

### 1. Model theory

Under the risk-neutral measure, we model the underlying price $S_t$ and instantaneous variance $v_t$ as

$$
dS_t = (r-q)S_t\,dt + \sqrt{v_t}S_t\,dW_t^S,
\qquad
dv_t = \kappa(\theta-v_t)\,dt + \xi\sqrt{v_t}\,dW_t^v,
$$

where the two Brownian shocks are correlated:

$$
dW_t^S\,dW_t^v = \rho\,dt.
$$

Here, $r$ is the continuously compounded risk-free rate, $q$ is the continuous dividend yield, and the parameter vector is

$$
(v_0,\kappa,\theta,\xi,\rho),
$$

where $v_0$ is the initial variance, $\kappa$ is how quickly variance gets pulled back toward its long-run level, $\theta$ is that long-run level, $\xi$ is the volatility of variance, and $\rho$ is the correlation between the price and variance shocks. The input `T` is the time to expiry in years.

### 2. `heston_cf`: characteristic function

The characteristic function of the log price at expiry is defined as

$$
\phi(u) = \mathbb{E}\!\left[e^{iu\log S_T}\right],
$$

where $u$ can be real or complex. The nice thing about Heston is that this has a closed-form expression:

$$
\phi(u) = \exp\!\left(C(u,T) + D(u,T)v_0\right).
$$

The function evaluates this expression and returns a complex value (or a complex NumPy array if `u` is an array):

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

- `iu = 1j * u` forms $iu$, the Fourier argument used in the characteristic function.
- `b` and `d` are helper terms that come from the variance dynamics and the correlation $\rho$. Note that `d` involves a complex square root.
- The sign adjustment on `d` picks a consistent square-root branch. This really matters: complex logarithms and square roots are multivalued, and mixing branches can cause jumps or unstable prices.
- `g` and `exp_dt` are more helper terms that let us write the time-dependent solution compactly.
- `C` holds the deterministic log-spot and risk-neutral carry $(r-q)T$, along with the long-run variance contribution.
- `D * v0` captures how the starting variance shapes the distribution of the log price at expiry.
- Finally, the exponential gives us the characteristic function value $\phi(u)$.

A handy detail: calling `heston_cf(-1j, S, T, r, q, params)` evaluates the function at $u=-i$. Since $e^{(-i)i\log S_T}=S_T$, this gives the risk-neutral expected terminal spot, $\mathbb{E}[S_T]$, which we use to normalize the first Fourier probability below.

### 3. `heston_price`: Fourier price of a call or put

The scalar pricer combines the Heston characteristic function with the Fourier representation of European option prices. First, it computes two risk-neutral probabilities:

$$
P_1 = \frac{1}{2} + \frac{1}{\pi}
\int_0^\infty
\Re \left[
\frac{e^{-iu\ln K}\phi(u-i)}
{iu\phi(-i)}
\right] \, du
$$

$$
P_2 = \frac{1}{2} + \frac{1}{\pi}
\int_0^\infty
\Re \left[
\frac{e^{-iu\ln K}\phi(u)}
{iu}
\right] \, du
$$


Here, $K$ is the strike. You can think of $P_2$ as the risk-neutral probability of finishing above the strike, while $P_1$ is the matching probability under the share-price-weighted measure. The call price is then

$$C = S e^{-qT}P_1 - K e^{-rT}P_2$$

Here's how that looks in code:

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

1. `integrand_p2` evaluates the real-valued Fourier integrand for $P_2$. `integrand_p1` does the same for $P_1$, but shifts the characteristic-function argument from $u$ to $u-i$ and divides by `phi_minus_i`.
2. At $u=0$, both integrands have `1j * u` in the denominator. The limiting values are handled analytically by the $1/2$ term in the probability formula, so the code simply returns `0.0` for values extremely close to zero to avoid dividing by zero.
3. `scipy.integrate.quad` numerically integrates each real-valued integrand over $[0,\infty)$. `limit=300` caps the number of adaptive subdivisions. The integration error estimates it returns are ignored here.
4. Dividing each integral by $\pi$ and adding $1/2$ gives us `p1` and `p2`.
5. The call formula discounts the expected stock cash flow at the dividend yield and the strike cash flow at the risk-free rate.
6. For a put (`"PE"`), the function uses put-call parity:

   $$
   P = C - S e^{-qT} + K e^{-rT}.
   $$

7. If the option label is anything other than `"CE"` or `"PE"`, the function raises a `ValueError`.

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

The code expects positive `S`, `K`, and model parameters, with `sigma > 0`. The calibration script supplies bounded parameter values. Rates need to use the same annual convention as `T` in years. Because the Fourier integration is numerical, results can depend on integration accuracy and the parameter regime. In particular, the code doesn't inspect or report the error estimates from `quad`, so if you need high accuracy, keep an eye on those and cross-check prices against put-call parity and no-arbitrage bounds.

## Batched Heston Pricing with PyTorch

Here we look at `heston_cf_batch` and `heston_prices_batch`, which evaluate Heston characteristic functions and option prices for many contracts at once. This is really useful during calibration, since the optimizer keeps asking for model prices across a large set of market quotes.

#### Why batching?

Calibration is where the pricing cost adds up:

- **Many repeated pricings.** The optimizer reprices the full training set every time it tries a new set of parameters, and it also needs extra evaluations to estimate derivatives numerically.
- **Ten starting points.** This work is repeated for each of the ten starts, with `max_nfev=100` for each one.
- **A heavy calculation per quote.** Every option price needs the characteristic function evaluated across 1024 quadrature nodes.
- **Less looping in Python.** Instead of integrating one quote at a time, PyTorch broadcasting prices a whole group of quotes together as tensor operations.
- **Controlled memory use.** Quotes are processed in groups of at most 256, so each main intermediate tensor stays at about 256 × 1024 values rather than growing with the size of the dataset.

#### 1. Theory: Heston characteristic function

Under the risk-neutral measure, the underlying price and instantaneous variance follow

$$
dS_t = (r-q)S_t\,dt + \sqrt{v_t}S_t\,dW_t^S,
\qquad
dv_t = \kappa(\theta-v_t)\,dt + \xi\sqrt{v_t}\,dW_t^v,
$$

with correlation $dW_t^S dW_t^v = \rho\,dt$. The parameters are the initial variance $v_0$, mean-reversion speed $\kappa$, long-run variance $\theta$, volatility of variance $\xi$, and price/variance correlation $\rho$.

The characteristic function of log spot at expiry is

$$
\phi(u;S,T,r,q) = \mathbb{E}\left[e^{iu\log S_T}\right]
                  = \exp\left(C(u,T) + D(u,T)v_0\right).
$$

The code computes this closed-form expression. In the code, `r` is the risk-free rate, `d` is the dividend yield (called `q` in the equations), and `time` is the time to expiry in years.

#### 2. `heston_cf_batch`: vectorized characteristic function

```python
def heston_cf_batch(u, spot, time, r, d, params):
    v0, kappa, theta, sigma, rho = params

    u = u.to(torch.complex128)
    iu = 1j * u
    drift = r - d

    b = kappa - rho * sigma * iu
    root = torch.sqrt(b**2 + sigma**2 * (u**2 + iu))
    root = torch.where(root.real < 0, -root, root)

    g = (b - root) / (b + root)
    exp_dt = torch.exp(-root * time)

    C = (
        iu * (torch.log(spot) + drift * time)
        + (kappa * theta / sigma**2)
        * ((b - root) * time - 2 * torch.log((1 - g * exp_dt) / (1 - g)))
    )

    D = (
        (b - root) / sigma**2
        * (1 - exp_dt) / (1 - g * exp_dt)
    )

    return torch.exp(C + D * v0)
```

#### What it calculates

- `u` is converted to complex double precision (`complex128`), because both the Fourier argument and the characteristic-function values are complex.
- `drift = r - d` is the risk-neutral carry rate once the dividend yield is taken out.
- `b` and `root` are helper terms in the analytic Heston solution. The root is complex, and the `torch.where` step picks the branch with a nonnegative real part to keep the formula consistent.
- `g` and `exp_dt` are intermediate quantities that express the time dependence compactly.
- `C` includes the initial spot and risk-neutral carry, plus a term driven by the long-run variance dynamics.
- `D` is the coefficient that multiplies the initial variance `v0`.
- The function returns $\phi(u)=\exp(C+Dv_0)$ for every broadcast combination of inputs.

PyTorch broadcasting is what makes this work in batches. For example, a spot tensor of shape `(B, 1)` and a Fourier-frequency tensor of shape `(1, N)` combine into calculations of shape `(B, N)`: one row per quote and one column per frequency node. Here, `B` is the number of quotes in a batch and `N` is the number of quadrature nodes.

#### 3. Fourier pricing theory

For each quote, the call price comes from two Fourier probabilities:

$$
P_1 = \frac{1}{2} + \frac{1}{\pi}
\int_0^\infty
\Re \left[
\frac{e^{-iu\ln K}\phi(u-i)}
{iu\phi(-i)}
\right] \, du
$$

$$
P_2 = \frac{1}{2} + \frac{1}{\pi}
\int_0^\infty
\Re \left[
\frac{e^{-iu\ln K}\phi(u)}
{iu}
\right] \, du
$$

Then

$$
C = S e^{-qT}P_1 - K e^{-rT}P_2,
\qquad
P = C - S e^{-qT} + K e^{-rT}.
$$

The second expression is just put-call parity. In the implementation, `d` stands for $q$, `time` for $T$, and `strike` for $K$.

#### 4. `heston_prices_batch`: batch Fourier pricer

```python
@torch.no_grad()
def heston_prices_batch(spot, strike, time, r, d, option_type, params):
    spot = torch.as_tensor(spot, dtype=torch.float64, device=device)
    strike = torch.as_tensor(strike, dtype=torch.float64, device=device)
    time = torch.as_tensor(time, dtype=torch.float64, device=device)
    r = torch.as_tensor(r, dtype=torch.float64, device=device)
    d = torch.as_tensor(d, dtype=torch.float64, device=device)
    params = torch.as_tensor(params, dtype=torch.float64, device=device)

    if r.ndim == 0:
        r = r.expand_as(spot)
    if d.ndim == 0:
        d = d.expand_as(spot)

    S, K = spot[:, None], strike[:, None]
    T = time[:, None]
    rate, dividend = r[:, None], d[:, None]

    u = u_nodes[None, :].to(torch.complex128)
    weights = u_weights[None, :]

    phi2 = heston_cf_batch(u, S, T, rate, dividend, params)
    phi1 = heston_cf_batch(u - 1j, S, T, rate, dividend, params)

    u_minus_i = torch.full(
        (len(spot), 1), -1j, dtype=torch.complex128, device=device
    )
    phi_minus_i = heston_cf_batch(
        u_minus_i, S, T, rate, dividend, params
    )

    phase = torch.exp(-1j * u * torch.log(K))
    denominator = 1j * u

    p2 = 0.5 + torch.sum(
        weights * torch.real(phase * phi2 / denominator), dim=1
    ) / np.pi

    p1 = 0.5 + torch.sum(
        weights * torch.real(
            phase * phi1 / (denominator * phi_minus_i)
        ), dim=1
    ) / np.pi

    call = (
        spot * torch.exp(-d * time) * p1
        - strike * torch.exp(-r * time) * p2
    )
    put = call - spot * torch.exp(-d * time) + strike * torch.exp(-r * time)

    is_call = torch.as_tensor(
        np.char.upper(np.char.strip(np.asarray(option_type).astype(str))) == "CE",
        dtype=torch.bool,
        device=torch.device("cpu"),
    )

    return torch.where(is_call, call, put)
```

#### Step-by-step details

1. **Prepare inputs.** Spot, strike, time, rates, dividend yields, and parameters are all converted to `float64` tensors on `device`, which is set to CPU here.
2. **Expand shared rates.** If `r` or `d` is a single number, `expand_as(spot)` logically repeats it for every quote. That way you can pass either one rate/yield for the whole batch or one per quote.
3. **Add broadcast dimensions.** `spot[:, None]`, `strike[:, None]`, and `time[:, None]` become `(B, 1)`. The precomputed `u_nodes[None, :]` and `u_weights[None, :]` have shape `(1, N)`. Broadcasting turns these into `(B, N)` calculations without any Python loop over quotes.
4. **Evaluate characteristic functions.** `phi2` uses $u$ for $P_2$, `phi1` uses $u-i$ for $P_1$, and `phi_minus_i` evaluates at $-i$ once per quote to normalize $P_1$.
5. **Build the strike phase.** `phase` is $e^{-iu\log K}$ for each quote and frequency, and `denominator` is $iu$.
6. **Approximate the integrals.** `torch.real` takes the real part the Fourier formulas need. Multiplying by `weights` and summing over `dim=1` performs the quadrature for every quote. The nodes and weights are precomputed Gauss-Legendre values mapped from $[-1,1]$ to the finite interval $[0, u_{\max}]$; in the supplied script, $u_{\max}=1000$ with 1024 nodes. Keep in mind this is a numerical approximation of an infinite integral.
7. **Calculate call and put values.** The discounted call formula uses the computed `p1` and `p2`, and put values follow from put-call parity.
8. **Select option type.** The Boolean `is_call` mask is true for labels equal to `CE` (after trimming whitespace and uppercasing). `torch.where` picks call prices for those and put prices for everything else. The function expects only `CE` and `PE`, and it won't raise an error for an unrecognized label.

`@torch.no_grad()` switches off PyTorch autograd while the function runs. Since the prices go to SciPy's optimizer, which estimates derivatives numerically, building a PyTorch gradient graph would just waste memory.

#### 5. Inputs and assumptions

| Argument | Meaning | Expected form |
| --- | --- | --- |
| `spot` | Underlying spot prices | Positive array/tensor of length `B` |
| `strike` | Strike prices | Positive array/tensor of length `B` |
| `time` | Time to expiry | Array/tensor of length `B`, in years |
| `r` | Continuously compounded risk-free rates | Scalar or length `B` |
| `d` | Continuous dividend yields | Scalar or length `B` |
| `option_type` | Option side | Length `B`, containing `CE` or `PE` |
| `params` | Heston parameters | `(v0, kappa, theta, sigma, rho)` |

The implementation assumes positive spot and strike, valid Heston parameters (especially `sigma > 0`), matching batch lengths, and annual rates that line up with time in years. Because it cuts the integral off at `u_max` and uses a finite number of nodes, pricing accuracy depends on the quadrature range and resolution. In this setup, the function returns CPU tensors.

## Heston Residuals and Multi-Start Calibration

Here's how the calibration code compares Heston prices with market quotes, and why it runs the optimizer from ten different starting parameter sets.

#### 1. Calibration objective

The parameter vector we're fitting is

$$
\boldsymbol{p} = (v_0,\kappa,\theta,\xi,\rho).
$$

For each quote $i$, the code computes a model price $V_i(\boldsymbol{p})$, compares it with the market price $M_i$, and returns the spot-normalized residual

$$
e_i(\boldsymbol{p}) = \frac{V_i(\boldsymbol{p})-M_i}{S_i},
$$

where $S_i$ is the underlying spot for that quote. SciPy's least-squares optimizer minimizes the sum of squared residuals (reported as half the sum of squares):

$$
\frac{1}{2}\sum_i e_i(\boldsymbol{p})^2.
$$

Dividing by spot scales each pricing error relative to the underlying level, which helps stop quotes at higher spot levels from dominating just because their prices are bigger. Note that this isn't the same as a percentage error relative to the option price: a one-point error is scaled by spot, not by the option premium.

#### 2. `residuals_torch`: price quotes and return residuals

```python
def residuals_torch(params, indices, batch_size=256):
    indices = np.asarray(indices, dtype=int)
    predicted = np.empty(len(indices), dtype=np.float64)

    for start_i in range(0, len(indices), batch_size):
        batch_idx = indices[start_i:start_i + batch_size]

        predicted[start_i:start_i + batch_size] = heston_prices_batch(
            spot_price[batch_idx],
            strike_price[batch_idx],
            time_to_expiry[batch_idx],
            r[batch_idx],
            divident[batch_idx],
            option_type[batch_idx],
            params,
        ).numpy()

    return (
        predicted - option_price[indices]
    ) / spot_price[indices]
```

#### What happens in this function

1. `indices` picks which market quotes to use. It's converted to an integer NumPy array so it indexes the quote data consistently.
2. `predicted` sets aside space for one model price per selected quote.
3. The `for` loop splits the selected quotes into groups of at most 256. Each group goes to `heston_prices_batch`, which prices calls and puts together using vectorized PyTorch calculations.
4. `.numpy()` copies the resulting CPU tensor values into the NumPy output array. Here the pricing function uses CPU tensors with gradient tracking turned off, which plays nicely with SciPy's NumPy-based optimizer.
5. The function returns predicted minus market prices, divided quote by quote by spot. SciPy expects a vector of residuals (not a single objective value) and builds its least-squares cost from it.

`train_indices = np.arange(len(option_price))` creates indices for every training quote, so each optimizer evaluation fits the parameters against the full training set.

#### 3. Parameter bounds and starting values

```python
starts = [
    [0.02566766, 4.88090911, 0.00627658, 0.63915124, -0.37427817],
    [0.04,       1.5,        0.04,       0.5,        -0.6],
    [0.02,       3.0,        0.02,       0.8,        -0.3],
    [0.05,       4.0,        0.05,       0.6,        -0.4],
    [0.01,       0.5,        0.01,       0.25,       -0.8],
    [0.08,       5.0,        0.02,       1.2,        -0.2],
    [0.03,       8.0,        0.015,      0.9,        -0.7],
    [0.06,       2.5,        0.08,       1.5,        -0.5],
    [0.015,      0.8,        0.005,      0.3,        -0.9],
    [0.10,       7.0,        0.04,       2.0,        -0.35],
]

lower = [1e-4, 0.01, 1e-4, 0.01, -0.99]
upper = [1.0, 10.0, 1.0, 3.0, 0.0]
```

Each row in `starts` is one initial guess, in the same order as the parameter vector `(v0, kappa, theta, sigma, rho)`. The `lower` and `upper` lists set the allowed range for each parameter. In particular, the bounds keep the variance-related parameters positive and keep the correlation negative or zero.

#### 4. Why try ten different starting points?

The Heston calibration objective is nonlinear in all five parameters, and different combinations of variance level, mean reversion, variance volatility, and correlation can sometimes produce very similar option prices. That means a local least-squares solver can land on different answers depending on where it starts.

The ten starting guesses give us a deterministic multi-start search:

- They begin in different regions of the allowed parameter ranges.
- They let the optimizer explore several plausible parameter combinations instead of betting on a single guess.
- Picking the candidate with the smallest residual cost makes the result less sensitive to an unlucky starting point.
- Because the values are fixed in the script, every run uses the same starting points, which makes results easier to reproduce.

To be clear, ten starts is a practical rule of thumb, not a guarantee of finding the global minimum. It also adds runtime, since each start runs its own optimization.

#### 5. Run SciPy least squares for each start

```python
candidates = []

for i, start_i in enumerate(starts, 1):
    candidate = least_squares(
        residuals_torch,
        x0=start_i,
        args=(train_indices,),
        bounds=(lower, upper),
        x_scale="jac",
        max_nfev=100,
        verbose=0,
    )
    candidates.append(candidate)

best_fit = min(candidates, key=lambda result: result.cost)
```

- `residuals_torch` is the residual function SciPy will minimize.
- `x0=start_i` supplies the current starting parameter vector.
- `args=(train_indices,)` passes the training row indices to the residual function on every evaluation.
- `bounds=(lower, upper)` stops the optimizer from stepping outside the specified parameter ranges.
- `x_scale="jac"` scales parameter steps using the Jacobian, so parameters on very different numerical scales are handled more sensibly.
- `max_nfev=100` limits the number of residual-function evaluations for each start. It applies per optimization, not as a shared total across all ten.
- `verbose=0` keeps SciPy's own iteration output quiet, while the surrounding code prints each candidate's cost and status.
- `min(..., key=lambda result: result.cost)` picks the candidate with the smallest least-squares cost.

One thing to watch: the code picks the lowest-cost candidate even if its `success` flag is false. So it's worth reviewing the status, message, and evaluation count along with the cost. If the best run stopped at `max_nfev`, you may need a higher evaluation limit or a closer look at the calibration. Ten starts improve coverage, but they don't replace checking convergence, parameter bounds, fit errors, or held-out validation results.

## Results

You can open these report URLs to explore the results:

- [Call implied-volatility surface](https://nkshash.github.io/Heston-Model-Stochastic-Volatility-Based-Option-Pricing/results/Implied%20Volatility_ce_by_heston.html)
- [Put implied-volatility surface](https://nkshash.github.io/Heston-Model-Stochastic-Volatility-Based-Option-Pricing/results/Implied%20Volatility_pe_by_heston.html)
- [Call market vs. Heston validation plot](https://nkshash.github.io/Heston-Model-Stochastic-Volatility-Based-Option-Pricing/results/validation_ce_market_vs_heston.html)
- [Put market vs. Heston validation plot](https://nkshash.github.io/Heston-Model-Stochastic-Volatility-Based-Option-Pricing/results/validation_pe_market_vs_heston.html)

### Validation Results: Market Prices vs Heston Model Predictions

#### Validation Puts: Market vs Heston Prediction

![Validation Puts](results/validation-puts-market-vs-heston-predict.png)

This scatter plot compares the observed **market put-option prices** with the **Heston model predictions** for the validation dataset.

**Interpretation**

- The dashed diagonal line is the ideal case, where the model price matches the market price exactly.
- Each blue point is a single option contract.
- Points **above the diagonal** mean Heston is overpricing the option: its predicted price is higher than the market price.
- Points **below the diagonal** mean Heston is underpricing it: the predicted price is lower than the market price.
- The closer a point is to the diagonal, the smaller the pricing error.
- Most observations sit very close to the diagonal, showing strong agreement between market prices and model values.
- The small deviations reflect pricing errors from things like market frictions, shifting volatility expectations, liquidity effects, and calibration imperfections.
- The cluster of points near the origin suggests that many validation contracts have relatively low premiums.
- Even for pricier puts above 4,000 points, the model still tracks market prices reasonably well.

**Key Takeaway**

Overall, Heston fits put prices well across the validation dataset, with fairly limited scatter around the perfect-fit line. This matches the lower aggregate validation errors for puts shown in the error analysis section.



#### Validation Calls: Market vs Heston Prediction

![Validation Calls](results/validation-calls-market-vs-heston-predic.png)

This figure compares observed **market call-option prices** with the corresponding **Heston model predictions**.

**Interpretation**

- Just like the put plot, the dashed diagonal line represents perfect pricing.
- Points **above the diagonal** mean Heston is overpricing the option: its predicted price is higher than the market price.
- Points **below the diagonal** mean Heston is underpricing it: the predicted price is lower than the market price.
- The closer a point is to the diagonal, the smaller the pricing error.
- Most observations cluster around the diagonal, so the model captures the overall relationship between market and theoretical prices well.
- Compared with puts, call predictions are a bit more spread out around the 45-degree line.
- A few contracts show more noticeable deviations, particularly in the medium-to-high premium range.
- The scatter widens somewhat as option value rises, suggesting more pricing uncertainty for expensive contracts.

**Key Takeaway**

Heston captures the broad behaviour of call prices, but its validation errors are generally larger than for puts. What we see in the plot lines up with the numbers: calls have higher MAE and RMSE in the error analysis section.

### Implied Volatility Surface Analysis

#### Heston Put Implied Volatility Surface (27-Nov-2026)

![Heston Put IV Surface](results/heston-put-implied-volatility-surface.png)

This 3D surface shows the implied volatility structure produced by the calibrated Heston model for put options on **27-Nov-2026**, plotted against both moneyness and time to expiry.

##### Axes

- **X-axis:** Moneyness $(K/S_0 - 1)\%$
- **Y-axis:** Days to expiry
- **Z-axis:** Implied volatility (%)

##### Interpretation

- Implied volatility is highest for deep out-of-the-money puts (negative moneyness).
- It gradually falls as strikes move toward and above the spot price.
- The surface slopes clearly downward from negative to positive moneyness, which points to a volatility skew.
- Short-dated options vary more across strikes than longer-dated ones.
- Across the observed strike-expiry combinations, implied volatility ranges from roughly **13% to 22%**.

##### Market Significance

Higher implied volatility on lower-strike puts reflects the market's willingness to pay a premium for downside protection. It's a common sight in equity-index option markets, often called the **equity volatility skew** or **crash-risk premium**.

##### Key Takeaway

The calibrated Heston model reproduces the negatively sloped volatility surface typically seen for index puts, capturing both the strike dependence and the term-structure effects.


#### Heston Call Implied Volatility Surface (27-Nov-2026)

![Heston Call IV Surface](results/heston-call-implied-volatility-surface.png)

This figure shows the implied volatility surface produced by the calibrated Heston model for call options on **27-Nov-2026**.

##### Axes

- **X-axis:** Moneyness $(K/S_0 - 1)\%$
- **Y-axis:** Days to expiry
- **Z-axis:** Implied volatility (%)

##### Interpretation

- Implied volatility falls as moneyness rises, giving a skew similar to the one we saw for puts.
- The highest volatility shows up at lower strikes, while higher strikes have lower implied volatility.
- The surface stays smooth across maturities, reflecting the continuous variance dynamics of the Heston stochastic-volatility process.
- Volatility ranges between about **13% and 22%**, consistent with the put surface.
- Longer-dated contracts have a flatter profile, meaning strike sensitivity fades as maturity increases.

##### Market Significance

The downward slope suggests that market participants see more uncertainty and risk in downside moves than upside ones. Heston captures this asymmetry through its stochastic variance process and the correlation between asset returns and volatility.

##### Key Takeaway

The call surface shows that the calibrated model captures both the volatility skew and the maturity structure seen in option markets, giving realistic implied-volatility estimates across a wide range of strikes and expiries.



#### Overall Surface Analysis

Looking at both surfaces together, we see several features that are typical of equity-index derivatives markets:

1. **Volatility Skew**
   - Lower strikes come with higher implied volatilities.
   - Higher strikes show lower implied volatilities.

2. **Term Structure of Volatility**
   - Short-dated options show stronger strike-dependent volatility effects.
   - Longer maturities tend to have smoother, flatter volatility profiles.

3. **Smooth Surface Behaviour**
   - There are no abrupt jumps or arbitrage-like distortions visible.
   - The calibrated Heston parameters produce stable volatility surfaces across all maturity buckets.

4. **Consistency Between Calls and Puts**
   - Both surfaces have similar shapes and volatility ranges.
   - This suggests the calibration produces a coherent risk-neutral volatility structure.

## Error Analysis

### Calibration errors and plots

The fit-results table covers 56 dates (2026-08-31 through 2026-11-19). The optimizer succeeded on 52 of them, while 4 hit the 100-evaluation limit. Across dates, the mean daily MAE is **8.03 points** (median **7.20**) and the mean daily RMSE is **11.84 points** (median **11.19**). The mean signed bias is **−0.58 points**, so there's slight underpricing on average. Individual dates vary quite a bit, though, with MAE ranging from **3.47 to 20.33** and RMSE from **4.61 to 26.28** points. Note that these are unweighted averages of daily calibration metrics, not pooled quote-level errors.

The CE and PE market-vs-Heston plots compare model and market prices against a 45-degree equality line. Points near the line have small errors, points above it are overpriced, and points below it are underpriced. The visual pattern fits with the negative aggregate bias in the supplied validation data, and the plots are also handy for spotting outliers and systematic differences across price levels.

## Valuation Errors
 
The validation dataset has **3,178 option quotes** spanning **20-Nov-2026 to 27-Nov-2026**. Pooling quote-level pricing errors across all dates gives an overall **Mean Absolute Error (MAE) of 11.81 points**, **Root Mean Squared Error (RMSE) of 16.93 points**, **bias of −5.42 points**, and **Median Absolute Error of 7.47 points**. Since

$$
\text{Error} = \text{Model Price} - \text{Market Price}
$$

the negative bias tells us that, on average, the model priced options below what the market did during the validation period.

| Option Type | Quotes | MAE (pts) | RMSE (pts) | Bias (pts) |
|------------|--------:|----------:|-----------:|-----------:|
| Calls (CE) | 1,441 | 14.74 | 19.69 | -4.85 |
| Puts (PE) | 1,737 | 9.38 | 14.25 | -5.88 |
| **All Options** | **3,178** | **11.81** | **16.93** | **-5.42** |

Puts come out ahead here, with lower pricing errors than calls. The higher MAE and RMSE for calls mean their model and market prices are more spread apart. Both option types have a negative average bias, pointing to a tendency to underprice in this sample. Daily errors also swing quite a bit between sessions, with call MAE ranging from **10.17 to 19.70 points** and put MAE from **5.21 to 18.15 points**, which shows how sensitive the model is to changing market conditions and volatility regimes.
 
### Validation Artifacts
 
The validation process generated these CSV files:
 
- [`validation_option_valuation.csv`](results/validation_option_valuation.csv) - Quote-level market prices, model prices, and pricing errors.
- [`validation_option_error_summary.csv`](results/validation_option_error_summary.csv) - Daily and aggregate valuation error metrics.


### Validation Charts and Results
![validation_error_analysis.png](./results/validation_error_analysis.png)
 
These charts tell us a bit more about how the model behaves:
 
#### 1. Actual vs Model Valuation
 
This chart plots model-predicted option prices against observed market prices.
 
**Key observations:**
 
- Points closer to the 45° reference line mean more accurate pricing.
- The more spread there is around the line, the larger the valuation error.
- Calls are more scattered than puts, in line with their higher MAE and RMSE.
 
#### 2. Error Distribution
 
The pricing-error histogram shows how errors are spread across all contracts.
 
**Key observations:**
 
- The distribution leans toward negative values.
- Most errors are bunched near zero, so performance is acceptable for the majority of quotes.
- The negative skew backs up the systematic underpricing seen in the overall bias of **−5.42 points**.
 
#### 3. Daily Error Trends
 
The MAE and RMSE trend plots show how performance changed across the validation dates.

#####**Key observations:**
 
- Error levels vary a lot from one trading session to the next.
- The highest-error days line up with periods of significant market volatility.
- Large index moves on **23-Nov-2026** and **25-Nov-2026** contributed to higher valuation errors.
 
#### 4. Option-Type Error Comparison
 
The plots grouped by option type show that:
 
- Calls contribute disproportionately to the total model error.
- Put valuations stay relatively stable across dates.
- Further calibration of the volatility assumptions might improve call pricing.

### Market Context Behind the Largest Error Days

> **Note:** this part is based on theoretical research from published market commentary (see Market Sources below). These explanations give likely context for the larger errors; the model itself doesn't test them.

#### 1. What Happened on 23 November 2026? (Morning Rally Followed by Sharp Sell-Off)
 
One of the biggest error spikes came on **23-Nov-2026**, when the Nifty 50 made a dramatic intraday U-turn. The index opened strongly near **25,929**, briefly approached the **26,000** mark, then sold off sharply and closed about **1.75% lower**.
 
A few things contributed to the move:
 
1. **Profit Booking Near Record Highs**
- After a rally of roughly 10% over the previous month, investors booked profits around the psychologically important 26,000 resistance level.
 
2. **Weak Global Technology Sentiment**
- Weakness in global technology and semiconductor stocks, especially in the US, spilled over into Indian equities and dampened risk appetite.
 
3. **Expiry-Related Volatility**
- With the monthly derivatives expiry shifted forward because of a market holiday, traders adjusted positions aggressively, adding to intraday volatility.
 
4. **Banking and Metals Under Pressure**
- Heavy selling in major banking and metal stocks dragged on the index and sped up the afternoon decline.
 
#### Impact on Model Performance

When implied volatility, order flow, and sentiment change this quickly, valuation models struggle to keep up right away. That's why we saw larger pricing deviations in this session.
 

#### 2. Why Did Nifty Surge on 25 November 2026? (+469.60 Points)
 
After the 23-Nov sell-off and the market holiday that followed, trading resumed on **25-Nov-2026**, and the Nifty rallied about **469.6 points (+1.85%)**, winning back most of the earlier losses.
 
**Several things helped drive the rebound:**
 
1. **Sustained Foreign Institutional Investor (FII) Buying**
- Continued foreign inflows gave Indian equities strong support despite the earlier correction.
 
2. **Declining Crude Oil Prices**
- Falling crude prices eased worries about inflation, corporate margins, and India's import bill.
 
3. **Stronger Rupee and Positive Global Follow-Through**
- Better global risk sentiment and a stronger rupee gave domestic equities another boost.
 
4. **Aggressive Bargain Hunting**
- Investors picked up large-cap names that had been heavily sold the previous session, particularly in Financials, FMCG, Pharma, and IT.
 
5. **Sector and Capital Rotation**
- As global tech stocks weakened, some international money rotated toward India's broader domestic-growth and financial sectors.
 
#### Impact on Model Performance

The sharp rebound set off a rapid repricing of option premiums and volatility expectations. Sudden directional moves like this often push up short-term valuation errors, because market-implied volatility adjusts faster than models calibrated on historical data.

### Market Sources

- https://www.indmoney.com/blog/stocks/why-indian-stock-market-fell
- https://timesofindia.indiatimes.com/business/india-business/why-is-stock-market-crashing-today-bse-sensex-nifty50-down-on-november-23-2026-top-reasons-explained
- https://in.investing.com/indices/s-p-cnx-nifty-historical-data
- https://breakingtrade.com/blog/stock-market-today-23-november-2026
- https://www.niftytrader.in/markets/fo-buildup-report-nov-25-nifty-jumps-470/

## Black–Scholes Fitting

To see how Heston really stacks up, we also fit a Black–Scholes model on [test.csv](data/test.csv) and compare their pricing performance. This fit uses a single volatility value, $\sigma$, held fixed across the whole sample. For background, see [Black–Scholes](docs/Black%E2%80%93Scholes%20model.md).

We use SciPy's `minimize_scalar` to find the $\sigma$ that minimizes the mean squared pricing error across the test quotes. In other words, it numerically searches for the best value of just one parameter. The optimizer's `x` field is the fitted sigma, and `fun` is the minimized objective value.

The fit gives an annualised sigma of about 13.35% under Method A and 13.31% under Method B. The errors are sizeable, which makes this a clear baseline to compare Heston against.
| **Training metric** | **Method A** | **Method B** |
|---|---:|---:|
| MSE | 1348.33 | 1400.92 |
| RMSE | 36.72 | 37.43 |
| MAE | 25.99 | 26.43 |
| Bias | −9.18 | −9.18 |

## Validation Error Comparison between Heston and Black–Scholes (Method A)

The validation summaries cover 3,178 option quotes across five valuation dates. Bias is model price minus market price, so negative values mean underpricing. MAE and RMSE are in option-price points, and lower is better.

### Heston Model

| **Option Type** | **Quotes** | **MAE (pts)** | **RMSE (pts)** | **Bias (pts)** |
| --------------- | ---------- | ------------- | -------------- | -------------- |
| Calls (CE)       | 1,441      | 14.74         | 19.69          | -4.85           |
| Puts (PE)        | 1,737      | 9.38          | 14.25          | -5.88           |
| **All Options**  | **3,178**  | **11.81**     | **16.93**      | **-5.42**       |

### Black–Scholes Model

| **Option Type** | **Quotes** | **MAE (pts)** | **RMSE (pts)** | **Bias (pts)** |
| --------------- | ---------- | ------------- | -------------- | -------------- |
| Calls (CE)       | 1,441      | 20.73         | 27.50          | -17.39          |
| Puts (PE)        | 1,737      | 23.54         | 31.16          | -23.01          |
| **All Options**  | **3,178**  | **22.27**     | **29.56**      | **-20.46**      |

So Heston comes out ahead: it has lower overall MAE and RMSE, and its bias is closer to zero. It also has lower MAE and RMSE for both calls and puts. Black–Scholes underprices both option types more heavily on average.
If you'd like the day-by-day numbers, check [the Heston validation summary](./results/validation_option_error_summary.csv) and [the Black–Scholes validation summary](./results/bs_validation_option_error_summary.csv). Each one reports quote counts, mean market and model prices, MAE, RMSE, and bias by valuation date and option type.

### Bias
Bias shows which way the average pricing error leans. Below zero means underpricing, and above zero means overpricing.
| CE | PE |
|----|----|
| ![](./results/bias_CE.png) | ![](./results/bias_PE.png) |

Across the plotted dates, Black–Scholes bias is negative for both calls and puts. Heston's bias is generally closer to zero, although for calls on November 20, Black–Scholes is actually closer.

### Mean Absolute Error (MAE)
MAE is the average absolute gap between model and market prices. It shows the typical size of an error, whether the model is over or under.
| CE | PE |
|----|----|
| ![](./results/mae_CE.png) | ![](./results/mae_PE.png) |

Heston has the lower MAE on four of the five call dates and on all five put dates.

### Root Mean Squared Error (RMSE)
RMSE also measures error size, but gives bigger errors more weight, so it's more sensitive to large misses than MAE.
| CE | PE |
|----|----|
| ![](./results/rmse_CE.png) | ![](./results/rmse_PE.png) |

The story is the same as for MAE: Heston has the lower RMSE on four of the five call dates and all five put dates.

## References

### Option Pricing Theory

The option valuation framework in this study builds on the Black-Scholes-Merton (BSM) model for European option pricing. It assumes the underlying asset follows a geometric Brownian motion with constant volatility and a constant risk-free rate. Under these assumptions, we get closed-form solutions for both call and put prices.

**Key References**

1. Black, F., & Scholes, M. (1973). *The pricing of options and corporate liabilities*. Journal of Political Economy, 81(3), 637–654. https://doi.org/10.1086/260062

2. Merton, R. C. (1973). *Theory of rational option pricing*. The Bell Journal of Economics and Management Science, 4(1), 141–183. https://doi.org/10.2307/3003143

3. Hull, J. C. (2022). *Options, Futures, and Other Derivatives* (11th ed.). Pearson Education.

4. Haug, E. G. (2007). *The Complete Guide to Option Pricing Formulas* (2nd ed.). McGraw-Hill.

---

### Model Validation Metrics

I evaluated model performance using standard forecast-error metrics:

- Mean Absolute Error (MAE)
- Root Mean Squared Error (RMSE)
- Median Absolute Error (MedAE)
- Pricing Bias

These metrics are widely used to judge how accurate and robust forecasting and valuation models are.

**Reference**

Hyndman, R. J., & Koehler, A. B. (2006). *Another look at measures of forecast accuracy*. International Journal of Forecasting, 22(4), 679–688. https://doi.org/10.1016/j.ijforecast.2006.03.001

---

### Volatility Modelling and Quantitative Finance

If you want to dig deeper into volatility modelling, derivative pricing, and quantitative finance methods, these are good places to look:

1. Wilmott, P. (2006). *Paul Wilmott on Quantitative Finance* (2nd ed.). John Wiley & Sons.

2. Jäckel, P. (2015). *Let's Be Rational*. John Wiley & Sons.

3. Wilmott, P., Dewynne, J., & Howison, S. (1993). *Option Pricing: Mathematical Models and Computation*. Oxford Financial Press.

---
