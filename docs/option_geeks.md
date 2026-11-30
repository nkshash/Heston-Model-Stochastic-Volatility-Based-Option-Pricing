# Option Greeks and the Volatility Smile

This note accompanies `optiongreeks.ipynb`. It explains the financial meaning of Delta, Gamma, Theta, Vega, and the volatility smile, and how to read the notebook's corresponding figures.

## Notebook

The Python notebook is available [here](C:/Users/mishr/Downloads/python_code/notebook/optiongreeks.ipynb). The figures below are exported from its saved outputs:

## Dataset and source

The notebook uses [`optionnifty_26thnov_call_put_optionprice_08thdec_expiry.csv`](C:/Users/mishr/Downloads/python_code/notebook/optionnifty_26thnov_call_put_optionprice_08thdec_expiry.csv). It contains one row per strike with call (`CE`) and put (`PE`) traded prices, implied volatilities, and Greeks (Delta, Gamma, Theta, and Vega). The filename indicates the NIFTY observations are from 26 November for contracts expiring on 8 December.

The option market data was sourced from NSE historical derivatives bhavcopy data, downloaded through the [NSE F&O reports page](https://www.nseindia.com/all-reports-derivatives), then arranged into this CSV for the notebook. The CSV is a prepared analysis file rather than the original bhavcopy: its `Trade Price` fields represent the option prices used in the analysis, while the implied volatility and Greek columns are included for comparison with the Black–Scholes calculations. The CSV does not include a separate provenance field or intraday timestamp, so it should be treated as an end-of-day dataset for the stated date and expiry.

## Black–Scholes setting

The notebook illustrates European NIFTY options around a strike of 25,900. The sensitivity figures vary the spot level while holding strike, time to expiry, interest rate, dividend yield, and volatility fixed. The volatility figure compares call and put implied volatility across strikes for the selected expiry. The Greeks are local sensitivities: they describe the approximate effect of a small change in one input while the other inputs remain fixed.

Let `S` be spot, `K` strike, `T` time to expiry in years, `r` the continuously compounded risk-free rate, `q` the continuous dividend yield, and `σ` annualized volatility. Define:

```text
d1 = [ln(S/K) + (r − q + σ²/2)T] / (σ√T)
d2 = d1 − σ√T
```

Here `N(x)` is the standard normal cumulative distribution function and `φ(x)` is its probability density function.

## Delta

Delta measures how much an option price changes for a small change in the underlying spot price. It is the option price's first derivative with respect to `S`:

```text
Call delta = e^(−qT) N(d1)
Put delta  = e^(−qT) [N(d1) − 1]
```

Call delta is generally positive and ranges from approximately 0 to 1. Put delta is generally negative and ranges from approximately −1 to 0. An at-the-money option often has a Delta near, but not necessarily exactly, +0.5 for a call and −0.5 for a put.

![Delta vs Spot](images/delta_vs_spot.png)

**Figure — Delta vs Spot:** The horizontal axis is NIFTY spot and the vertical axis is Delta, with the strike held at 25,900. As spot rises through the strike, call Delta generally rises while put Delta becomes less negative. Far in- or out-of-the-money, Delta approaches its limiting values. The dotted vertical line marks the strike.

## Gamma

Gamma measures how quickly Delta changes as spot moves. It is the second derivative of option value with respect to spot, and is the same for calls and puts with the same strike and expiry in the Black–Scholes model:

```text
Gamma = e^(−qT) φ(d1) / (Sσ√T)
```

Gamma is positive for both calls and puts. It is usually largest near the at-the-money strike and falls as the option moves further in- or out-of-the-money. High Gamma means Delta can change quickly as the underlying moves; this effect is especially pronounced close to expiry.

![Gamma vs Spot](images/gamma_vs_spot.png)

**Figure — Gamma vs Spot:** The curves show Gamma for calls and puts at each spot level. They peak around the strike and are close to one another, illustrating that call and put Gamma match under the same Black–Scholes inputs. The dotted line marks the 25,900 strike.

## Theta

Theta measures the change in option value as time passes, with market inputs otherwise unchanged. It is commonly quoted as a one-day change. For options with continuous dividend yield `q`, annual Theta is:

```text
Call theta = −S e^(−qT) φ(d1)σ/(2√T)
             − rK e^(−rT) N(d2) + qS e^(−qT) N(d1)

Put theta  = −S e^(−qT) φ(d1)σ/(2√T)
             + rK e^(−rT) N(−d2) − qS e^(−qT) N(−d1)
```

The notebook presents Theta per calendar day (annual Theta divided by 365). Long options often have negative Theta: all else equal, their time value tends to erode as expiry approaches. The actual sign and size depend on moneyness, rates, dividends, and the other inputs.

![Daily Theta vs Spot](images/theta_vs_spot.png)

**Figure — Daily Theta vs Spot:** The vertical axis is daily Theta as spot changes around the fixed strike. The curves show that time decay varies with moneyness; the dotted line identifies the strike. Theta is a time sensitivity, so interpret the plotted values as approximate one-day changes, not annual changes.

## Vega

Vega measures how much an option value changes when implied volatility changes, holding other inputs fixed:

```text
Vega = S e^(−qT) φ(d1) √T
```

The formula above is the change for a 1.00 change in volatility (100 percentage points). The notebook reports Vega per one volatility percentage point, so it divides this value by 100. Vega is generally positive for both long calls and long puts, and is often greatest near the money. Longer-dated options usually have greater Vega because more time remains for volatility to affect the payoff.

![Vega vs Spot](images/vega_vs_spot.png)

**Figure — Vega vs Spot:** The curves show one-percentage-point Vega against spot, with strike fixed at 25,900. Vega is typically highest near the strike and lower farther away. Call and put Vegas are equal for matching Black–Scholes inputs.

## Volatility smile

Implied volatility is the volatility value that makes an option-pricing model reproduce an observed market option price. A volatility smile plots implied volatility against strike for options with the same underlying and expiry. If the implied volatility differs across strikes, the market prices do not reflect the constant-volatility assumption of the basic Black–Scholes model. A symmetric U-shape is called a smile; a curve that is higher on one side is often called a skew or smirk.

![Volatility Smile](images/volatility_smile.png)

**Figure — Volatility vs Strike:** The scatter points show the call and put implied volatilities by strike for the selected expiry. The vertical dotted line marks strike 25,900. Read the pattern across strikes as the market's relative pricing of tail and near-the-money risk. The figure is a single-expiry snapshot; it does not by itself explain why the smile or skew exists or show how it changes over time.

## Put–call parity (call–put duality)

For European calls and puts with the same underlying, strike, and expiry, put–call parity links their prices to the spot price, risk-free rate, and dividend yield:

```text
C − P = S e^(−qT) − K e^(−rT)
```

Here `C` and `P` are the call and put prices, `S` is spot, `K` is strike, `T` is time to expiry in years, `r` is the continuously compounded risk-free rate, and `q` is the continuous dividend yield. The relation follows from matching the expiry payoffs of a call combined with a discounted strike payment and a put combined with the dividend-adjusted underlying. It is a no-arbitrage relationship for European options under the stated assumptions.

![Put–Call Parity](images/put_call_parity.png)

**Figure — Duality of Call and Put Options:** The figure compares the market call-minus-put values with the theoretical parity relationship. Points or curves near the parity line indicate consistency with the relationship; departures can arise from bid–ask spreads, asynchronous or stale quotes, discrete dividends, and other market frictions. Compare contracts with matching strike and expiry, and make sure all prices and discounting inputs use consistent units.

## Reading the scales

Delta is option-price units per one spot point; Gamma is Delta change per one spot point; Theta is option-price units per calendar day in these figures; and Vega is option-price units per one percentage-point change in volatility. These are local, model-based approximations. For large moves, changing time, or simultaneous changes in market inputs, the actual price change can differ from a Greek-based estimate.
