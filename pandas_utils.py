import pandas as pd
from typing import List, Dict, Any

def df_to_records(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """
    Converte un DataFrame pandas in lista di dizionari.
    - Chiavi = nomi delle colonne
    - Valori = valori delle celle
    - NaN/NA -> None
    """
    if df is None or df.empty:
        return []
    return df.where(pd.notna(df), None).to_dict(orient="records")


def records_to_df(records: List[Dict[str, Any]]) -> pd.DataFrame:
    """
    Converte una lista di dizionari in DataFrame pandas.
    - Chiavi dei dizionari diventano colonne
    - None resta None (pandas lo mostra come NaN)
    """
    if not records:
        return pd.DataFrame()
    return pd.DataFrame(records)