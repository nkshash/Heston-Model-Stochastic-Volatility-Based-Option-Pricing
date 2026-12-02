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

## Implementation code

The fit implementation is [Heston_Model_Fit.py](result/heston_reports/Heston_Model_Fit.py). It uses NumPy, pandas, SciPy, PyTorch, and Plotly. PyTorch represents complex-valued Fourier calculations as CPU tensors and prices batches of option quotes efficiently; gradients are not used. SciPy `least_squares` adjusts the five Heston parameters to minimize the spot-normalized pricing residuals within specified bounds. The script reads `./data/test.csv` for calibration and `./data/validate.csv` for held-out validation. It tries ten initial parameter guesses and keeps the candidate with the lowest calibration cost.

The source script writes its reports to a `results` directory beside itself and writes the two validation CSVs to its current working directory. The supplied artifacts are in `result/heston_reports/` in this project.


## Heston Characteristic Function and Scalar Pricer

This note explains the `heston_cf` and `heston_price` functions used to calculate European option prices under the Heston stochastic-volatility model.

### 1. Model theory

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

### 2. `heston_cf`: characteristic function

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

## Batched Heston Pricing with PyTorch

This note explains `heston_cf_batch` and `heston_prices_batch`, which evaluate Heston characteristic functions and option prices for many contracts together. Batch pricing is useful during calibration because an optimizer repeatedly needs model prices for a large set of market quotes.

#### 1. Theory: Heston characteristic function

Under the risk-neutral measure, the underlying price and instantaneous variance follow

$$
dS_t = (r-q)S_t\,dt + \sqrt{v_t}S_t\,dW_t^S,
\qquad
dv_t = \kappa(\theta-v_t)\,dt + \sigma\sqrt{v_t}\,dW_t^v,
$$

with correlation $dW_t^S dW_t^v = \rho\,dt$. The parameters are initial variance $v_0$, mean-reversion speed $\kappa$, long-run variance $\theta$, volatility of variance $\sigma$, and price/variance correlation $\rho$.

The characteristic function of log spot at expiry is

$$
\phi(u;S,T,r,q) = \mathbb{E}\left[e^{iu\log S_T}\right]
                  = \exp\left(C(u,T) + D(u,T)v_0\right).
$$

The code computes this closed-form characteristic function. Here `r` is the risk-free rate, `d` is the dividend yield (named `q` in the equations), and `time` is time to expiry in years.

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

- `u` is converted to complex double precision (`complex128`) because the Fourier argument and characteristic-function values are complex.
- `drift = r - d` is the risk-neutral carry rate after the dividend yield is deducted.
- `b` and `root` are intermediate terms in the analytic Heston solution. The root is complex; the `torch.where` step selects the branch whose real part is nonnegative to help keep the formula consistent.
- `g` and `exp_dt` are intermediate quantities used to express the time dependence compactly.
- `C` includes the initial spot and risk-neutral carry, plus a term determined by the long-run variance dynamics.
- `D` is the coefficient multiplying the initial variance `v0`.
- The function returns $\phi(u)=\exp(C+Dv_0)$ for each broadcast combination of inputs.

PyTorch broadcasting is what makes this function batch-oriented. For example, a spot tensor of shape `(B, 1)` and a Fourier-frequency tensor of shape `(1, N)` combine into calculations of shape `(B, N)`: one row per quote and one column per frequency node. `B` is the number of quotes in a batch and `N` is the number of quadrature nodes.

#### 3. Fourier pricing theory

For each quote, the call price is calculated from two Fourier probabilities:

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

The second expression is put-call parity. In the implementation, `d` is used for $q$, `time` for $T$, and `strike` for $K.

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

1. **Prepare inputs.** Spot, strike, time, rates, dividend yields, and parameters are converted to `float64` tensors on `device`. This implementation configures `device` as CPU.
2. **Expand shared rates.** If `r` or `d` is a scalar, `expand_as(spot)` repeats it logically to match each quote. This allows either one rate/yield for the batch or one value per quote.
3. **Add broadcast dimensions.** `spot[:, None]`, `strike[:, None]`, and `time[:, None]` become `(B, 1)`. The precomputed `u_nodes[None, :]` and `u_weights[None, :]` have shape `(1, N)`. Arithmetic broadcasts them to `(B, N)` without a Python loop over quotes.
4. **Evaluate characteristic functions.** `phi2` uses $u$ for $P_2$. `phi1` uses $u-i$ for $P_1$. `phi_minus_i` evaluates at $-i$ once per quote to normalize $P_1$.
5. **Build the strike phase.** `phase` is $e^{-iu\log K}$ for each quote and frequency. `denominator` is $iu$.
6. **Approximate the integrals.** `torch.real` takes the real part required by the Fourier formulas. Multiplication by `weights` and summation over `dim=1` perform the quadrature for every quote. The nodes and weights are precomputed Gauss-Legendre values mapped from $[-1,1]$ to the finite interval $[0, u_{\max}]$; in the supplied script, $u_{\max}=1000$ and there are 1024 nodes. This is a numerical approximation to the infinite integral.
7. **Calculate call and put values.** The discounted call formula uses the computed `p1` and `p2`; put values follow from put-call parity.
8. **Select option type.** The Boolean `is_call` mask is true for labels equal to `CE` after trimming whitespace and converting to uppercase. `torch.where` chooses call prices for those entries and put prices for all other labels. The function expects only `CE` and `PE`; it does not raise an error for an unrecognized label.

`@torch.no_grad()` disables PyTorch autograd while the function runs. The calibration code passes prices to SciPy's optimizer, which estimates derivatives numerically, so a PyTorch gradient graph is unnecessary and would consume extra memory.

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

The implementation assumes positive spot and strike, valid Heston parameters (in particular `sigma > 0`), matching batch lengths, and rates expressed annually to match time in years. Because it truncates the integral at `u_max` and uses a finite number of nodes, pricing accuracy depends on the quadrature range and resolution. The function returns CPU tensors in this configured workflow.

## Heston Residuals and Multi-Start Calibration

This note explains how the calibration code compares Heston prices with market quotes, and why it runs the optimizer from ten different initial parameter sets.

#### 1. Calibration objective

The fitted Heston parameter vector is

$$
\boldsymbol{p} = (v_0,\kappa,\theta,\sigma,\rho).
$$

For quote $i$, the code computes a model price $V_i(\boldsymbol{p})$, compares it with market price $M_i$, and returns the spot-normalized residual

$$
e_i(\boldsymbol{p}) = \frac{V_i(\boldsymbol{p})-M_i}{S_i},
$$

where $S_i$ is the underlying spot for that quote. SciPy's least-squares optimizer minimizes the sum of squared residuals (reported as half the sum of squares):

$$
\frac{1}{2}\sum_i e_i(\boldsymbol{p})^2.
$$

Dividing by spot scales the pricing error relative to the underlying level. It helps prevent quotes at larger spot levels from dominating solely because their prices are larger. It is not the same as percentage error relative to the option price: a one-point error is scaled by spot, not by the market option premium.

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

1. `indices` selects which market quotes to use. It is converted to an integer NumPy array so it can index the quote data consistently.
2. `predicted` allocates space for one model price per selected quote.
3. The `for` loop divides the selected quotes into groups of at most 256. Each group is passed to `heston_prices_batch`, which prices the calls and puts together using vectorized PyTorch calculations.
4. `.numpy()` copies the resulting CPU tensor values into the NumPy output array. In this workflow the pricing function uses CPU tensors and disables gradient tracking, which is compatible with SciPy's NumPy-based optimizer.
5. The function returns predicted minus market prices, divided quote by quote by spot. SciPy expects a residual vector, rather than a single objective value, and builds its least-squares cost from this vector.

`train_indices = np.arange(len(option_price))` creates indices for every training quote, so every optimizer evaluation fits the parameters against the full training set.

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

Each row in `starts` is one initial guess in the same order as the parameter vector `(v0, kappa, theta, sigma, rho)`. The lower and upper lists set the allowed range for each parameter. In particular, the bounds keep variance-related parameters positive and constrain correlation to a negative value or zero.

#### 4. Why try ten different starting points?

The Heston calibration objective is nonlinear in all five parameters. Different combinations of variance level, mean reversion, variance volatility, and correlation can sometimes produce similar option prices. As a result, a local least-squares solver can converge to different parameter sets depending on where it starts.

The ten supplied initial guesses provide a deterministic multi-start search:

- They begin in different regions of the allowed parameter ranges.
- They let the optimizer explore several plausible parameter combinations instead of relying on a single guess.
- Selecting the candidate with the smallest residual cost reduces sensitivity to an unlucky starting point.
- Since the values are fixed in the script, the same run uses the same starting points and is easier to reproduce.

Ten starts are a practical heuristic, not a mathematical guarantee of finding the global minimum. They also increase runtime because each start runs a separate optimization.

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

- `residuals_torch` is the residual function whose output SciPy will minimize.
- `x0=start_i` supplies the current initial parameter vector.
- `args=(train_indices,)` passes the training row indices to the residual function on every evaluation.
- `bounds=(lower, upper)` prevents the optimizer from stepping outside the specified parameter ranges.
- `x_scale="jac"` scales parameter steps using the Jacobian so parameters with different numerical scales can be handled more sensibly.
- `max_nfev=100` limits the number of residual-function evaluations for each start. It is a per-optimization limit, not a total shared by all ten starts.
- `verbose=0` keeps SciPy's own iteration output quiet; the surrounding code prints each candidate's cost and status.
- `min(..., key=lambda result: result.cost)` chooses the candidate with the smallest least-squares cost.

The code chooses the lowest-cost candidate even if that candidate's `success` flag is false. The status, message, and evaluation count should therefore be reviewed along with the cost. If the best-cost run stopped at `max_nfev`, the fit may need a larger evaluation limit or further calibration review. The ten-start process improves coverage but does not replace checking convergence, parameter bounds, fit errors, or held-out validation results.

## Results

Open these local report URLs from the project folder:

- [Call implied-volatility surface](https://nkshash.github.io/Heston-Model-Stochastic-Volatility-Based-Option-Pricing/results/Implied%20Volatility_ce_by_heston.html)
- [Put implied-volatility surface](https://nkshash.github.io/Heston-Model-Stochastic-Volatility-Based-Option-Pricing/results/Implied%20Volatility_pe_by_heston.html)
- [Call market vs. Heston validation plot](https://nkshash.github.io/Heston-Model-Stochastic-Volatility-Based-Option-Pricing/results/validation_ce_market_vs_heston.html)
- [Put market vs. Heston validation plot](https://nkshash.github.io/Heston-Model-Stochastic-Volatility-Based-Option-Pricing/results/validation_pe_market_vs_heston.html)

### Validation Results: Market Prices vs Heston Model Predictions

#### Validation Puts: Market vs Heston Prediction

![Validation Puts](results/validation-puts-market-vs-heston-predict.png)

This scatter plot compares observed **market put-option prices** against the corresponding **Heston model predictions** for the validation dataset.

**Interpretation**

- The dashed diagonal line represents the ideal scenario where the model price exactly matches the market price.
- Each blue point corresponds to a single option contract.
- Points **above the diagonal** indicate that the Heston model overprices the option: its predicted price is higher than the market price.
- Points **below the diagonal** indicate that the Heston model underprices the option: its predicted price is lower than the market price.
- Points close to the diagonal have smaller pricing errors; points farther away have larger errors.
- Most observations lie very close to the diagonal, indicating strong agreement between market prices and model valuations.
- Small deviations from the diagonal reflect pricing errors caused by factors such as market frictions, changing volatility expectations, liquidity effects, and calibration imperfections.
- The concentration of points near the origin suggests that a large proportion of the validation contracts have relatively low premiums.
- The model continues to track observed market prices reasonably well even for higher-valued put options exceeding 4,000 points.

**Key Takeaway**

The Heston model provides a strong fit for put-option prices across the validation dataset, with relatively limited dispersion around the perfect-fit line. This observation is consistent with the lower aggregate validation errors observed for put contracts present in the error analysis section.



#### Validation Calls: Market vs Heston Prediction

![Validation Calls](results/validation-calls-market-vs-heston-predic.png)

This figure compares observed **market call-option prices** against corresponding **Heston model predictions**.

**Interpretation**

- As with the put-option plot, the dashed diagonal line represents perfect pricing accuracy.
- Points **above the diagonal** indicate that the Heston model overprices the option: its predicted price is higher than the market price.
- Points **below the diagonal** indicate that the Heston model underprices the option: its predicted price is lower than the market price.
- Points close to the diagonal have smaller pricing errors; points farther away have larger errors.
- The majority of observations cluster closely around the diagonal, indicating that the model successfully captures the overall relationship between market and theoretical prices.
- Compared with put options, call-option predictions exhibit slightly greater dispersion around the 45-degree line.
- A small number of contracts show more noticeable deviations, particularly within the medium-to-high premium range.
- The spread of points becomes somewhat wider as option value increases, suggesting that pricing uncertainty grows for more expensive contracts.

**Key Takeaway**

Although the Heston model captures the broad behaviour of call-option prices, validation errors are generally larger than those observed for puts. This visual observation aligns with the quantitative validation metrics, where call options exhibit higher MAE and RMSE values as present in the error analysis section.

### Implied Volatility Surface Analysis

#### Heston Put Implied Volatility Surface (27-Nov-2026)

![Heston Put IV Surface](results/heston-put-implied-volatility-surface.png)

This three-dimensional surface illustrates the implied volatility structure generated by the calibrated Heston model for put options on **27-Nov-2026**. The surface relates option implied volatility to both moneyness and time to expiry.

##### Axes

- **X-axis:** Moneyness \((K/S_0 - 1)\%\)
- **Y-axis:** Days to expiry
- **Z-axis:** Implied volatility (%)

##### Interpretation

- Implied volatility is highest for deep out-of-the-money puts (negative moneyness values).
- Volatility gradually decreases as strikes move toward and above the spot price.
- The surface exhibits a clear downward slope from negative to positive moneyness, indicating the presence of a volatility skew.
- Short-dated options display stronger volatility variation across strikes than longer-dated contracts.
- Implied volatility ranges approximately from **13% to 22%** across the observed strike-expiry combinations.

##### Market Significance

The elevated implied volatility for lower-strike put options reflects the market's tendency to pay a premium for downside protection. This behaviour is commonly observed in equity-index option markets and is often referred to as the **equity volatility skew** or **crash-risk premium**.

##### Key Takeaway

The calibrated Heston model successfully reproduces the negatively sloped volatility surface typically observed for index put options, capturing both strike dependence and term-structure effects.


#### Heston Call Implied Volatility Surface (27-Nov-2026)

![Heston Call IV Surface](results/heston-call-implied-volatility-surface.png)

This figure presents the implied volatility surface produced by the calibrated Heston model for call options on **27-Nov-2026**.

##### Axes

- **X-axis:** Moneyness \((K/S_0 - 1)\%\)
- **Y-axis:** Days to expiry
- **Z-axis:** Implied volatility (%)

##### Interpretation

- Implied volatility decreases as moneyness increases, producing a similar skew pattern to that observed for put options.
- The highest volatility levels occur for lower strikes, while higher strikes exhibit reduced implied volatility.
- The surface remains smooth across maturities, reflecting the continuous variance dynamics implied by the Heston stochastic-volatility process.
- Volatility varies between approximately **13% and 22%**, consistent with the corresponding put surface.
- Longer-dated contracts exhibit a flatter volatility profile, indicating a reduction in strike sensitivity as maturity increases.

##### Market Significance

The downward-sloping shape indicates that market participants assign greater uncertainty and risk to downside movements than upside movements. The Heston model captures this asymmetric behaviour through its stochastic variance process and correlation between asset returns and volatility.

##### Key Takeaway

The call-option surface demonstrates that the calibrated model captures both the volatility skew and the maturity structure observed in option markets, providing realistic implied-volatility estimates across a wide range of strikes and expiries.



#### Overall Surface Analysis

The call and put implied-volatility surfaces exhibit several characteristics commonly observed in equity-index derivatives markets:

1. **Volatility Skew**
   - Lower strikes are associated with higher implied volatilities.
   - Higher strikes exhibit lower implied volatilities.

2. **Term Structure of Volatility**
   - Short-dated options display stronger strike-dependent volatility effects.
   - Longer maturities tend to show smoother and flatter volatility profiles.

3. **Smooth Surface Behaviour**
   - No abrupt discontinuities or arbitrage-like distortions are visible.
   - The calibrated Heston parameters generate stable volatility surfaces across all maturity buckets.

4. **Consistency Between Calls and Puts**
   - Both surfaces exhibit similar shapes and volatility ranges.
   - This consistency indicates that the calibration produces a coherent risk-neutral volatility structure.

## Error Analysis

### Calibration errors and plots

The fit-results table contains 56 dates (2026-08-31 through 2026-11-19), with 52 successful optimizer runs and 4 that reached the 100-evaluation limit. Across dates, the mean daily MAE is **8.03 points** (median **7.20**) and mean daily RMSE is **11.84 points** (median **11.19**). Mean signed bias is **−0.58 points**, indicating slight average underpricing; individual dates vary substantially, with MAE from **3.47 to 20.33** and RMSE from **4.61 to 26.28** points. These are unweighted averages of daily calibration metrics, not pooled quote-level errors.

The CE and PE market-vs-Heston plots compare model prices with market prices against a 45-degree equality line. Points close to the line indicate smaller errors; points above it indicate overpricing, and points below it indicate underpricing. This visual pattern is consistent with the negative aggregate bias in the supplied validation data, while the plots can help locate outliers and systematic differences across price levels.

## Valuation Errors
 
The validation dataset contains **3,178 option quotes** spanning **20-Nov-2026 to 27-Nov-2026**. Aggregating quote-level pricing errors across all dates yields an overall **Mean Absolute Error (MAE) of 11.81 points**, **Root Mean Squared Error (RMSE) of 16.93 points**, **bias of −5.42 points**, and **Median Absolute Error of 7.47 points**. Since

$\[
\text{Error} = \text{Model Price} - \text{Market Price}
\]$

the negative bias indicates that, on average, the model produced option values below observed market prices during the validation period.

| Option Type | Quotes | MAE (pts) | RMSE (pts) | Bias (pts) |
|------------|--------:|----------:|-----------:|-----------:|
| Calls (CE) | 1,441 | 14.74 | 19.69 | -4.85 |
| Puts (PE) | 1,737 | 9.38 | 14.25 | -5.88 |
| **All Options** | **3,178** | **11.81** | **16.93** | **-5.42** |

The model exhibits lower pricing errors for put options than for call options. Call options have higher MAE and RMSE values, indicating greater dispersion between model-implied and market-observed prices. Both option types show a negative average bias, suggesting a tendency toward underpricing within the validation sample. Daily error statistics also vary considerably across trading sessions, with call-option MAE ranging from **10.17 to 19.70 points** and put-option MAE ranging from **5.21 to 18.15 points**, highlighting the model's sensitivity to changing market conditions and volatility regimes.
 
### Validation Artifacts
 
The following CSV files were generated during the validation process:
 
- [`validation_option_valuation.csv`](results/validation_option_valuation.csv) - Quote-level market prices, model prices, and pricing errors.
- [`validation_option_error_summary.csv`](results/validation_option_error_summary.csv) - Daily and aggregate valuation error metrics.


### Validation Charts and Results
![validation_error_analysis.png](./results/validation_error_analysis.png)
 
The figures provide additional insight into model behaviour:
 
#### 1. Actual vs Model Valuation
 
This chart compares model-predicted option prices against observed market prices.
 
**Key observations:**
 
- Points closer to the 45° reference line indicate accurate pricing.
- Larger dispersion around the reference line indicates increased valuation error.
- Call options show greater variability than puts, consistent with the higher MAE and RMSE values.
 
#### 2. Error Distribution
 
The pricing-error histogram illustrates how errors are distributed across all contracts.
 
**Key observations:**
 
- The distribution is skewed toward negative values.
- Most errors are concentrated near zero, indicating acceptable performance for the majority of quotes.
- The negative skew confirms the systematic underpricing reflected in the overall bias of **−5.42 points**.
 
#### 3. Daily Error Trends
 
The MAE and RMSE trend plots show how model performance evolved across validation dates.
 
**Key observations:**
 
- Error levels vary substantially from one trading session to another.
- The highest error days correspond to periods of significant market volatility.
- Large index movements on **23-Nov-2026** and **25-Nov-2026** contributed to elevated valuation errors.
 
#### 4. Option-Type Error Comparison
 
Plots grouped by option type demonstrate that:
 
- Call options contribute disproportionately to aggregate model error.
- Put-option valuations remain relatively stable across dates.
- Further calibration of volatility assumptions may improve call-option pricing accuracy.

### Market Context Behind the Largest Error Days

#### 1. What Happened on 23 November 2026? (Morning Rally Followed by Sharp Sell-Off)
 
One of the largest valuation-error spikes occurred on **23-Nov-2026**, when the Nifty 50 experienced a dramatic intraday reversal. The index opened strongly near **25,929**, briefly approached the **26,000** level, and subsequently sold off sharply, closing approximately **1.75% lower**.
 
Several factors contributed to the move:
 
1. **Profit Booking Near Record Highs**
- Following an approximately 10% rally over the preceding month, investors took profits around the psychologically important 26,000 resistance level.
 
2. **Weak Global Technology Sentiment**
- Weakness in global technology and semiconductor stocks, particularly in US markets, spilled over into Indian equities and reduced investor risk appetite.
 
3. **Expiry-Related Volatility**
- With the monthly derivatives expiry shifted forward because of a market holiday, traders adjusted positions aggressively, increasing intraday volatility.
 
4. **Banking and Metals Under Pressure**
- Heavy selling in major banking and metal stocks weighed on the broader index and accelerated the afternoon decline.
 
#### Impact on Model Performance

Rapid changes in implied volatility, order flow, and investor sentiment create market conditions that are difficult for valuation models to capture immediately. Consequently, larger pricing deviations were observed during this session.
 

#### 2. Why Did Nifty Surge on 25 November 2026? (+469.60 Points)
 
After the sell-off on 23-Nov and the intervening market holiday, trading resumed on **25-Nov-2026**, with the Nifty rallying about **469.6 points (+1.85%)** and recovering most of the earlier losses.
 
**Several catalysts supported the rebound:**
 
1. **Sustained Foreign Institutional Investor (FII) Buying**
- Continued foreign inflows provided strong support for Indian equities despite the earlier correction.
 
2. **Declining Crude Oil Prices**
- Falling crude prices eased concerns about inflation, corporate margins, and India's import bill.
 
3. **Stronger Rupee and Positive Global Follow-Through**
- Improvements in global risk sentiment and rupee strength further supported domestic equities.
 
4. **Aggressive Bargain Hunting**
- Investors accumulated large-cap names that had been sold heavily during the previous session, particularly in Financials, FMCG, Pharma, and IT sectors.
 
5. **Sector and Capital Rotation**
- As global technology stocks weakened, some international capital rotated toward India's broader domestic-growth and financial sectors.
 
#### Impact on Model Performance

The sharp rebound triggered a rapid repricing of option premiums and volatility expectations. Such sudden directional moves often increase short-term valuation errors because market-implied volatility adjusts faster than historical calibration-based models.

### Market Sources

- https://www.indmoney.com/blog/stocks/why-indian-stock-market-fell
- https://timesofindia.indiatimes.com/business/india-business/why-is-stock-market-crashing-today-bse-sensex-nifty50-down-on-november-23-2026-top-reasons-explained
- https://in.investing.com/indices/s-p-cnx-nifty-historical-data
- https://breakingtrade.com/blog/stock-market-today-23-november-2026
- https://www.niftytrader.in/markets/fo-buildup-report-nov-25-nifty-jumps-470/

## Black–Scholes Fitting

We fit a Black–Scholes model on [test.csv](data/test.csv) to compare its pricing performance with the Heston model. The fit uses one volatility value, $\(\sigma\)$, fixed across the entire sample. For background, see [Black–Scholes](results/black_scholes.md).

We use SciPy’s minimize_scalar to find the value of $\(\sigma\)$ that minimizes the mean squared pricing error across the test quotes. It numerically searches for the best value of a single parameter—in this case, sigma. The optimizer’s x field is the fitted sigma, and fun is the minimized objective value.

The fit gives a sigma of about 13.35% annualized. The resulting errors are substantial, which gives us a clear baseline for comparison with Heston.
| **Metric** | **Value** |
| ---------- | --------------: |
| MSE        | 1348.330756     |
| RMSE       | 36.719624       |
| MAE        | 25.986426       |
| Bias       | -9.182996       |

## Validation Error Comparison between Heston and Black-scholes model

The validation summaries cover 3,178 option quotes across five valuation dates. Bias is calculated as model price minus market price: negative values indicate underpricing. MAE and RMSE are in option-price points; lower values indicate smaller errors.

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

The Heston model has lower overall MAE and RMSE, and its bias is closer to zero. It also has lower MAE and RMSE for both calls and puts. Black–Scholes underprices both option types more strongly on average.
The per-date summary data is available in [the Heston validation summary](./results/validation_option_error_summary.csv) and [the Black–Scholes validation summary](./results/bs_validation_option_error_summary.csv). Each reports quote counts, mean market and model prices, MAE, RMSE, and bias by valuation date and option type.

### Bias
Bias shows the direction of average pricing error. Values below zero indicate underpricing; values above zero indicate overpricing.
- Calls: [Heston vs. Black–Scholes bias](./results/bias_CE.png)
- Puts: [Heston vs. Black–Scholes bias](./results/bias_PE.png)
Across the plotted dates, Black–Scholes bias is negative for both calls and puts. Heston bias is generally closer to zero, though the call bias on November 20 is closer to zero for Black–Scholes.

### Mean Absolute Error (MAE)
MAE is the average absolute difference between model and market prices. It measures typical error size without regard to whether the model overprices or underprices.
- Calls: [Heston vs. Black–Scholes MAE](./results/mae_CE.png)
- Puts: [Heston vs. Black–Scholes MAE](./results/mae_PE.png)
Heston has lower MAE on four of the five call dates and all five put dates.

### Root Mean Squared Error (RMSE)
RMSE measures error size while giving larger errors more weight, so it is more sensitive to large misses than MAE.
- Calls: [Heston vs. Black–Scholes RMSE](./results/rmse_CE.png)
- Puts: [Heston vs. Black–Scholes RMSE](./results/rmse_PE.png)
The pattern matches MAE: Heston has lower RMSE on four of the five call dates and all five put dates.

## References

### Option Pricing Theory

The option valuation framework used in this study is based on the Black-Scholes-Merton (BSM) model for European option pricing. The model assumes that the underlying asset follows a geometric Brownian motion with constant volatility and risk-free interest rates. Under these assumptions, closed-form solutions can be derived for both call and put option prices.

**Key References**

1. Black, F., & Scholes, M. (1973). *The pricing of options and corporate liabilities*. Journal of Political Economy, 81(3), 637–654. https://doi.org/10.1086/260062

2. Merton, R. C. (1973). *Theory of rational option pricing*. The Bell Journal of Economics and Management Science, 4(1), 141–183. https://doi.org/10.2307/3003143

3. Hull, J. C. (2022). *Options, Futures, and Other Derivatives* (11th ed.). Pearson Education.

4. Haug, E. G. (2007). *The Complete Guide to Option Pricing Formulas* (2nd ed.). McGraw-Hill.

---

### Model Validation Metrics

Model performance was evaluated using standard forecast-error metrics including:

- Mean Absolute Error (MAE)
- Root Mean Squared Error (RMSE)
- Median Absolute Error (MedAE)
- Pricing Bias

These metrics are widely used to assess the accuracy and robustness of forecasting and valuation models.

**Reference**

Hyndman, R. J., & Koehler, A. B. (2006). *Another look at measures of forecast accuracy*. International Journal of Forecasting, 22(4), 679–688. https://doi.org/10.1016/j.ijforecast.2006.03.001

---

### Volatility Modelling and Quantitative Finance

Additional theoretical foundations regarding volatility modelling, derivative pricing, and quantitative financial methods can be found in:

1. Wilmott, P. (2006). *Paul Wilmott on Quantitative Finance* (2nd ed.). John Wiley & Sons.

2. Jäckel, P. (2015). *Let's Be Rational*. John Wiley & Sons.

3. Wilmott, P., Dewynne, J., & Howison, S. (1993). *Option Pricing: Mathematical Models and Computation*. Oxford Financial Press.

---
