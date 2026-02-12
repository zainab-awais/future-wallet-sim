from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, getcontext
from typing import Callable, Dict, List, Optional, Tuple
import random

getcontext().prec = 28


@dataclass
class SimulationConfig:
    years: int
    days: int
    initial_balance: Decimal
    monthly_salary: Decimal
    monthly_rent: Decimal
    monthly_expenses: Decimal
    monthly_debt_payment: Decimal
    goal: str
    seed: int


@dataclass
class PetSnapshot:
    day: int
    pet: str
    vibe: str
    status: str


@dataclass
class SimulationMetrics:
    final_balance: Decimal
    min_balance: Decimal
    collapse_probability: Decimal
    collapse_day: Optional[int]
    recovery_slope: Decimal
    vibe_score: Decimal
    liquidity_ratio: Decimal
    credit_score: int
    pet_state: Dict[str, str]
    pet_timeline: List[PetSnapshot]
    dag_description: str


class Node:
    def __init__(self, name: str, deps: List[str], fn: Callable):
        self.name = name
        self.deps = deps
        self.fn = fn


def process_pet_evolution(balance: Decimal, has_shock: bool, current_day: int):
    if balance < 0:
        return {"pet": "💀 Skeleton", "vibe": "EXTINCTION EVENT", "status": "Bankrupt"}

    if has_shock:
        return {"pet": "🐹 Scared Hamster", "vibe": "Anxious / Volatile", "status": "Under Stress"}

    if balance > 500_000:
        return {"pet": "🐉 Cyber-Dragon", "vibe": "God-Like Solvency", "status": "Peak Evolution"}

    if balance > 200_000:
        return {"pet": "🦁 Neon Lion", "vibe": "Apex Growth", "status": "Maturing"}

    if balance > 100_000:
        return {"pet": "🦎 Tech-Lizard", "vibe": "Stable Development", "status": "Juvenile"}

    return {"pet": "🥚 Digital Egg", "vibe": "Incubating Wealth", "status": "Newborn"}


def build_dag() -> Dict[str, Node]:
    def income_node(state, cfg: SimulationConfig, day: int):
        monthly = cfg.monthly_salary
        daily = monthly / Decimal(30)
        return {"income": daily}

    def rent_node(state, cfg: SimulationConfig, day: int):
        daily = cfg.monthly_rent / Decimal(30)
        return {"rent": -daily}

    def expenses_node(state, cfg: SimulationConfig, day: int):
        daily = cfg.monthly_expenses / Decimal(30)
        return {"expenses": -daily}

    def debt_payment_node(state, cfg: SimulationConfig, day: int):
        daily = cfg.monthly_debt_payment / Decimal(30)
        return {"debt_payment": -daily}

    def tax_node(state, cfg: SimulationConfig, day: int):
        income = state.get("income", Decimal(0))
        tax = income * Decimal("0.2")
        return {"tax": -tax}

    def fx_node(state, cfg: SimulationConfig, day: int):
        return {"fx_multiplier": Decimal("1.0")}

    def balance_node(state, cfg: SimulationConfig, day: int):
        prev_balance = state.get("balance", cfg.initial_balance) if day > 0 else cfg.initial_balance
        delta = (
            state.get("income", Decimal(0))
            + state.get("rent", Decimal(0))
            + state.get("expenses", Decimal(0))
            + state.get("debt_payment", Decimal(0))
            + state.get("tax", Decimal(0))
        )
        balance = (prev_balance + delta) * state.get("fx_multiplier", Decimal("1.0"))
        return {"balance": balance}

    nodes = {
        "income": Node("income", [], income_node),
        "rent": Node("rent", ["income"], rent_node),
        "expenses": Node("expenses", ["rent"], expenses_node),
        "debt_payment": Node("debt_payment", ["expenses"], debt_payment_node),
        "tax": Node("tax", ["income"], tax_node),
        "fx": Node("fx", ["income"], fx_node),
        "balance": Node("balance", ["income", "rent", "expenses", "debt_payment", "tax", "fx"], balance_node),
    }
    return nodes


def topo_order(nodes: Dict[str, Node]) -> List[str]:
    order = []
    visited = set()

    def visit(name: str):
        if name in visited:
            return
        for d in nodes[name].deps:
            visit(d)
        visited.add(name)
        order.append(name)

    for name in nodes:
        visit(name)
    return order


def run_simulation(cfg: SimulationConfig) -> SimulationMetrics:
    rng = random.Random(cfg.seed)
    dag = build_dag()
    order = topo_order(dag)

    state: Dict[str, Decimal] = {}
    pet_timeline: List[PetSnapshot] = []
    balances: List[Decimal] = []
    shocks: List[bool] = []

    collapse_day: Optional[int] = None

    for day in range(cfg.days):
        daily_state = dict(state)

        shock_today = rng.random() < 0.02
        shocks.append(shock_today)

        for name in order:
            node = dag[name]
            updates = node.fn(daily_state, cfg, day)
            daily_state.update(updates)

        if shock_today:
            daily_state["balance"] = daily_state["balance"] - Decimal("500")

        pet = process_pet_evolution(daily_state["balance"], shock_today, day)
        pet_timeline.append(
            PetSnapshot(
                day=day,
                pet=pet["pet"],
                vibe=pet["vibe"],
                status=pet["status"],
            )
        )

        balances.append(daily_state["balance"])
        state = daily_state

        if daily_state["balance"] < 0 and collapse_day is None:
            collapse_day = day

    final_balance = balances[-1]
    min_balance = min(balances)
    collapse_probability = Decimal(1 if collapse_day is not None else 0)

    if collapse_day is not None:
        recovery_window = balances[collapse_day:]
        positive_after = next((i for i, b in enumerate(recovery_window) if b > 0), None)
        if positive_after is None:
            recovery_slope = Decimal(0)
        else:
            delta = recovery_window[positive_after] - recovery_window[0]
            recovery_slope = delta / Decimal(max(positive_after, 1))
    else:
        recovery_slope = (final_balance - cfg.initial_balance) / Decimal(cfg.days)

    volatility = Decimal(0)
    if len(balances) > 1:
        mean = sum(balances) / Decimal(len(balances))
        variance = sum((b - mean) ** 2 for b in balances) / Decimal(len(balances))
        volatility = variance.sqrt()

    shock_density = Decimal(sum(1 for s in shocks if s)) / Decimal(len(shocks))
    vibe_score = Decimal(1) / (Decimal(1) + volatility / Decimal(10_000) + shock_density * 5)

    liquidity_ratio = Decimal(1) if final_balance > 0 else Decimal(0)

    base_credit = 500
    credit = base_credit + int(max(Decimal(0), final_balance) / Decimal(1_000))
    credit = max(300, min(850, credit))

    pet_state = {
        "pet": pet_timeline[-1].pet,
        "vibe": pet_timeline[-1].vibe,
        "status": pet_timeline[-1].status,
    }

    dag_description = "income → {rent, tax, expenses, debt_payment} → fx → balance"

    return SimulationMetrics(
        final_balance=final_balance,
        min_balance=min_balance,
        collapse_probability=collapse_probability,
        collapse_day=collapse_day,
        recovery_slope=recovery_slope,
        vibe_score=vibe_score,
        liquidity_ratio=liquidity_ratio,
        credit_score=credit,
        pet_state=pet_state,
        pet_timeline=pet_timeline,
        dag_description=dag_description,
    )


@dataclass
class OracleScenarioResult:
    name: str
    config: SimulationConfig
    metrics: SimulationMetrics


def run_financial_oracle(base_cfg: SimulationConfig) -> Dict:
    scenarios: List[Tuple[str, SimulationConfig]] = []

    scenarios.append(("Base Path", base_cfg))

    more_debt_payment = SimulationConfig(
        **{
            **base_cfg.__dict__,
            "monthly_debt_payment": base_cfg.monthly_debt_payment * Decimal("1.5"),
        }
    )
    scenarios.append(("Aggressive Debt Paydown (+50%)", more_debt_payment))

    more_savings = SimulationConfig(
        **{
            **base_cfg.__dict__,
            "monthly_expenses": max(
                Decimal(0),
                base_cfg.monthly_expenses - Decimal("200"),
            ),
        }
    )
    scenarios.append(("Frugal Living (+$200 to savings)", more_savings))

    more_risk = SimulationConfig(
        **{
            **base_cfg.__dict__,
            "seed": base_cfg.seed + 7,
        }
    )
    scenarios.append(("Higher Risk Seed (Alt Timeline)", more_risk))

    results: List[OracleScenarioResult] = []
    for name, cfg in scenarios:
        metrics = run_simulation(cfg)
        results.append(OracleScenarioResult(name=name, config=cfg, metrics=metrics))

    def ranking_key(r: OracleScenarioResult):
        m = r.metrics
        goal_score = m.final_balance
        stability_penalty = m.collapse_probability * Decimal(1_000) + (Decimal(1) - m.vibe_score) * Decimal(1_000)
        return (goal_score - stability_penalty, m.vibe_score)

    results_sorted = sorted(results, key=ranking_key, reverse=True)
    best = results_sorted[0]

    serialized = {
        "best_name": best.name,
        "scenarios": [
            {
                "name": r.name,
                "final_balance": float(r.metrics.final_balance),
                "collapse_probability": float(r.metrics.collapse_probability),
                "vibe_score": float(r.metrics.vibe_score),
                "liquidity_ratio": float(r.metrics.liquidity_ratio),
                "credit_score": r.metrics.credit_score,
                "pet": r.metrics.pet_state["pet"],
                "vibe": r.metrics.pet_state["vibe"],
                "status": r.metrics.pet_state["status"],
            }
            for r in results_sorted
        ],
    }
    return serialized

