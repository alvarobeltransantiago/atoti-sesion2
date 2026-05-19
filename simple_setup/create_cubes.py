import atoti as tt

#Función para crear el cubo.
def create_cubes(session: tt.Session) -> None:

    #Creamos el cubo
    cube = session.create_cube(
        session.tables["Sensitivities"],
        name="SensitivityCube",
        mode="manual",
    )

    #Definimos las hiearchies y las measures. 
    h = cube.hierarchies
    l = cube.levels
    m = cube.measures

    h["Time"] = {
        "Year": session.tables["Calendar"]["Year"],
        "Quarter": session.tables["Calendar"]["Quarter"],
        "Month": session.tables["Calendar"]["Month"],
        "Day": session.tables["Calendar"]["Day"],
    }

    h["RiskHierarchy"] = {
        "RiskClass": session.tables["RiskFactors"]["RiskClass"],
        "Bucket": session.tables["RiskFactors"]["Bucket"],
        "Currency": session.tables["RiskFactors"]["Currency"],
    }
    h["Org"] = {
        "Desk": session.tables["TradeInfo"]["Desk"],
        "Book": session.tables["TradeInfo"]["Book"],
    }


    m["Delta.SUM"] = tt.agg.sum(session.tables["Sensitivities"]["Delta"])
    m["Vega.SUM"] = tt.agg.sum(session.tables["Sensitivities"]["Vega"])
    m["Vega.MEAN"] = tt.agg.mean(session.tables["Sensitivities"]["Vega"])
    m["Vega.MAX"] = tt.agg.max(session.tables["Sensitivities"]["Vega"])

    m["Delta_pct_RiskClass"] = m["Delta.SUM"] / tt.parent_value(
        m["Delta.SUM"],
        degrees={h["RiskHierarchy"]: 1},
    )

    #-----Medidas de la sesión 3-----

    #Medida 1: Net Delta con tt.where
    delta_long_col  = tt.where(session.tables["Sensitivities"]["Delta"] > 0, session.tables["Sensitivities"]["Delta"], 0.0)
    delta_short_col = tt.where(session.tables["Sensitivities"]["Delta"] < 0, session.tables["Sensitivities"]["Delta"], 0.0)

    m["Delta.LONG.SUM"]  = tt.agg.sum(delta_long_col)
    m["Delta.SHORT.SUM"] = tt.agg.sum(delta_short_col)

    m["Delta.NET.SUM"] = m["Delta.LONG.SUM"] + m["Delta.SHORT.SUM"]

    for name in ["Delta.LONG.SUM", "Delta.SHORT.SUM", "Delta.NET.SUM"]:
        m[name].formatter = "DOUBLE[#,###.00]"


    #Medida 2: Delta % of Desk con tt.parent
    m["Delta_pct_of_parent"] = m["Delta.SUM"] / tt.parent_value(
        m["Delta.SUM"],
        degrees={h["Org"]: 1},
    )
    m["Delta_pct_of_parent"].formatter = "DOUBLE[0.00%]"

    #Medida 2: Delta % of Desk con tt.total
    m["Delta_pct_of_total"] = m["Delta.SUM"] / tt.total(
        m["Delta.SUM"],
        h["Org"],
    )
    m["Delta_pct_of_total"].formatter = "DOUBLE[0.00%]"

    #Medida 3: Top Desk Rank con tt.rank
    m["Delta.NET.ABS"] = tt.where(
        m["Delta.NET.SUM"] >= 0,
        m["Delta.NET.SUM"],
        -m["Delta.NET.SUM"],
    )
    m["Delta.NET.ABS"].formatter = "DOUBLE[#,###.00]"

    m["Desk_rank_by_delta"] = tt.rank(
        m["Delta.NET.ABS"],
        h["Org"],
        ascending=False,
    )

    #Medida 4: Trades per Desk - count vs count distinct
    m["Trade_count_distinct"] = tt.agg.count_distinct(session.tables["Sensitivities"]["TradeId"])
    m["Trade_count_distinct"].formatter = "INT[#,###]"

    #Medida 5: Vega/Notional con division protegida
    m["Vega_per_Delta_safe"] = tt.where(
        m["Delta.SUM"] != 0,
        m["Vega.SUM"] / m["Delta.SUM"],
        0.0,
    )
    m["Vega_per_Delta_safe"].formatter = "DOUBLE[#,##0.0000]"