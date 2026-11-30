# Correlated Brownian Motion and Stochastic Volatility

This README accompanies [`Correlatated_brownian_motion.ipynb`](C:/Users/mishr/Downloads/python_code/notebook/Correlatated_brownian_motion.ipynb). It covers only the model theory and the notebook's figures; it does not describe the implementation.

## Model theory

The notebook illustrates the Heston stochastic-volatility model. In this model, the asset price is driven by a Brownian shock, while its instantaneous variance evolves randomly and tends to return toward a long-run level:

```text
dSₜ = μ Sₜ dt + √vₜ Sₜ dWₛ
dvₜ = κ(θ − vₜ) dt + ξ√vₜ dWᵥ
dWₛ dWᵥ = ρ dt
```

`Sₜ` is the asset price and `vₜ` is its instantaneous variance, so instantaneous volatility is `√vₜ`. The parameter `μ` is the asset drift; `κ` is the speed at which variance tends to return to its long-run mean `θ`; `ξ` is the volatility of variance, often called vol-of-vol; and `ρ` is the correlation between the asset-price and variance shocks. The Brownian increments have correlation `ρ` over a time interval: a positive value tends to pair shocks in the same direction, while a negative value tends to pair them in opposite directions.

Under a risk-neutral pricing measure, the asset drift is typically `μ = r − q`, where `r` is the risk-free rate and `q` is the continuous dividend yield. In the notebook's illustrations, the variance parameters are `v₀ = 0.20²`, `κ = 2`, `θ = 0.04`, and `ξ = 0.30`. The figures that compare correlation signs hold the other displayed model settings fixed and use `ρ = +0.70` or `ρ = −0.70`.

Stochastic volatility differs from a constant-volatility model because future volatility is itself random and related to asset-price shocks. This changes the distribution of future prices and is one way to represent volatility clustering and asymmetric market behavior. The model parameters describe different effects: `θ` sets the long-run variance level, `κ` controls how quickly variance reverts, `ξ` controls how widely variance fluctuates, and `ρ` determines the direction of co-movement between price and variance shocks.

## Figures

### Multiple correlated asset-price and volatility paths

[Open the multiple-path figure](images/correlated_brownian_multiple_paths.png)

![Multiple asset-price and volatility paths](images/correlated_brownian_multiple_paths.png)

The upper panel shows ten possible asset-price paths over one year; the lower panel shows the corresponding volatility paths. Matching colors identify the asset and volatility path generated together. The paths begin at the same initial asset price and volatility but diverge as they receive different correlated random shocks. This illustrates that both price and volatility are uncertain, and that their shocks are linked.

### Positive correlation between price and volatility shocks

[Open the positive-correlation figure](images/correlation_positive.png)

![Asset-price and volatility paths with positive correlation](images/correlation_positive.png)

This single-path illustration uses `ρ = +0.70`. Positive correlation means that positive asset-price shocks tend to coincide with positive variance shocks, and negative price shocks tend to coincide with negative variance shocks. The paired panels show one realization of this relationship; they do not imply that every short-term move must follow the same pattern.

### Negative correlation between price and volatility shocks

[Open the negative-correlation figure](images/correlation_negative.png)

![Asset-price and volatility paths with negative correlation](images/correlation_negative.png)

This single-path illustration uses `ρ = −0.70`. Negative correlation means that positive asset-price shocks tend to coincide with negative variance shocks, while negative price shocks tend to coincide with positive variance shocks. Comparing the positive- and negative-correlation figures shows how changing `ρ` changes the relationship between the two processes. Each is one random realization, so the visual path shapes also reflect chance variation.
