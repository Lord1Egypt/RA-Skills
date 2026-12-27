from skills.video_review_runtime.scripts.measurements import increasing, main, records


def summarize(path):
    rows = records(path, {"elapsed_hours": float, "ec_ms_cm": float})
    if not increasing([hour for hour, _ in rows]):
        raise ValueError("List readings with strictly increasing elapsed hours.")
    values = [ec for _, ec in rows]
    readings = [{"elapsed_hours": hour, "ec_ms_cm": ec} for hour, ec in rows]
    return {"readings": readings, "minimum_ec_ms_cm": min(values), "maximum_ec_ms_cm": max(values),
            "change_ec_ms_cm": round(values[-1] - values[0], 6),
            "review_zh": "输入经校准仪表的 mS/cm 读数。液温和水分蒸发都可能影响电导率，请结合测量条件解释变化。"}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-hydroponic-nutrient-assessment-analysis", lambda: main('Hydroponic EC Trend', summarize)))
