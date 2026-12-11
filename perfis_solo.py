"""Ir Além II — Perfis de solo por clusterização (K-Means).

Lê o histórico tratado de leituras dos sensores (o mesmo carregado no Oracle),
padroniza umidade, pH, fósforo e potássio, escolhe o número de grupos pelo
método do cotovelo, descreve cada perfil com uma recomendação de manejo e
salva os gráficos em evidencias/.

Uso:
    python perfis_solo.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # gera os PNGs sem abrir janela
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

PASTA = Path(__file__).resolve().parent
CSV = PASTA / "data" / "leituras_tratadas.csv"
SAIDA = PASTA / "evidencias"

COLUNAS = ["umidade", "ph", "fosforo_ok", "potassio_ok"]
K_ESCOLHIDO = 5  # cotovelo (ver evidencias/cotovelo.png)


def nomear(medias: pd.DataFrame) -> dict:
    """Nome e recomendação de manejo de cada grupo, a partir das médias dele."""
    sem_nutriente = medias[(medias["fosforo_ok"] < 0.5) & (medias["potassio_ok"] < 0.5)
                           & (medias["ph"] >= 4.5)]
    perfis, contagem = {}, {}
    for grupo, m in medias.iterrows():
        if m["fosforo_ok"] >= 0.5 and m["potassio_ok"] >= 0.5:
            nome, manejo = "Bem nutrido", "Apenas monitorar"
        elif m["fosforo_ok"] >= 0.5:
            nome, manejo = "Com fósforo, sem potássio", "Adubar com potássio (K)"
        elif m["potassio_ok"] >= 0.5:
            nome, manejo = "Com potássio, sem fósforo", "Adubar com fósforo (P)"
        elif m["ph"] < 4.5:
            nome, manejo = "Ácido e pobre", "Corrigir o pH (calagem) e adubar; não irrigar"
        elif grupo == sem_nutriente["umidade"].idxmin():
            nome, manejo = "Seco e pobre", "Irrigar e adubar (P e K)"
        elif grupo == sem_nutriente["umidade"].idxmax():
            nome, manejo = "Úmido e pobre", "Não irrigar; adubar (P e K) e monitorar"
        else:
            nome, manejo = "Moderado e pobre", "Adubar (P e K) e monitorar a umidade"
        contagem[nome] = contagem.get(nome, 0) + 1
        if contagem[nome] > 1:
            nome = f"{nome} {contagem[nome]}"
        perfis[grupo] = (nome, manejo)
    return perfis


def main() -> None:
    SAIDA.mkdir(exist_ok=True)

    # 1. Preparação: seleciona as variáveis e padroniza as escalas
    df = pd.read_csv(CSV)
    df["dt_leitura"] = pd.to_datetime(df["timestamp_simulado"], utc=True).dt.tz_localize(None)
    df = df.dropna(subset=COLUNAS)
    X = StandardScaler().fit_transform(df[COLUNAS])

    # 2. Método do cotovelo
    ks = range(1, 9)
    inercias = [KMeans(n_clusters=k, n_init=10, random_state=42).fit(X).inertia_ for k in ks]
    print("k  inércia   queda")
    for k, i in zip(ks, inercias):
        queda = "" if k == 1 else f"{inercias[k - 2] - i:8.0f}"
        print(f"{k}  {i:8.0f} {queda}")
    plt.figure(figsize=(7, 4))
    plt.plot(list(ks), inercias, marker="o")
    plt.axvline(K_ESCOLHIDO, color="gray", linestyle="--", label=f"k escolhido = {K_ESCOLHIDO}")
    plt.xlabel("Número de grupos (k)")
    plt.ylabel("Inércia")
    plt.title("Método do cotovelo")
    plt.legend()
    plt.tight_layout()
    plt.savefig(SAIDA / "cotovelo.png", dpi=120)
    plt.close()

    # 3. K-Means com o k escolhido + nome e manejo de cada perfil
    df["grupo"] = KMeans(n_clusters=K_ESCOLHIDO, n_init=10, random_state=42).fit(X).labels_
    perfis = nomear(df.groupby("grupo")[COLUNAS].mean())
    df["perfil"] = df["grupo"].map(lambda g: perfis[g][0])
    df["manejo"] = df["grupo"].map(lambda g: perfis[g][1])

    resumo = df.groupby(["perfil", "manejo"]).agg(
        leituras=("umidade", "size"),
        umidade_media=("umidade", "mean"),
        ph_medio=("ph", "mean"),
        pct_fosforo_ok=("fosforo_ok", "mean"),
        pct_potassio_ok=("potassio_ok", "mean"),
        pct_bomba_ligada=("bomba_ligada", "mean"),
    ).reset_index()
    for col in ["pct_fosforo_ok", "pct_potassio_ok", "pct_bomba_ligada"]:
        resumo[col] = resumo[col] * 100
    resumo = resumo.round(1)
    resumo.to_csv(SAIDA / "perfis.csv", index=False)
    print("\n", resumo.to_string(index=False))

    # 4. Dispersão por cluster (umidade × pH)
    plt.figure(figsize=(8, 5))
    for nome, grupo in df.groupby("perfil"):
        plt.scatter(grupo["umidade"], grupo["ph"], s=10, alpha=0.6, label=nome)
    plt.xlabel("Umidade (%)")
    plt.ylabel("pH")
    plt.title(f"Perfis de solo (K-Means, k = {K_ESCOLHIDO})")
    plt.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(SAIDA / "dispersao_clusters.png", dpi=120)
    plt.close()

    # 5. Em quais períodos cada perfil predominou (% das leituras por semana)
    df["semana"] = df["dt_leitura"].dt.to_period("W").dt.start_time
    tabela = pd.crosstab(df["semana"], df["perfil"], normalize="index") * 100
    tabela.index = tabela.index.strftime("%d/%m")
    tabela.plot(kind="bar", stacked=True, figsize=(10, 5), width=0.85)
    plt.ylabel("% das leituras da semana")
    plt.xlabel("Semana (início)")
    plt.title("Perfil de solo predominante ao longo do tempo")
    plt.legend(fontsize=8, bbox_to_anchor=(1.01, 1), loc="upper left")
    plt.tight_layout()
    plt.savefig(SAIDA / "periodos.png", dpi=120)
    plt.close()
    predominante = tabela.idxmax(axis=1)
    print("\nPerfil predominante por semana:")
    print(predominante.to_string())

    print(f"\nImagens e perfis.csv salvos em {SAIDA}")


if __name__ == "__main__":
    main()
