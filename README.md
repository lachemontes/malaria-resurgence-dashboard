# Malaria Resurgence

[![Tests](https://github.com/lachemontes/malaria-resurgence-dashboard/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/lachemontes/malaria-resurgence-dashboard/actions/workflows/tests.yml)

By Zaide Montes

**[Live demo](https://malaria-resurgence-dashboard-rudye7utl2arqubrimbkou.streamlit.app/)** | **[How I built this](ANALYSIS.md)**

Some countries got malaria incidence down to nearly nothing, then lost that ground. Colombia is one of them: incidence fell from 24 cases per 1,000 people at risk in 2000 to a low of about 5.5 in 2014, then climbed back to around 15 by 2024. This dashboard finds that pattern across countries, and compares it directly against Africa, which carries the large majority of the world's malaria burden but tells a different kind of story than Latin America's resurgence pattern.

## What's in here

```
malaria-resurgence-dashboard/
    app.py
    src/
        data_loader.py
        data_cleaning.py
        metrics.py
        clustering.py
    tests/
        test_data_cleaning.py
    notebooks/
        01_eda.ipynb
    data/
        raw/
        processed/
    requirements.txt
    README.md
```

## Running it yourself

```bash
git clone <your-repo>
cd malaria-resurgence-dashboard
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

To run the unit tests:

```bash
pip install pytest
python -m pytest -v
```

The same tests run on every push and pull request with GitHub Actions.

## Where the data comes from

| Dataset | OWID slug |
|---|---|
| Incidence of malaria | `incidence-of-malaria` |
| Annual temperature anomalies | `annual-temperature-anomalies` |
| Region mapping | `continents-according-to-our-world-in-data` |

## The short version of the methodology

Full reasoning in [ANALYSIS.md](ANALYSIS.md). Summary:

- Aggregates are filtered out using OWID's region mapping, same convention as the rest of this portfolio.
- **Resurgence detection**: for each country, finds its historic low point in malaria incidence and compares it to the most recent value. A ratio above 2 (recent at least double the historic low) is flagged, a judgment call, not a statistical threshold.
- **Region comparison**: Africa and Latin America are compared directly throughout, using a `comparison_region` field. Africa maps from OWID's own region field; Latin America uses an explicit country list since OWID groups Mexico, Central America, and the Caribbean under "North America."
- **Clustering**: groups countries by historic low level and resurgence ratio, not by a snapshot comparison against another variable like the other dashboards in this portfolio use.
- **Exploratory temperature correlation**: a per-country Pearson correlation between temperature anomaly and malaria incidence, explicitly framed as exploratory. It is not a predictive or causal claim, malaria trends are driven mainly by control program funding, drug and insecticide resistance, and population movement, not primarily by temperature.

A custom Streamlit theme (`.streamlit/config.toml`) and a consistent region color map are used across every chart, so Africa and Latin America are visually distinguishable in every section, not just the ones that mention region explicitly.

## Where this falls short

- Correlation isn't causation, especially in Section 4. Two time series can trend together for unrelated reasons.
- The resurgence threshold is a judgment call, not derived statistically.
- "Latin America" is defined by an explicit country list in the code, since OWID's own region field groups Mexico, Central America, and the Caribbean under "North America" together with the US and Canada.
- Coverage follows WHO's malaria risk classification, a country absent from the dataset is not assumed to have zero malaria.

## Deploying your own copy

1. Push this repo to GitHub.
2. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
3. Click "Create app," point it at this repo, branch `main`, main file `app.py`.
4. Deploy.

## Built with

pandas, scikit-learn, scipy, Plotly Express, Streamlit.

## Data license

Data from Our World in Data, used under [Creative Commons BY](https://creativecommons.org/licenses/by/4.0/).
