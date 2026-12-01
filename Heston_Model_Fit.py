import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import torch
from scipy.integrate import quad
from datetime import datetime
from scipy.optimize import least_squares
import plotly.express as px
from pathlib import Path
from scipy.optimize import brentq
from scipy.stats import norm
import plotly.graph_objects as go

# Save generated tables and interactive Plotly HTML files beside this script.
OUTPUT_DIR = Path(__file__).resolve().parent / "results"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Use CPU tensors so NumPy and PyTorch interoperate in the fitting workflow.
device = torch.device("cpu")

# Precompute Gauss-Legendre nodes and weights for the finite Fourier integral.
quad_nodes, quad_weights = np.polynomial.legendre.leggauss(1024)
u_max = 1000.0

u_nodes = torch.tensor(
    (quad_nodes + 1) * (u_max / 2),
    dtype=torch.float64,
    device=device,
)
u_weights = torch.tensor(
    quad_weights * (u_max / 2),
    dtype=torch.float64,
    device=device,
)

# Characteristic function of log spot under the Heston risk-neutral model.
def heston_cf(u, S, T, r, q, params):
    v0, kappa, theta, sigma, rho = params
    u = np.asarray(u, dtype=complex)

    iu = 1j * u
    b = kappa - rho * sigma * iu
    d = np.sqrt(b**2 + sigma**2 * (u**2 + iu))

    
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



# Scalar Fourier pricer, useful for individual quotes and reference checks.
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


# Vectorized characteristic function used to price many quotes at once.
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

# Batch Fourier pricing; gradients are not needed by SciPy least_squares.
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
# Load training quotes. Columns are selected by their positions in the source CSV.
df = pd.read_csv("./data/test.csv")
test_data=np.array(df)
trad_date=np.array(test_data[:,1])
exp_date=np.array(test_data[:,2])
option_type=np.array(test_data[:,3])
strike_price=np.array(test_data[:,4])
option_price=np.array(test_data[:,10])
spot_price=np.array(test_data[:,16])

trad_date = np.array([
    datetime.strptime(x.strip(), "%d-%b-%y").date()
    for x in test_data[:, 1]
])

exp_date = np.array([
    datetime.strptime(x.strip(), "%d-%b-%y").date()
    for x in test_data[:, 2]
])

option_type = test_data[:, 3].astype(str)    
strike_price = test_data[:, 4].astype(float)
option_price = test_data[:, 10].astype(float)  
spot_price = test_data[:, 16].astype(float) 
time_to_expiry = np.array([
    (expiry - trade).days / 365.0
    for trade, expiry in zip(trad_date, exp_date)
], dtype=float)
drift=np.array(test_data[:,17]).astype(float) 
r=np.array(test_data[:,18]).astype(float) 
divident=np.array(test_data[:,19]).astype(float) 


# Return spot-normalized pricing errors for the optimizer.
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

train_indices = np.arange(len(option_price))

# Multiple initial guesses reduce sensitivity to the optimizer starting point.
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

# Fit from each starting point, then retain the lowest-cost result.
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

    print(
        f"Start {i}: cost={candidate.cost:.8g}, "
        f"success={candidate.success}, message={candidate.message}"
    )

best_fit = min(candidates, key=lambda result: result.cost)

print("Lowest training-cost parameters [v0, kappa, theta, sigma, rho]:")
print(best_fit.x)

# Load held-out quotes for validation with the selected training fit.
df = pd.read_csv("./data/validate.csv")
valtest_data=np.array(df)
valtrad_date=np.array(valtest_data[:,1])
valexp_date=np.array(valtest_data[:,2])
valoption_type=np.array(valtest_data[:,3])
valstrike_price=np.array(valtest_data[:,4])
valoption_price=np.array(valtest_data[:,10])
valspot_price=np.array(valtest_data[:,16])
valdrift=np.array(valtest_data[:,17])

valtrad_date = np.array([
    datetime.strptime(x.strip(), "%d-%b-%y").date()
    for x in valtest_data[:, 1]
])

valexp_date = np.array([
    datetime.strptime(x.strip(), "%d-%b-%y").date()
    for x in valtest_data[:, 2]
])

valoption_type = valtest_data[:, 3].astype(str)    
valstrike_price = valtest_data[:, 4].astype(float)
valoption_price = valtest_data[:, 10].astype(float)  
valspot_price = valtest_data[:, 16].astype(float) 
valtime_to_expiry = np.array([
    (expiry - trade).days / 365.0
    for trade, expiry in zip(valtrad_date, valexp_date)
], dtype=float)
valdrift=valtest_data[:, 17].astype(float)
valr=valtest_data[:,18].astype(float)
vald=valtest_data[:,19].astype(float)
model_prices = np.full(len(valoption_price), np.nan)

for start_i in range(0, len(valoption_price), 256):
    batch_idx = np.arange(
        start_i,
        min(start_i + 256, len(valoption_price))
    )

    model_prices[batch_idx] = heston_prices_batch(
        valspot_price[batch_idx],
        valstrike_price[batch_idx],
        valtime_to_expiry[batch_idx],
        valr[batch_idx],
        vald[batch_idx],
        valoption_type[batch_idx],
        best_fit.x,
    ).detach().cpu().numpy()

# Assemble quote-level predictions and error measurements.
valuation = pd.DataFrame({
    "valuation_date": valtrad_date,
    "expiry": valexp_date,
    "option_type": valoption_type,
    "strike": valstrike_price,
    "market_price": valoption_price,
    "model_price": model_prices,
})

valuation["error"] = valuation["model_price"] - valuation["market_price"]
valuation["absolute_error"] = valuation["error"].abs()

print(valuation.to_string(index=False))

summary = (
    valuation.groupby(["valuation_date", "option_type"])
    .agg(
        quotes=("error", "size"),
        mean_market_price=("market_price", "mean"),
        mean_model_price=("model_price", "mean"),
        MAE=("absolute_error", "mean"),
        RMSE=("error", lambda x: np.sqrt(np.mean(x**2))),
        bias=("error", "mean"),
    )
    .reset_index()
)

print(summary.to_string(index=False))
valuation.to_csv("validation_option_valuation.csv", index=False)
summary.to_csv("validation_option_error_summary.csv", index=False)

# Export one standalone, interactive market-versus-model chart per option type.
for kind, title in [("CE", "Calls"), ("PE", "Puts") ]:
    subset = valuation[valuation["option_type"] == kind].copy()
    limit = max(subset["market_price"].max(), subset["model_price"].max())

    fig = px.scatter(
        subset,
        x="market_price",
        y="model_price",
        
        hover_data=["expiry", "strike", "error"],
        opacity=0.65,
        title=f"Validation {title}: market vs Heston prediction",
        labels={
            "market_price": "Market option price",
            "model_price": "Heston predicted price",
            "valuation_date": "Valuation date",
        },
    )

    fig.add_shape(
        type="line",
        x0=0, y0=0, x1=limit, y1=limit,
        line=dict(color="black", dash="dash"),
    )

    fig.update_xaxes(range=[0, limit])
    fig.update_yaxes(range=[0, limit], scaleanchor="x", scaleratio=1)
    fig.add_shape(
        type="line",
        x0=0, y0=0, x1=limit, y1=limit,
        line=dict(color="black", dash="dash"),
    )

    fig.update_xaxes(range=[0, limit])
    fig.update_yaxes(range=[0, limit], scaleanchor="x", scaleratio=1)
    fig.write_html( OUTPUT_DIR/ f"validation_{kind.lower()}_market_vs_heston.html", include_plotlyjs=True, full_html=True)

model_params = best_fit.x

# Black-Scholes price used to invert model prices into implied volatility.
def bs_price(S, K, T, r, q, vol, kind):
    d1 = (np.log(S / K) + (r - q + 0.5 * vol**2) * T) / (vol * np.sqrt(T))
    d2 = d1 - vol * np.sqrt(T)

    if kind == "CE":
        return S * np.exp(-q * T) * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
    return K * np.exp(-r * T) * norm.cdf(-d2) - S * np.exp(-q * T) * norm.cdf(-d1)

# Solve for the volatility that matches a given option price.
def implied_vol(price, S, K, T, r, q, kind):
    if price <= 0 or S <= 0 or K <= 0 or T <= 0:
        return np.nan

    try:
        return brentq(
            lambda vol: bs_price(S, K, T, r, q, vol, kind) - price,
            1e-4, 5.0,
        )
    except ValueError:
        return np.nan

# Build the surface for one valuation date; don't mix dates with different spots.
# Rates and dividend yields are interpolated over the observed expiry curve.
target_day = max(valtrad_date)
day_idx = np.flatnonzero(valtrad_date == target_day)

curve = (
    pd.DataFrame({
        "T": valtime_to_expiry[day_idx],
        "r": valr[day_idx],
        "q": vald[day_idx],
    })
    .groupby("T", as_index=False)
    .median()
    .sort_values("T")
)

spot0 = np.median(valspot_price[day_idx])
observed_moneyness = 100 * (
    valstrike_price[day_idx] / valspot_price[day_idx] - 1
)

m_grid = np.linspace(
    np.percentile(observed_moneyness, 5),
    np.percentile(observed_moneyness, 95),
    41,
)
T_grid = np.linspace(curve["T"].min(), curve["T"].max(), 30)
T_mesh, M_mesh = np.meshgrid(T_grid, m_grid, indexing="ij")

S_grid = np.full(T_mesh.size, spot0)
K_grid = spot0 * (1 + M_mesh.ravel() / 100)
time_grid = T_mesh.ravel()
r_grid = np.repeat(np.interp(T_grid, curve["T"], curve["r"]), len(m_grid))
q_grid = np.repeat(np.interp(T_grid, curve["T"], curve["q"]), len(m_grid))

# Export standalone interactive implied-volatility surfaces for calls and puts.
for kind, label in [("CE", "Call"), ("PE", "Put") ]:
    types_grid = np.full(T_mesh.size, kind)

    prices = heston_prices_batch(
        S_grid, K_grid, time_grid, r_grid, q_grid,
        types_grid, model_params,
    ).detach().cpu().numpy()

    iv_grid = np.array([
        implied_vol(price, S, K, T, r, q, kind)
        for price, S, K, T, r, q
        in zip(prices, S_grid, K_grid, time_grid, r_grid, q_grid)]
    ).reshape(T_mesh.shape) * 100

    fig = go.Figure(data=[
        go.Surface(
            x=m_grid,
            y=T_grid * 365,
            z=iv_grid,
            colorscale="Viridis",
            colorbar=dict(title="Implied vol (%)"),
            connectgaps=False,
        )
    ])

    fig.update_layout(
        title=f"Heston {label} implied-volatility surface — {target_day}",
        scene=dict(
            xaxis_title="Moneyness (strike / spot − 1, %)",
            yaxis_title="Days to expiry",
            zaxis_title="Implied volatility (%)",
        ),
        width=950,
        height=700,
    )
    fig.write_html( OUTPUT_DIR/ f"Implied Volatility_{kind.lower()}_by_heston.html", include_plotlyjs=True, full_html=True)
    

