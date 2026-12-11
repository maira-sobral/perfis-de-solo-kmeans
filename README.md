# Perfis de solo com K-Means

> **EN:** Unsupervised learning project. Using 2,160 hourly sensor readings from a simulated farm, K-Means (k = 5, chosen by the elbow method) found five recurring soil profiles, each translated into a management recommendation (irrigate, fertilize, fix the pH or just monitor).

Projeto desenvolvido na graduação em Inteligência Artificial da **FIAP** (2026), como parte do projeto em grupo *FarmTech Solutions*. Este repositório traz a **minha parte**: a clusterização dos perfis de solo e a página do painel em Streamlit que exibe esses perfis.

## Objetivo

Descobrir, **sem rótulo nenhum**, perfis recorrentes de condição do solo no histórico de leituras dos sensores e traduzir cada perfil numa recomendação de manejo: irrigar, adubar, corrigir o pH ou apenas monitorar.

## Como foi feito

1. **Preparação dos dados:** do histórico de 2.160 leituras horárias (29/07 a 26/10/2026) foram selecionadas **umidade, pH, fósforo e potássio**. As quatro variáveis foram padronizadas com `StandardScaler`, porque sem isso a umidade (0 a 100) dominaria o pH e os indicadores 0/1 de nutrientes.
2. **Escolha do número de grupos (método do cotovelo):** K-Means de k = 1 a 8, medindo a inércia de cada um.

   | k | inércia | queda |
   |---|---|---|
   | 1 | 8.640 | – |
   | 2 | 6.468 | 2.172 |
   | 3 | 4.410 | 2.057 |
   | 4 | 3.068 | 1.343 |
   | **5** | **2.233** | **834** |
   | 6 | 1.888 | 345 |
   | 7 | 1.674 | 214 |
   | 8 | 1.473 | 201 |

   Até k = 5 cada grupo novo reduz bastante a inércia; depois disso a queda fica pequena. **Escolhi k = 5.**
3. **Clusterização:** K-Means com k = 5 (`n_init=10`, `random_state=42`).
4. **Leitura agronômica:** cada grupo recebe um nome e um manejo a partir das médias das variáveis (função `nomear()`).

![Cotovelo](evidencias/cotovelo.png)

## Perfis encontrados

| Perfil | Leituras | Umidade média | pH médio | P OK | K OK | Bomba ligada | Manejo recomendado |
|---|---|---|---|---|---|---|---|
| Seco e pobre | 742 | 34,2% | 6,5 | 0% | 0% | 36,8% | Irrigar e adubar (P e K) |
| Ácido e pobre | 697 | 36,7% | 3,6 | 0% | 0% | 0,0% | Corrigir o pH (calagem) e adubar; não irrigar |
| Úmido e pobre | 531 | 47,9% | 5,3 | 0% | 0% | 2,6% | Não irrigar; adubar (P e K) e monitorar |
| Com fósforo, sem potássio | 97 | 38,4% | 5,4 | 100% | 0% | 21,6% | Adubar com potássio (K) |
| Com potássio, sem fósforo | 93 | 36,8% | 5,6 | 5% | 100% | 26,9% | Adubar com fósforo (P) |

![Dispersão dos perfis](evidencias/dispersao_clusters.png)

**O que os dados mostram:**
- **Seco e pobre** é o perfil em que a bomba de irrigação mais liga (37% das leituras): o K-Means encontrou sozinho o perfil em que a irrigação acontece.
- **Ácido e pobre** é quase tão seco quanto o anterior, mas a bomba **nunca** liga. Com o pH muito baixo, irrigar não resolve: o manejo é corrigir o solo antes.
- Em **91% das leituras faltam fósforo e potássio ao mesmo tempo**, então a adubação é a recomendação mais frequente.

## Perfil predominante ao longo do tempo

![Perfis por semana](evidencias/periodos.png)

O perfil *Seco e pobre* predominou na maior parte das semanas. O *Ácido e pobre* voltou a liderar nas duas últimas semanas, sinal de que a acidez do solo piorou no fim do período.

## Painel em Streamlit

No projeto completo, a página **Perfis de Solo** do painel lê as leituras de um banco Oracle, refaz a padronização e o K-Means e mostra o perfil atual de cada talhão com o manejo recomendado.

![Painel com os perfis](evidencias/painel_perfis.png)

Vídeo de demonstração: [youtu.be/umLRiYPx9Fc](https://youtu.be/umLRiYPx9Fc)

## Como executar

```bash
pip install -r requirements.txt
python perfis_solo.py
```

O script lê `data/leituras_tratadas.csv` (dados simulados de sensores) e salva os gráficos e o `perfis.csv` na pasta `evidencias/`.

## Tecnologias

Python · pandas · scikit-learn (K-Means, StandardScaler) · matplotlib · Streamlit
