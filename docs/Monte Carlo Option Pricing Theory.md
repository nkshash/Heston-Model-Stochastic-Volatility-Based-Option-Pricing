# Monte Carlo Option Pricing: Theory and Figures

It describes a Monte Carlo estimate of a European call price when the underlying follows geometric Brownian motion.

## Model assumptions

The underlying asset price is modeled by geometric Brownian motion:

```text
dSₜ = μ Sₜ dt + σ Sₜ dWₜ
```

Here `Sₜ` is the asset price at time `t`, `μ` is its drift, `σ` is annualized volatility, and `Wₜ` is Brownian motion. The exact solution over a time step `Δt` is:

```text
Sₜ₊Δₜ = Sₜ exp((μ − σ²/2)Δt + σ√Δt Z)
```

where `Z` is a standard normal random variable. This implies a lognormal distribution for future prices, with randomness represented by many simulated paths.

For no-arbitrage option pricing under the risk-neutral measure, the drift is the risk-free rate less the continuous dividend yield:

```text
μ = r − q
```

The notebook uses `S₀ = 100`, `σ = 20%`, `r = 5%`, `q = 0`, and a one-year expiry in its illustration. Thus, the risk-neutral drift is 5%. The risk-neutral drift is a pricing input; it is not a forecast of the asset's real-world average return.

## European call valuation

At expiry `T`, a European call with strike `K` pays:

```text
Payoff = max(Sₜ − K, 0)
```

Under the risk-neutral measure, its present value is the discounted expected payoff:

```text
C₀ = e^(−rT) E[max(Sₜ − K, 0)]
```

Monte Carlo approximates this expectation using `M` simulated terminal prices:

```text
Ĉ₀ = (1/M) Σᵢ₌₁ᴹ e^(−rT) max(Sₜ⁽ⁱ⁾ − K, 0)
```

Each path produces one discounted payoff. Averaging those payoffs gives the estimated option value. A larger number of paths usually reduces sampling uncertainty, although each run can produce a slightly different estimate.

The standard error is the sample standard deviation of the discounted payoffs divided by `√M`. An approximate 95% confidence interval is:

```text
Ĉ₀ ± 1.96 × standard error
```

This interval describes Monte Carlo sampling uncertainty under the model assumptions. It does not account for model misspecification or uncertainty in market inputs.

## Figures

### Simulated geometric Brownian motion paths

[Open the simulated paths image](images/mc_gbm_paths.png)

![Monte Carlo simulation of geometric Brownian motion paths](images/mc_gbm_paths.png)

The chart shows ten illustrative one-year paths starting from the same initial price. Paths diverge over time because each experiences different random shocks. The fan of possible outcomes illustrates why an option value depends on the distribution of future prices rather than on a single forecast path.

### Monte Carlo price convergence — 1,000 time steps

[Open the 1,000-step convergence image](images/mc_convergence_1000_steps.png)

![Monte Carlo convergence using 1,000 time steps](images/mc_convergence_1000_steps.png)

The estimated call price is shown against the number of simulated paths, together with approximate 95% confidence bounds and a Black–Scholes benchmark for the same model assumptions. As the path count increases, the estimate generally stabilizes and the confidence interval narrows. Finite-sample estimates need not move monotonically toward the benchmark.

### Monte Carlo price convergence — 10,000 time steps

[Open the 10,000-step convergence image](images/mc_convergence_10000_steps.png)

![Monte Carlo convergence using 10,000 time steps](images/mc_convergence_10000_steps.png)

This second convergence figure shows the same statistical idea with a finer time grid. Since geometric Brownian motion has an exact time-step transition, finer steps are not needed to represent the terminal distribution for this European option when exact transitions are used. The path count primarily controls Monte Carlo sampling error; the figure is useful for illustrating the separate choices of time resolution and simulation count.

### Absolute pricing error

[Open the pricing error image](images/mc_pricing_error.png)

![Absolute Monte Carlo pricing error against path count](images/mc_pricing_error.png)

The chart compares absolute deviation from the Black–Scholes benchmark with the number of paths, using logarithmic axes. Monte Carlo error is random, so it can rise or fall between sample sizes. Its typical scale decreases approximately as `1/√M`; doubling accuracy therefore generally requires roughly four times as many independent paths.

## Black–Scholes benchmark

For the same constant-volatility, risk-neutral geometric Brownian motion assumptions, the European call also has the Black–Scholes value:

```text
C₀ = S₀ e^(−qT) N(d₁) − K e^(−rT) N(d₂)
d₁ = [ln(S₀/K) + (r − q + σ²/2)T] / (σ√T)
d₂ = d₁ − σ√T
```

`N(x)` is the standard normal cumulative distribution function. This analytical value is a benchmark for the simulation: with enough paths, the Monte Carlo estimate should be statistically consistent with it, subject to sampling variation.
