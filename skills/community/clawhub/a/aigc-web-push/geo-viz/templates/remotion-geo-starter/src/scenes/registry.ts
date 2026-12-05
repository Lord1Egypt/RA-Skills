import React from "react";
import config from "../../scenes.config.json";
import sceneList from "../scene-list.json";
import { resolveScenes } from "../../scripts/lib/film.mjs";
import { Choropleth } from "./Choropleth";
import { GlobeRoute } from "./GlobeRoute";
import { RouteMap } from "./RouteMap";
import { TerrainPlate } from "./TerrainPlate";
import { CityMassing } from "./CityMassing";
import { BubbleTimeline } from "./BubbleTimeline";
import { FlowMap } from "./FlowMap";
import { RiverBasin } from "./RiverBasin";
import { ChinaLocator } from "./ChinaLocator";
import { ChinaChoropleth } from "./ChinaChoropleth";
import { ChinaExtrude } from "./ChinaExtrude";
import { SatelliteCompare } from "./SatelliteCompare";
import { PointDensity } from "./PointDensity";
import { SpaceZoom } from "./SpaceZoom";
import { TrackMap } from "./TrackMap";
import { CityPlan } from "./CityPlan";
import { TerrainFlyover } from "./TerrainFlyover";
import { Landmark } from "./Landmark";
import { BlenderFlyover } from "./BlenderFlyover";
import { LocationRings } from "./LocationRings";
import { GlobeNetwork } from "./GlobeNetwork";
import { DataDashboard } from "./DataDashboard";
import { SolarSystem } from "./SolarSystem";
import { GeoLayers } from "./GeoLayers";

const COMPONENTS: Record<string, React.FC> = {
  Choropleth, GlobeRoute, RouteMap, TerrainPlate, CityMassing, BubbleTimeline, FlowMap, RiverBasin, ChinaLocator,
  ChinaChoropleth, ChinaExtrude, SatelliteCompare, PointDensity, SpaceZoom, TrackMap, CityPlan, TerrainFlyover, Landmark, BlenderFlyover,
  LocationRings, GlobeNetwork, DataDashboard, SolarSystem, GeoLayers,
};

/** Scene order, durations and data sections live in scene-list.json (the scripts read it too). */
export const SCENES = resolveScenes(sceneList, config).map((s) => {
  const component = COMPONENTS[s.id];
  if (!component) throw new Error(`scene-list.json: no component registered for "${s.id}"`);
  return { ...s, component };
});

export const sceneComponent = (id: string) => SCENES.find((s) => s.id === id)!.component;
