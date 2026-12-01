# Heston Variance and Implied Volatility Surface

[Implied Volatility](../notebook/variance.ipynb)

## Heston stochastic variance

In the Heston model, the asset price and its instantaneous variance both evolve randomly. The variance follows a mean-reverting square-root process:

```text
dVₜ = κ(θ − Vₜ)dt + ξ√Vₜ dWᵥ
```

`Vₜ` is instantaneous variance, so instantaneous volatility is `√Vₜ`. The parameter `κ` controls the speed of mean reversion, `θ` is long-run variance, and `ξ` is volatility of variance (vol-of-vol). The variance path fluctuates over time but is drawn toward `θ`; the corresponding long-run volatility level is `√θ`.

The model also connects variance shocks to asset-price shocks:

```text
dSₜ = μSₜdt + √VₜSₜdWₛ
dWₛ dWᵥ = ρdt
```

`ρ` is the correlation between the two Brownian shocks. Negative correlation means downward asset-price shocks tend to occur with upward variance shocks; positive correlation links shocks in the same direction. For risk-neutral option valuation, the asset drift is typically `μ = r − q`, with risk-free rate `r` and continuous dividend yield `q`.

The notebook's current illustration uses initial volatility 20% (`v₀ = 0.04`), `κ = 2.0`, `θ = 0.05`, vol-of-vol `ξ = 0.20`, and correlation `ρ = −0.05`. The option surface uses `S₀ = 100`, `r = 5%`, and `d = q = 0%`.

The notebook uses a full-truncation Euler approximation for the variance process. In continuous time, variance is nonnegative. A discrete numerical step can temporarily produce a negative raw state, so the scheme uses its positive part in the drift and square-root diffusion while retaining the raw state for the next step. The plotted and returned variance is nonnegative. This is a numerical approximation; results can depend on the time-step size, so convergence should be checked when using the simulation for quantitative pricing.

## Simulated volatility paths

![Simulated Heston volatility paths](../results/variance_volatility_paths.png)

The figure shows ten possible one-year volatility paths, where volatility is the square root of variance. All paths start at 20% and evolve under the same parameters but different random shocks. The dashed line marks the long-run volatility `√θ`, approximately 22.4% for `θ = 0.05`. Individual paths move above and below this level as variance mean-reverts and receives random shocks.

![Heston volatility paths with sample mean](../results/variance_mean_volatility.png)

This figure overlays the sample mean of the ten simulated paths on the individual paths. The dashed reference is again the long-run volatility `√θ`. The sample mean is based on only ten trajectories, so it can fluctuate noticeably and should not be expected to track the long-run level smoothly in every simulation.

## Theoretical implied-volatility surface

The notebook prices European calls using the Heston characteristic function and Fourier inversion, then converts each model price to Black–Scholes implied volatility. Implied volatility is the Black–Scholes volatility that reproduces a given option price. Repeating this across strikes and expiries creates the model's implied-volatility surface.

![Theoretical Heston implied-volatility surface](../results/variance_implied_vol_surface.png)

The horizontal axis is strike divided by spot (`K/S₀`), the second axis is days to expiry, and height/color show implied volatility. A strike-to-spot ratio of `1` is at-the-money. The surface shows the Heston model's smile across strikes and how that smile changes with maturity; it is a theoretical model surface rather than a market-observed surface.

![Heston 90-day volatility smile](../results/variance_2d_volatility_smile.png)

This final 2D figure is a slice through the surface near 90 days to expiry. Its x-axis is strike divided by spot and its y-axis is implied volatility. The curve is lowest near the at-the-money region and rises toward both lower and higher strikes, showing the smile for this parameter set.

The notebook uses the same zero dividend yield in the Heston price and Black–Scholes inversion, so the model-price and implied-volatility inputs are consistent.


