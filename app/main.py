from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from decimal import Decimal, getcontext
from typing import Dict, List, Optional
import random

from simulation.engine import (
    SimulationConfig,
    run_simulation,
    run_financial_oracle,
    PetSnapshot,
)

getcontext().prec = 28

app = FastAPI(title="Future Wallet Simulation Engine")

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "result": None,
            "oracle_result": None,
        },
    )


@app.post("/simulate", response_class=HTMLResponse)
async def simulate(
    request: Request,
    years: int = Form(5),
    initial_balance: Decimal = Form(10000),
    monthly_salary: Decimal = Form(5000),
    monthly_rent: Decimal = Form(2000),
    monthly_other_expenses: Decimal = Form(1000),
    monthly_debt_payment: Decimal = Form(500),
    goal: str = Form("debt_free"),
    seed: int = Form(42),
    run_oracle_flag: Optional[str] = Form(None),
):
    total_days = years * 365

    base_cfg = SimulationConfig(
        years=years,
        days=total_days,
        initial_balance=initial_balance,
        monthly_salary=monthly_salary,
        monthly_rent=monthly_rent,
        monthly_expenses=monthly_other_expenses,
        monthly_debt_payment=monthly_debt_payment,
        goal=goal,
        seed=seed,
    )

    sim_result = run_simulation(base_cfg)

    oracle_result = None
    if run_oracle_flag is not None:
        oracle_result = run_financial_oracle(base_cfg)

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "result": sim_result,
            "oracle_result": oracle_result,
        },
    )


@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)

