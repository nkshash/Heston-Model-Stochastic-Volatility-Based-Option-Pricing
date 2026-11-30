# Heston Option Pricing

## Heston stochastic-volatility model

The Heston model allows both the asset price and its instantaneous variance to change randomly:

```text
dSₜ = (r − q)Sₜ dt + √vₜ Sₜ dW₁
dvₜ = κ(θ − vₜ)dt + ξ√vₜ dW₂
dW₁ dW₂ = ρdt
```

`Sₜ` is the asset price and `vₜ` is instantaneous variance; instantaneous volatility is `√vₜ`. The parameters are the risk-free rate `r`, continuous dividend yield `q`, mean-reversion speed `κ`, long-run variance `θ`, volatility of variance `ξ` (vol-of-vol), and correlation `ρ` between the asset and variance shocks. Under risk-neutral pricing, the asset drift is `r − q`. Negative `ρ` links falling asset-price shocks with rising variance shocks, a feature often used to represent equity-market leverage effects.

## What the notebook's functions represent

The notebook has two pricing approaches:

- **Path simulation:** `heston_simulation` produces Monte Carlo paths for asset prices and variance. `price_european_option_call` and `price_european_option_put` calculate discounted terminal payoffs and report their sample mean and standard error. The standard error measures Monte Carlo sampling uncertainty; an approximate 95% interval is the estimate plus or minus `1.96` standard errors.
- **Characteristic-function pricing:** `heston_cf` evaluates the Heston characteristic function of the log terminal asset price. `heston_probabilities` numerically integrates two real-valued Fourier integrands to obtain risk-neutral probabilities, then combines them into a call price. The put price follows from put–call parity.

The simulated variance update clips negative numerical states to zero. This keeps the simulated variance nonnegative, but clipping can introduce discretization bias. The notebook's function description calls the method full truncation Euler; strictly, clipping the next state at each step is a projected Euler variant. Results can depend on time-step size.

## Heston Fourier integral

Let `φ(u) = E[e^(iu ln(S_T))]` be the characteristic function of the log asset price at expiry under the risk-neutral measure. In the Heston model it has exponential-affine form:

```text
φ(u) = exp(C(u,T) + D(u,T)v₀)
b = κ − ρξiu
d = √(b² + ξ²(u² + iu))
g = (b − d)/(b + d)

C(u,T) = iu[ln(S₀) + (r − q)T]
         + (κθ/ξ²)[(b − d)T − 2 ln((1 − g e^(−dT))/(1 − g))]

D(u,T) = [(b − d)/ξ²] × [(1 − e^(−dT))/(1 − g e^(−dT))]
```

The European call value is written using two risk-neutral probabilities:

```text
P₂ = 1/2 + (1/π) ∫₀∞ Re[e^(−iu ln K) φ(u)/(iu)] du
P₁ = 1/2 + (1/π) ∫₀∞ Re[e^(−iu ln K) φ(u − i)/(iu φ(−i))] du

C₀ = S₀e^(−qT)P₁ − Ke^(−rT)P₂
P₀ = C₀ − S₀e^(−qT) + Ke^(−rT)
```

Here `K` is strike, `T` is time to expiry, `Re` denotes the real part, and `i` is the imaginary unit. The integrals run over the nonnegative real frequency variable `u`. The characteristic function summarizes the distribution of the terminal log price; Fourier inversion recovers the probabilities needed for option valuation.

### Role of `scipy.integrate.quad`

The notebook calls `quad` twice, once for each probability integral, over `[0, ∞)`. `quad` performs adaptive numerical integration: it evaluates the integrand on subintervals and refines the calculation to meet its error tolerances. It returns an integral estimate and an absolute-error estimate. The notebook sets `limit=300`, which raises the maximum number of subintervals available to the adaptive routine. See the [SciPy `quad` documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.quad.html) for its parameters, infinite integration limits and returned error estimate.

## Figures

### Simulated Heston asset and volatility paths

![Heston asset-price and volatility paths](images/heston_asset_variance_paths.png)

The upper panel shows ten simulated asset-price paths. The lower panel shows the matching volatility paths, calculated as the square root of variance. Matching colors pair each asset path with its volatility path. The paths share the same starting values but diverge under correlated random shocks.

### One paired asset and volatility path

![One Heston asset-price and volatility path](images/heston_single_path.png)

This figure isolates one path from the simulated set. It illustrates that volatility changes over time and co-moves with the asset price according to the model's correlation parameter; one random path is not a forecast of future market behavior.

### Monte Carlo call-price convergence

![Monte Carlo Heston call-price convergence](images/heston_mc_convergence.png)

The green curve is the estimated call price as the number of paths increases; the blue and red curves show approximate 95% bounds based on Monte Carlo standard error. More paths generally reduce sampling uncertainty, though individual estimates need not move steadily toward a limiting value.

### Constant-variance limiting case

![Monte Carlo convergence when volatility is constant](images/heston_constant_vol_limit.png)

Setting vol-of-vol `ξ` to zero and the long-run variance equal to initial variance removes stochastic variation in volatility. In this limiting case, the Heston simulation reduces to constant-volatility Black–Scholes dynamics. The dashed analytical Black–Scholes price provides a benchmark for the Monte Carlo estimates.

### Monte Carlo and Fourier-price comparison

![Monte Carlo convergence and Fourier reference price](images/heston_fourier_vs_mc.png)

This figure compares Monte Carlo estimates with a horizontal reference from the Heston characteristic-function integral. Interpret the comparison cautiously: the notebook's Monte Carlo simulation uses vol-of-vol `ξ = 0.30`, while the parameter tuple passed to `heston_probabilities` uses `sigma = 0.20` (the initial volatility) in the vol-of-vol position. For a like-for-like comparison, that tuple should use `ξ = 0.30`. The plotted reference is a Heston Fourier price, although the figure legend currently labels it as a Black–Scholes price.

## Further reading

- Heston, S. L. (1993), [“A Closed-Form Solution for Options with Stochastic Volatility with Applications to Bond and Currency Options”](https://academic.oup.com/rfs/article-abstract/6/2/327/1574747) — the original stochastic-volatility option-pricing paper and characteristic-function approach.
- Carr, P. and Madan, D. (1999), [“Option Valuation Using the Fast Fourier Transform”](https://doi.org/10.21314/JCF.1999.043) — a Fourier-transform method for option valuation when the return characteristic function is known.
- [SciPy `quad` reference](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.quad.html) — documentation for adaptive numerical integration, infinite limits, tolerances, and error estimates.
