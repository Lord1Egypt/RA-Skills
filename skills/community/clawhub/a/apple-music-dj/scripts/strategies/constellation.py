"""Strategy: constellation discovery (gradual drift from familiar to frontier)."""

import random
import sys

from _common import (
    SUBGENRE_PROXIMITY, apply_user_filters, best_genre_match, call_api, filter_generic_genres, search_artist,
    taste_affinity,
)
from strategies.candidates import USER_FILTERS, _first_data, _similar_artists
from strategies.scoring import (
    CONSTELLATION_FRONTIER_DISCOUNT, CONSTELLATION_FRONTIER_PARENTS, CONSTELLATION_HEAVY_SEED,
    CONSTELLATION_PREFERRED_WEIGHT, CONSTELLATION_SONGS_PER_ARTIST, CONSTELLATION_SPLIT, JITTER, TASTE_WEIGHT,
)


# ── Strategy: Constellation Discovery ────────────────────────────

def _real_genres(artist_obj: dict) -> list[str]:
    return [g for g in artist_obj.get("attributes", {}).get("genreNames", []) if g.lower() != "music"]


def _artist_genres(sf: str, artist: dict) -> list[str]:
    """The seed artist's catalog genres (one artist-detail call), or [] when unknown."""
    if not artist.get("id"):
        return []
    detail = (call_api("artist-detail", sf, artist["id"]) or {}).get("data", [])
    return _real_genres(detail[0]) if detail else []

def _rank_weight(position: int, total: int) -> float:
    """1.0 for the first similar artist, falling toward 0 down the list."""
    return 1 - position / (total + 1)


def _names(names: list[str]) -> str:
    """'A', 'A and B', 'A, B and C' (at most three)."""
    names = names[:3]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def _seed_weights(seeds: list[dict]) -> list[float]:
    """Each seed's play weight relative to the heaviest (1.0), falling back to its rank when unweighted."""
    raw = [seed.get("play_weight") or 1 / (n + 1) for n, seed in enumerate(seeds)]
    top = max(raw, default=1.0) or 1.0
    return [w / top for w in raw]


def strategy_constellation(profile: dict, sf: str, target_size: int = 25,
                           rng: random.Random | None = None) -> list[dict]:
    """Gradual discovery: familiar -> expansion -> frontier, ranked on the artist graph.

    Each candidate artist's convergence is the sum, over the seeds that point to it, of the seed's
    play weight x its place in the seed's similar list: an artist three favourites agree on beats
    one that a single seed mentions. Zones follow graph distance: a 1-hop artist of a heavy seed whose
    genre fits is familiar, any other 1-hop artist is expansion, and 2-hop artists (similar to a
    convergent 1-hop artist, adjacent to no seed) are the frontier. Top songs are fetched only for
    the best-ranked artists of each zone.
    """
    rng = rng or random.Random()
    seeds = profile.get("top_artists", [])[:8]
    user_genres = [g["genre"] for g in profile.get("genre_distribution", [])[:10]]
    taste = profile.get("genre_distribution", [])
    library_ids = set(profile.get("library_song_ids", []))
    # every artist you already have: the top artists plus the library's artist names
    known_artists = ({a["name"].lower() for a in profile.get("top_artists", [])}
                     | {n.lower() for n in profile.get("library_artist_names", [])})
    disliked = set(profile.get("disliked_song_ids", []))

    # 1 hop: the seeds' similar artists, scored by convergence
    one_hop: dict[str, dict] = {}
    for seed, weight in zip(seeds, _seed_weights(seeds), strict=True):
        seed_name = seed.get("name", "")
        print(f"  Exploring from {seed_name}...", file=sys.stderr)

        # The seed's own genres anchor "familiar" on every path, not just the search fallback
        seed_genres = _artist_genres(sf, seed)
        # Apple's similar artists when the catalog has them; otherwise search by name + genre
        similar = _similar_artists(sf, seed["id"]) if seed.get("id") else []
        if not similar:
            artist_obj = search_artist(sf, seed_name)
            if not artist_obj:
                continue
            seed_genres = seed_genres or _real_genres(artist_obj)
            search_query = f"{seed_name} {' '.join(seed_genres[:2])}"
            similar = _first_data(call_api("search", sf, search_query, "artists"), "artists")

        for position, c in enumerate(similar):
            cid, cname = c.get("id", ""), c.get("attributes", {}).get("name", "")
            if not cid or cname.lower() in known_artists:
                continue
            genres = _real_genres(c)
            node = one_hop.setdefault(cid, {"id": cid, "name": cname, "genres": genres, "convergence": 0.0,
                                            "seeds": [], "heavy": False, "proximity": 0.0})
            node["convergence"] += weight * _rank_weight(position, len(similar))
            node["seeds"].append(seed_name)
            node["heavy"] = node["heavy"] or weight >= CONSTELLATION_HEAVY_SEED
            # "Familiar" means sounds like the seed artist, not "matches any of the user's top genres"
            node["proximity"] = max(node["proximity"], best_genre_match(genres, seed_genres or user_genres))

    for node in one_hop.values():
        node["zone"] = "familiar" if node["heavy"] and node["proximity"] >= SUBGENRE_PROXIMITY else "expansion"

    # 2 hops: what the most convergent 1-hop artists point to, minus anyone adjacent to a seed
    two_hop: dict[str, dict] = {}
    parents = sorted(one_hop.values(), key=lambda n: n["convergence"], reverse=True)[:CONSTELLATION_FRONTIER_PARENTS]
    for parent in parents:
        similar = _similar_artists(sf, parent["id"])
        for position, c in enumerate(similar):
            cid, cname = c.get("id", ""), c.get("attributes", {}).get("name", "")
            if not cid or cid in one_hop or cname.lower() in known_artists:
                continue
            node = two_hop.setdefault(cid, {"id": cid, "name": cname, "genres": _real_genres(c), "convergence": 0.0,
                                            "seeds": [], "zone": "frontier"})
            node["convergence"] += (parent["convergence"] * _rank_weight(position, len(similar))
                                    * CONSTELLATION_FRONTIER_DISCOUNT)
            node["seeds"].append(parent["name"])

    # Rank the artists of each zone, then fetch songs only for the best few
    artists = list(one_hop.values()) + list(two_hop.values())
    best = max((a["convergence"] for a in artists), default=0.0) or 1.0
    preferred = USER_FILTERS.get("preferred_genres") or []
    for a in artists:
        a["score"] = (a["convergence"] / best + TASTE_WEIGHT * taste_affinity(a["genres"], taste)
                      + rng.random() * JITTER)
        # the preference decides which artists get songs fetched; the track-level filter boosts the tracks again
        a["rank"] = a["score"] + CONSTELLATION_PREFERRED_WEIGHT * best_genre_match(a["genres"], preferred)

    fam_count = int(target_size * CONSTELLATION_SPLIT[0])
    exp_count = int(target_size * CONSTELLATION_SPLIT[1])
    fro_count = max(target_size - fam_count - exp_count, 0)
    quotas = {"familiar": fam_count, "expansion": exp_count, "frontier": fro_count}

    all_tracks = []
    for zone, quota in quotas.items():
        ranked = sorted((a for a in artists if a["zone"] == zone), key=lambda a: a["rank"], reverse=True)
        budget = max(quota, 1) + 2  # a few spare artists: some have no usable songs, and short zones backfill
        for artist in ranked[:budget]:
            top_data = call_api("artist-top", sf, artist["id"])
            if not top_data or "data" not in top_data:
                continue
            for ad in top_data["data"]:
                songs = ad.get("views", {}).get("top-songs", {}).get("data", [])[:CONSTELLATION_SONGS_PER_ARTIST]
                for ts in songs:
                    tid = ts.get("id", "")
                    if tid in library_ids or tid in disliked:
                        continue
                    attrs = ts.get("attributes", {})
                    reason = (f"Two steps out: fans of {_names(artist['seeds'])} also like it — frontier zone."
                              if zone == "frontier"
                              else f"Liked by fans of {_names(artist['seeds'])} — {zone} zone.")
                    all_tracks.append({
                        "id": tid,
                        "name": attrs.get("name", ""),
                        "artist": artist["name"],
                        "album": "",
                        "genre": filter_generic_genres(attrs.get("genreNames", [])),
                        "duration_ms": attrs.get("durationInMillis"),
                        "explicit": attrs.get("contentRating") == "explicit",
                        "source": "constellation",
                        "zone": zone,
                        "reason": reason,
                        "_score": artist["score"],
                        "_rank": artist["rank"],
                        "_base": artist["score"],  # the score before the user filters adjust it
                    })

    # Build gradient: familiar first, then expansion, then frontier
    all_tracks = apply_user_filters(all_tracks, USER_FILTERS)
    zones = {zone: [t for t in all_tracks if t.get("zone") == zone] for zone in quotas}
    for tracks in zones.values():
        rng.shuffle(tracks)  # random order among equal scores
        # the artist's rank, plus whatever the user filters added to the track's score (likes, preferred genres)
        tracks.sort(key=lambda t: t["_rank"] + t["_score"] - t["_base"], reverse=True)
    picked = {zone: zones[zone][:quota] for zone, quota in quotas.items()}

    # A short zone is backfilled from the others' leftovers, middle zone first,
    # so the playlist still reaches its length and keeps the gradient order
    short = target_size - sum(len(t) for t in picked.values())
    for zone in ("expansion", "familiar", "frontier"):
        if short <= 0:
            break
        extra = zones[zone][len(picked[zone]):][:short]
        picked[zone] += extra
        short -= len(extra)

    selected = picked["familiar"] + picked["expansion"] + picked["frontier"]
    for c in selected:
        for internal in ("_score", "_rank", "_base"):
            c.pop(internal, None)

    # Don't re-sequence — the gradient order IS the sequence
    return selected
