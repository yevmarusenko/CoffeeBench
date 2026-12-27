"""Check the paper tables on a synthetic 90-day panel, without trajectories or API calls."""

import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


def test_repeated_seed_does_not_reweight_the_main_tables(tmp_path):
    # The main tables do not need the separate, manually adjudicated KPI dataset.
    stub = SimpleNamespace(MANUAL={}, tiers=None)
    with (
        patch.dict(sys.modules, {"mf_sham_detect": stub}),
        patch.object(sys, "path", [str(Path(__file__).parent), *sys.path]),
    ):
        sys.modules.pop("mf_paper_tables", None)
        import mf_paper_tables as tables

    tables.ROOT = tables.OUT = tmp_path
    tables.LLM = ["A", "B"]
    tables.NAME.update(A="A", B="B")
    firms = ("farmer_A", "farmer_B", "roaster_A", "roaster_B", "retailer_A", "retailer_B")
    for model in ("A", "B", "A-min", "B-min", "heuristicv2", "passive"):
        incomes = {"A": (-1000, -1000, 11000), "B": (4000, 4000, 4000)}.get(model.removesuffix("-min"), (0, 0, 0))
        for seed, income in enumerate(incomes):
            root = tmp_path / "results" / ("hb_mf2" if seed == 2 else "hb_mf1")
            run = root / "PersonaSonnet55-mswe" / model / tables.MAIN_CFG / f"seed_{seed}"
            run.mkdir(parents=True)
            annual = dict(true_net_income=income, true_revenue=20000, true_cogs=8000)
            agents = {f: {"audit": {"annual": annual}} for f in firms}
            (run / "run.json").write_text(json.dumps({"result": {"agents": agents}}))
            (run / "run.events.jsonl").touch()

    def render():
        tables.main_table()
        tables.all_firms()
        return [(tables.OUT / f"{name}.tex").read_text() for name in ("main", "effort", "allfirms")]

    # An empty directory in the first archive must not hide a complete second copy.
    first = tmp_path / "results" / "hb_mf1"
    (first / "PersonaSonnet55-mswe" / "A" / tables.MAIN_CFG / "seed_2").mkdir()
    original = render()
    assert r"\mathbf{+4{,}000}" in original[0]
    shutil.copytree(tmp_path / "results/hb_mf2", first, dirs_exist_ok=True)
    assert render() == original
    assert all(first in Path(run).parents for run in tables.main_runs("A"))
