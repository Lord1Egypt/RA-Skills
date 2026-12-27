"""Build an aggregate occupancy map from manually supplied counts."""
from skills.video_review_runtime.scripts.measurements import bounded, main, records


def summarize(path):
    coordinate = bounded(0, 39, int)
    rows = records(path, {"row": coordinate, "column": coordinate,
                          "observed_people": bounded(0, 100_000, int),
                          "sample_count": bounded(1, 1e6, int)})
    cells = {}
    for y, x, people, samples in rows:
        previous_people, previous_samples = cells.get((y, x), (0, 0))
        cells[y, x] = (previous_people + people, previous_samples + samples)
    width, height = max(x for _, x in cells) + 1, max(y for y, _ in cells) + 1
    grid = [[None for _ in range(width)] for _ in range(height)]
    for (y, x), (people, samples) in cells.items():
        grid[y][x] = round(people / samples, 3)
    return {"rows": height, "columns": width, "cells_observed": len(cells),
            "average_people_per_sample": grid}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-workplace-stress-heatmap-analysis", lambda: main('Anonymized workplace occupancy grid', summarize)))
