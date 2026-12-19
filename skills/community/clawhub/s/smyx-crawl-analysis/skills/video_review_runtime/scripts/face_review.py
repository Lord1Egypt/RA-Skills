"""Compare an approved local photograph against a small, explicitly selected reference set."""

import argparse
from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path
import re
import sys

from skills.phone_vision_runtime.scripts.runner import ReviewError, read_photo
from skills.video_review_runtime.scripts.visual_models import read_pinned_model


DETECTOR_SIZE = 232_589
DETECTOR_SHA256 = "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"
RECOGNIZER_SIZE = 9_896_933
RECOGNIZER_SHA256 = "2b0e941e6f16cc048c20aee0c8e31f569118f65d702914540f7bfdc14048d78a"

MAX_IDENTITIES = 8
MAX_PHOTOS_PER_IDENTITY = 3
MATCH_SCORE = 0.48
NO_MATCH_SCORE = 0.28
MATCH_MARGIN = 0.10
MIN_REFERENCE_AGREEMENT = 0.36
LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,23}")


class UnusableView(Exception):
    """A decoded image cannot be compared reliably."""


def reference_paths(parser, items):
    references = defaultdict(list)
    for label, filename in items:
        if not LABEL.fullmatch(label):
            parser.error("Use short reference labels containing letters, digits, dots, underscores or hyphens.")
        references[label].append(Path(filename))
    if len(references) > MAX_IDENTITIES or any(
            len(files) > MAX_PHOTOS_PER_IDENTITY for files in references.values()):
        parser.error(f"Select up to {MAX_IDENTITIES} labels and {MAX_PHOTOS_PER_IDENTITY} photos per label.")
    return references


def alignment_is_usable(face, width, height):
    import numpy as np

    x, y, box_width, box_height = face[:4]
    if (min(box_width, box_height) < 78 or
            x < -0.025 * box_width or y < -0.025 * box_height or
            x + box_width > width + 0.025 * box_width or y + box_height > height + 0.025 * box_height):
        return False
    points = face[4:14].reshape(5, 2)
    if not np.all((points > 0) & (points < [width, height])):
        return False
    first_eye, second_eye = sorted(points[:2], key=lambda point: point[0])
    eye_axis = second_eye - first_eye
    eye_width = float(np.linalg.norm(eye_axis))
    if eye_width < 28 or eye_axis[0] < eye_width * 0.88:
        return False
    projected_nose = float(np.dot(points[2] - first_eye, eye_axis) / eye_width ** 2)
    return 0.12 <= projected_nose <= 0.88


class LocalFaceReview:
    def __init__(self, detector_file, recognizer_file):
        import cv2

        detector = read_pinned_model(detector_file, DETECTOR_SIZE, DETECTOR_SHA256)
        recognizer = read_pinned_model(recognizer_file, RECOGNIZER_SIZE, RECOGNIZER_SHA256)
        self.detector = cv2.FaceDetectorYN.create("onnx", detector, b"", (320, 320), 0.72, 0.3, 128)
        self.recognizer = cv2.FaceRecognizerSF.create("onnx", recognizer, b"")

    def feature(self, filename):
        import cv2
        import numpy as np

        photo = read_photo(filename)
        photo.thumbnail((960, 960))
        image = cv2.cvtColor(np.asarray(photo), cv2.COLOR_RGB2BGR)
        height, width = image.shape[:2]
        if min(height, width) < 96:
            raise UnusableView("image_too_small")
        self.detector.setInputSize((width, height))
        _, faces = self.detector.detect(image)
        if faces is None or len(faces) == 0:
            raise UnusableView("no_clear_face")
        if len(faces) != 1:
            raise UnusableView("multiple_faces")
        face = faces[0]
        if not (np.all(np.isfinite(face)) and face[-1] >= 0.84 and alignment_is_usable(face, width, height)):
            raise UnusableView("face_view_limited")
        aligned = self.recognizer.alignCrop(image, face)
        gray = cv2.cvtColor(aligned, cv2.COLOR_BGR2GRAY)
        light = float(gray.mean())
        if not 35 <= light <= 220 or cv2.Laplacian(gray, cv2.CV_64F).var() < 25:
            raise UnusableView("poor_image_quality")
        vector = self.recognizer.feature(aligned).reshape(-1)
        size = float(np.linalg.norm(vector))
        if not np.isfinite(size) or size <= 0:
            raise UnusableView("feature_unavailable")
        return vector / size

    def enrollment(self, paths):
        references = {}
        for label, filenames in paths.items():
            try:
                vectors = [self.feature(filename) for filename in filenames]
            except UnusableView as error:
                return None, {"reason": "reference_view_unusable", "view": str(error)}
            if any(float(a @ b) < MIN_REFERENCE_AGREEMENT for a, b in combinations(vectors, 2)):
                return None, {"reason": "reference_photos_disagree"}
            for prior in references.values():
                if any(float(a @ b) >= MATCH_SCORE for a in vectors for b in prior):
                    return None, {"reason": "reference_labels_conflict"}
            references[label] = vectors
        return references, None

    def compare(self, image, paths):
        try:
            target = self.feature(image)
        except UnusableView as error:
            return {"state": "uncertain", "reason": "input_view_unusable", "view": str(error)}
        references, problem = self.enrollment(paths)
        if problem is not None:
            return {"state": "uncertain", **problem}
        scores = sorted((max(float(target @ row) for row in vectors), label)
                        for label, vectors in references.items())
        best, label = scores[-1]
        if best <= NO_MATCH_SCORE:
            return {"state": "no_reference_match"}
        if best >= MATCH_SCORE and (len(scores) < 2 or best - scores[-2][0] >= MATCH_MARGIN):
            return {"state": "reference_match", "reference_label": label}
        return {"state": "uncertain", "reason": "comparison_inconclusive"}


def main(title, *, include_label):
    parser = argparse.ArgumentParser(description=title)
    parser.add_argument("--input", type=Path, required=True, help="Approved probe photo")
    parser.add_argument("--reference", action="append", nargs=2, metavar=("LABEL", "FILE"), required=True)
    parser.add_argument("--detector", type=Path, required=True, help="Pinned local YuNet model file")
    parser.add_argument("--recognizer", type=Path, required=True, help="Pinned local SFace model file")
    parser.add_argument("--consent", action="store_true", help="All depicted adults approved this comparison")
    args = parser.parse_args()
    if not args.consent:
        parser.error("Obtain explicit approval from each depicted adult before comparing the photos.")
    references = reference_paths(parser, args.reference)
    try:
        import cv2
    except ImportError:
        print("Install OpenCV from the packaged requirements.", file=sys.stderr)
        return 1
    try:
        comparison = LocalFaceReview(args.detector, args.recognizer).compare(args.input, references)
    except (OSError, ValueError, ImportError, ReviewError, cv2.error):
        print("Check the selected photos, exact model downloads and installed requirements.", file=sys.stderr)
        return 1
    if not include_label:
        comparison.pop("reference_label", None)
    print(json.dumps({"analysis_status": "reviewed", **comparison}, ensure_ascii=False, allow_nan=False))
    return 0
