# pages/welcome.py
import dash
from dash import html, dcc, callback, Input, Output
import dash_mantine_components as dmc
import pandas as pd

dash.register_page(__name__, path="/", name="Welcome")

def feature_card(title: str, text: str):
    return dmc.Card(
        withBorder=True,
        shadow="md",
        radius="md",
        maw=300,  # mais estreito
        style={
            "display": "flex",
            "flexDirection": "column",
            "height": "100%",       # ocupa a altura da coluna (sem altura fixa)
            "marginInline": "auto", # centraliza o card dentro da coluna
        },
        children=[
            dmc.Stack(
                [
                    dmc.Text(title, fw=600, ta="center"),
                    dmc.Text(text, size="sm", c="dimmed", ta="center"),
                ],
                align="center",
                justify="center",
                gap="sm",
            )
        ],
    )

layout = dmc.Container(
    [
        dmc.Center(
            p="md",
            children=[
                dmc.Image(
                    radius="md",
                    h=250,
                    w="auto",
                    fit="contain",
                    src="/assets/logo.png",
                )
            ],
        ),

        html.Div(id="dataset-info-welcome"),

        # Grid com duas linhas: 3 cards na primeira, 2 na segunda.
        # Nada de offset: justify="center" centraliza a segunda linha.
        dmc.Grid(
            [
                dmc.GridCol(
                    feature_card(
                        "Dataset Load",
                        "With Maui you can easily load your dataset according to its file name format",
                    ),
                    span=4,
                    style={"display": "flex"},
                ),
                dmc.GridCol(
                    feature_card(
                        "Calculate Acoustic Indices",
                        "Choose, among the available options, which acoustic indices you want to compute for the dataset",
                    ),
                    span=4,
                    style={"display": "flex"},
                ),
                dmc.GridCol(
                    feature_card(
                        "Explore your Data",
                        "Quickly perform an exploratory analysis and discover insights about your dataset",
                    ),
                    span=4,
                    style={"display": "flex"},
                ),

                # Segunda linha centralizada automaticamente
                dmc.GridCol(
                    feature_card(
                        "Visualize Spectrograms",
                        "Create spectrograms and false-color spectrograms using the files from your dataset",
                    ),
                    span=4,
                    style={"display": "flex"},
                ),
                dmc.GridCol(
                    feature_card(
                        "Generate Advanced Visualizations",
                        "Produce publication-ready visualizations to understand your data distribution and extract the most information",
                    ),
                    span=4,
                    style={"display": "flex"},
                ),
            ],
            justify="center",   # centraliza colunas em cada linha (inclui a segunda linha)
            align="stretch",    # iguala a altura das colunas na mesma linha
            style={"marginInline": "auto", "maxWidth": "1100px"},
        ),
    ],
    size="xl",
    p=40,
    style={"maxWidth": "1200px", "marginInline": "auto"},
)


@callback(
    Output("dataset-info-welcome", "children"),
    Input("global-audio-df", "data"),
    prevent_initial_call=True,
)
def show_info(df_json):
    if not df_json:
        return dmc.Alert(
            "No dataset loaded yet. Click 'Start Loading Data' to begin.",
            title="No Data",
            color="blue",
            style={"marginBottom": "30px"},
        )

    try:
        df = pd.read_json(df_json, orient="split")
        return dmc.Alert(
            f"Dataset with {len(df)} audio files is currently loaded and ready for analysis!",
            title="Dataset Loaded",
            color="green",
            style={"marginBottom": "30px"},
        )
    except Exception:
        return dmc.Alert(
            "Error reading loaded dataset.",
            color="yellow",
            style={"marginBottom": "30px"},
        )
