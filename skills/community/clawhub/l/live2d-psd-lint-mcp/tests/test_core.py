from live2d_psd_lint_mcp import (
    LayerDescriptor,
    check_symmetry_pairs,
    find_unpaired_symmetry,
    lint_manifest,
    score_rig_readiness,
)


def _complete_manifest() -> list[LayerDescriptor]:
    return [
        LayerDescriptor("Face_Base", "face", 1, 1024, 1024, 1.0),
        LayerDescriptor("Eye_White_L", "eyes", 2, 240, 180, 1.0),
        LayerDescriptor("Eye_White_R", "eyes", 2, 240, 180, 1.0),
        LayerDescriptor("Iris_L", "eyes", 2, 120, 120, 1.0),
        LayerDescriptor("Iris_R", "eyes", 2, 120, 120, 1.0),
        LayerDescriptor("Brow_L", "face", 2, 160, 48, 1.0),
        LayerDescriptor("Brow_R", "face", 2, 160, 48, 1.0),
        LayerDescriptor("Mouth_Open", "mouth", 2, 180, 110, 1.0),
        LayerDescriptor("Mouth_Closed", "mouth", 2, 180, 60, 1.0),
        LayerDescriptor("Hair_Front", "hair", 1, 1024, 900, 1.0),
        LayerDescriptor("Hair_Back", "hair", 1, 1024, 1280, 1.0),
        LayerDescriptor("Body_Torso", "body", 1, 1200, 1400, 1.0),
        LayerDescriptor("Ribbon_Pin", "accessories", 2, 200, 150, 0.95),
    ]


def test_complete_manifest_scores_100() -> None:
    report = lint_manifest(_complete_manifest())
    assert report["valid"] is True
    assert report["score"] == 100
    assert report["errors"] == []
    assert report["warnings"] == []
    assert report["group_counts"]["eyes"] == 4


def test_empty_manifest_invalid() -> None:
    report = lint_manifest([])
    assert report["valid"] is False
    assert report["score"] == 0
    assert len(report["errors"]) == 1


def test_symmetry_check_detects_unpaired() -> None:
    layers = [l for l in _complete_manifest() if l.name != "Brow_R"]
    layers.append(LayerDescriptor("Ear_R", "head", 2, 120, 160, 1.0))
    assert find_unpaired_symmetry(layers) == ["Brow_L", "Ear_R"]
    sym = check_symmetry_pairs(layers)
    assert sym["symmetric"] is False
    assert sym["total_unpaired"] == 2
    assert sym["total_pairs_found"] == 2


def test_hygiene_and_duplicates() -> None:
    layers = _complete_manifest() + [
        LayerDescriptor("Face_Base", "face", 1, 1024, 1024, 1.0),
        LayerDescriptor("Bad/Name", "background", 5, 0, 100, 0.0),
    ]
    report = lint_manifest(layers)
    assert report["valid"] is False
    assert any("Duplicate layer name" in e for e in report["errors"])
    assert any("unknown part group" in e for e in report["errors"])
    assert any("invalid characters" in e for e in report["errors"])
    assert any("Excessive nesting depth" in w for w in report["warnings"])
    assert any("Zero-opacity" in w for w in report["warnings"])
    assert any("Zero-dimension" in w for w in report["warnings"])


def test_rig_readiness_tiers() -> None:
    full = score_rig_readiness(_complete_manifest())
    assert full["tier"] == "ready"
    assert full["score"] == 100

    partial = score_rig_readiness(
        [
            LayerDescriptor("Face_Base", "face", 1, 1024, 1024, 1.0),
            LayerDescriptor("Mouth", "mouth", 1, 180, 80, 1.0),
            LayerDescriptor("Hair_Front", "hair", 1, 1024, 900, 1.0),
        ]
    )
    assert partial["valid"] is True
    assert partial["score"] == 40
    assert partial["tier"] == "incomplete"
