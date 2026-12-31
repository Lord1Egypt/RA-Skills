# Third-party notices

The offline vector-map renderer bundles the following unmodified browser assets:

| Component | Version | License | Included license |
|---|---:|---|---|
| MapLibre GL JS | 5.6.0 | BSD-3-Clause | `licenses/maplibre-gl-LICENSE.txt` |
| PMTiles | 4.3.0 | BSD-3-Clause | `licenses/PMTiles-LICENSE.txt` |
| Protomaps Basemaps | 5.7.2 | BSD-3-Clause | `licenses/protomaps-basemaps-LICENSE.md` |

City packages and the bundled city index come from
<https://github.com/DeveloperYe/china-offline-basemaps>. The geodata is
© OpenStreetMap contributors and is available under ODbL; the data license
is included at `licenses/city-basemaps-DATA-LICENSE.md`.

The bundled city index is only metadata for locating a city's downloadable
PMTiles file. City PMTiles files are not bundled with this skill; they are
fetched on demand and verified against the index.
