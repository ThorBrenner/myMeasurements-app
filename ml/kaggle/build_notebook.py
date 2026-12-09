# ruff: noqa: E501  (long Portuguese prose strings for the notebook text)
"""Generate ``bodym_finetune.ipynb`` for Kaggle from the scripts in ``ml/``.

The notebook embeds ``baseline_hw.py``, ``preprocess.py`` and
``train_finetune.py`` with ``%%writefile`` so it is self-contained and the
code has a single source of truth. Re-run this script after editing them.

Usage
-----
    python ml/kaggle/build_notebook.py
"""

from __future__ import annotations

import json
from pathlib import Path

ML = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "bodym_finetune.ipynb"
SCRIPTS = ["baseline_hw.py", "preprocess.py", "train_finetune.py"]

INTRO = """# BodyM: fine-tuning dos backbones (experimento 3)

Notebook gerado por `ml/kaggle/build_notebook.py` a partir dos scripts de `ml/`. **Não edite o código aqui:** edite os scripts no repositório e gere de novo.

**Antes de rodar**
1. Settings → Accelerator: **GPU T4 x2** (ou P100). O treino usa uma GPU.
2. Settings → Internet: **On** (baixa o BodyM do bucket público `amazon-bodym` e os pesos ImageNet).
3. Run All. Cada rodada imprime o erro de validação por época.

**O que ele faz.** Treina quatro configurações com a mesma divisão por pessoa e mede o erro médio (cm, por foto) nos Test Sets A e B:

| Rodada | Backbone | Augmentation | Gênero |
|---|---|---|---|
| `A_frozen_crop` | congelado | não | não |
| `B_unfrozen` | treinado | não | não |
| `C_unfrozen_aug` | treinado | sim | não |
| `D_unfrozen_aug_gender` | treinado | sim | sim |

`A` serve de conferência: deve ficar perto de 1,35 / 1,58 cm (experimento 2, que usava imagens sem recorte). Referências: regressão linear só com altura e peso = 1,62 / 1,74 cm; `bmnet.pth` atual = 2,42 / 2,57 cm.

**Licença.** O BodyM é de uso não comercial (conferir o texto). Use estes resultados para pesquisa; **não** publique os pesos como produto comercial."""

DOWNLOAD = """import csv
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BASE = "https://amazon-bodym.s3.amazonaws.com"
DATA = Path("data")


def fetch(job):
    url, dest = job
    if dest.exists() and dest.stat().st_size > 0:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(4):
        try:
            urllib.request.urlretrieve(url, dest)
            return
        except Exception:
            if attempt == 3:
                raise


jobs = []
for split in ("train", "testA", "testB"):
    for name in ("hwg_metadata", "measurements", "subject_to_photo_map"):
        jobs.append((f"{BASE}/{split}/{name}.csv", DATA / split / f"{name}.csv"))
for split in ("train", "testA", "testB"):
    fetch(next(j for j in jobs if j[1] == DATA / split / "subject_to_photo_map.csv"))
    with open(DATA / split / "subject_to_photo_map.csv", newline="") as f:
        ids = sorted({r["photo_id"] for r in csv.DictReader(f)})
    for view in ("mask", "mask_left"):
        jobs += [(f"{BASE}/{split}/{view}/{i}.png", DATA / split / view / f"{i}.png") for i in ids]

with ThreadPoolExecutor(32) as pool:
    list(pool.map(fetch, jobs))

for split in ("train", "testA", "testB"):
    print(split, {v: len(list((DATA / split / v).glob("*.png"))) for v in ("mask", "mask_left")})"""

GPU = """import torch

print("torch", torch.__version__, "| cuda:", torch.cuda.is_available())
if torch.cuda.is_available():
    print(torch.cuda.get_device_name(0))
else:
    print("ATENÇÃO: sem GPU. Ative o acelerador em Settings, ou o treino levará horas.")"""

RUNS = [
    ("A_frozen_crop", "--freeze"),
    ("B_unfrozen", ""),
    ("C_unfrozen_aug", "--aug"),
    ("D_unfrozen_aug_gender", "--aug --gender"),
]

SUMMARY = """import json
from pathlib import Path

import pandas as pd

rows = []
for f in sorted(Path("runs").glob("*.json")):
    r = json.loads(f.read_text())
    rows.append(
        {
            "run": r["name"],
            "best_epoch": r["best_epoch"] + 1,
            "val_mae": round(r["val_mae"], 3),
            "test_A": round(r["testA"]["mean"], 3),
            "test_B": round(r["testB"]["mean"], 3),
        }
    )
rows += [
    {"run": "ref: regressão linear (altura, peso)", "test_A": 1.62, "test_B": 1.74},
    {"run": "ref: exp. 2 ridge, sem recorte", "test_A": 1.35, "test_B": 1.58},
    {"run": "ref: bmnet.pth atual", "test_A": 2.42, "test_B": 2.57},
]
display(pd.DataFrame(rows).set_index("run"))

# Per-measure table for the best run (by validation MAE).
best = min((json.loads(f.read_text()) for f in Path("runs").glob("*.json")), key=lambda r: r["val_mae"])
print("melhor por validação:", best["name"])
display(pd.DataFrame({"testA": best["testA"], "testB": best["testB"]}).round(2))"""

OUTPUT = """## Resultados

Os arquivos ficam em `/kaggle/working/runs/`: um `.json` por rodada (erro por medida e histórico por época) e um `.pt` (pesos + coeficientes da regressão linear). **Baixe a pasta `runs/` pelo painel Output** antes de fechar a sessão e coloque em `ml/runs/` do repositório (ela é ignorada pelo git).

Compare com as referências da tabela acima. Se `A` ficar muito diferente de ~1,35 / 1,58 cm, desconfie do pré-processamento antes de tirar conclusões das rodadas `B` a `D`."""


def code(src: str) -> dict:
    """Build a code cell."""
    return {
        "cell_type": "code",
        "metadata": {},
        "execution_count": None,
        "outputs": [],
        "source": src.splitlines(keepends=True),
    }


def md(src: str) -> dict:
    """Build a markdown cell."""
    return {"cell_type": "markdown", "metadata": {}, "source": src.splitlines(keepends=True)}


def main() -> None:
    """Write the notebook next to this script."""
    cells = [md(INTRO), code(GPU)]
    cells.append(md("## Código\n\nOs três arquivos abaixo vêm de `ml/` no repositório."))
    for name in SCRIPTS:
        body = (ML / name).read_text(encoding="utf-8").replace("\r\n", "\n")
        cells.append(code(f"%%writefile {name}\n{body}"))
    cells.append(
        md("## Dados\n\nBaixa o BodyM (cerca de 160 MB) para `data/`. Pula o que já existe.")
    )
    cells.append(code(DOWNLOAD))
    cells.append(
        md("## Treino\n\nAjuste `EPOCHS` se precisar encurtar. Cada rodada salva seu resultado.")
    )
    cells.append(code("EPOCHS = 25"))
    for name, flags in RUNS:
        cells.append(code(f"!python train_finetune.py --name {name} {flags} --epochs $EPOCHS"))
    cells.append(md("## Resumo"))
    cells.append(code(SUMMARY))
    cells.append(md(OUTPUT))

    nb = {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 4,
    }
    OUT.write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {OUT} ({len(cells)} cells)")


if __name__ == "__main__":
    main()
