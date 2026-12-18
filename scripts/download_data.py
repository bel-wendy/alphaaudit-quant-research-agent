"""Télécharge les rendements long-short des signaux (Open Source Asset Pricing).

Deux façons de faire :
  1) automatique :  python scripts/download_data.py
     (télécharge PredictorPortsFull.parquet depuis le jeu Hugging Face OpenSourceAP/CrossSection)
  2) manuelle :     python scripts/download_data.py --from-csv chemin/vers/fichier.csv
     (fichier téléchargé à la main sur https://www.openassetpricing.com, format long
      signalname/port/date/ret ou format large date + une colonne par signal)

Sortie : data/returns_ls.csv avec les colonnes signal, date (AAAA-MM), ret (en % par mois).
"""
import argparse
import sys
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from alphaaudit.config import RETURNS_PATH  # noqa: E402


HF_URL = ("https://huggingface.co/datasets/OpenSourceAP/CrossSection/resolve/"
          "{release}/Portfolios/Full%20Sets%20OP/PredictorPortsFull.parquet")


def download_parquet(release):
    raw_path = RETURNS_PATH.parent / "PredictorPortsFull.parquet"
    if not raw_path.exists():
        url = HF_URL.format(release=release)
        print("Téléchargement :", url)
        r = requests.get(url, timeout=600)
        r.raise_for_status()
        raw_path.write_bytes(r.content)
    return pd.read_parquet(raw_path)


def from_long(df):
    df = df.rename(columns={c: c.lower() for c in df.columns})
    if "port" in df.columns:
        df = df[df["port"].astype(str).str.upper() == "LS"]
    df = df.rename(columns={"signalname": "signal"})
    missing = {"signal", "date", "ret"} - set(df.columns)
    if missing or df.empty:
        raise SystemExit(f"Format inattendu : colonnes absentes {sorted(missing)}, {len(df)} lignes long-short.")
    return df[["signal", "date", "ret"]]


def from_wide(df):
    date_col = [c for c in df.columns if c.lower() in ("date", "yyyymm")][0]
    df = df.melt(id_vars=date_col, var_name="signal", value_name="ret")
    return df.rename(columns={date_col: "date"})


def normalize(df):
    df = df.dropna(subset=["ret"]).copy()
    # date -> AAAA-MM (accepte 2020-01-31, 202001, Timestamp...)
    d = df["date"].astype(str).str.replace("-", "").str[:6]
    df["date"] = d.str[:4] + "-" + d.str[4:6]
    df["ret"] = df["ret"].astype(float)
    # Les rendements OSAP sont en % par mois. Si on reçoit des décimales, on convertit.
    if df["ret"].abs().median() < 0.2:
        print("Rendements détectés en décimales : conversion en %.")
        df["ret"] = df["ret"] * 100
    return df.sort_values(["signal", "date"]).reset_index(drop=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--from-csv", default=None)
    parser.add_argument("--release", default="Data-Release-2026.10", help="branche Hugging Face")
    args = parser.parse_args()

    if args.from_csv:
        raw = pd.read_csv(args.from_csv)
        long_format = {"signalname", "ret"} <= {c.lower() for c in raw.columns}
        df = from_long(raw) if long_format else from_wide(raw)
    else:
        df = from_long(download_parquet(args.release))   # portefeuilles "original paper", jambe LS

    df = normalize(df)
    RETURNS_PATH.parent.mkdir(exist_ok=True)
    df.to_csv(RETURNS_PATH, index=False)
    print(f"{df['signal'].nunique()} signaux, de {df['date'].min()} à {df['date'].max()}, "
          f"{len(df)} lignes -> {RETURNS_PATH}")
    print("Exemple Mom12m :", df[df.signal == "Mom12m"].tail(3).to_dict("records"))


if __name__ == "__main__":
    main()
