# Scene metaphors

A good metaphor answers three questions at once:

- Where does each chapter sit in the world?
- Which way does the camera travel?
- What does that direction mean?

A tower goes bottom-up, and higher is further, so the top naturally holds "the goal" or "work in progress". When choosing, first look for a direction already in the content: layers, a route, a process, near and far, outside and inside.

## Ready-made scenes (`assets/scenes/`) and the space

When the talk happens in one place, indoors (a meeting room, a studio, an office, a factory hall) or outdoors (a garden, a park, a street front), the space (`"scene": "space"`) builds that place from a description; see `space.md`. The others are fixed worlds you configure.

| Scene | Mood | Where chapters go | What the direction means | Suits | Less suited to |
| --- | --- | --- | --- | --- | --- |
| `tower` | engineered, restrained, glowing lines | modules spiralling up a lattice tower, one per page; each chapter starts at a ring station | bottom-up: foundations → approach → goal | technical architecture, platform capabilities, from basics to vision, comparisons | emotional or everyday topics |
| `deepspace` | vast, cool, exploratory | bodies and stations along a space route | near to far: now → future | roadmaps, strategy, exploratory research, launches | step-by-step instructions |
| `meadow` | open, warm, natural | waypoints on a meadow path: a standing stone, an old tree, a gate, a windmill | along the path: setting out → arriving | brand stories, sustainability, team culture, light talks | formal technical reviews |
| `rain` | quiet, moody, cinematic | lit places on a rainy street: a window, a bus shelter, a crossing, a café | down the street: trouble → somewhere lit | retrospectives, risks and responses, problem-to-turnaround stories | celebrations |
| `space` (a place from a description, `space.md`) | close, focused, hands-on | stations along a room (a screen, boards, a table, sticky notes; in a factory a production line, machines, racking, a loading dock) or a site (notice boards, beds, a shed, a bench) | walking the place: one topic per station | retrospectives, planning, ways of working, teaching, manufacturing, logistics, community projects, gardening, local campaigns: anything that happens in one place | grand narratives, journeys between places |
| `toon` | light, friendly, picture-book | landmarks on a small island: lighthouse, windmill, harbour, hilltop tree | around the island | general audiences, education, families, light introductions | formal business settings |

Ready-made scenes take their key colours from `look` (`accent`, `accent2`, `bg`), so brand colours need no code. Several accept a `mark` per zone to choose the landmark; see the top of each scene file.

The `demo/` folder in the 3deck repository has a ~10-slide themed deck for each scene, in Chinese and English.

## Metaphors to build (examples)

| Metaphor | Where chapters go | Direction | Suits |
| --- | --- | --- | --- |
| Space elevator | stations on the tether, from the atmosphere to geostationary orbit | bottom-up, altitude carries meaning | layered capabilities, from the ground to the vision |
| Factory line | stations along one production line | along the line: raw material → product | processes, data pipelines, delivery pipelines |
| Metro map | stations on a line; interchanges are key chapters | along the line: phases → milestones | project plans, migration paths |
| City | districts or buildings | from the outskirts to the centre | ecosystems, a platform and its partners |
| Deep dive | water layers at different depths | top-down: surface → essence | root-cause analysis, deep research |
| Museum | one gallery after another | through the galleries in time order | history, case collections |
| Digital twin | areas of a real facility | following the facility's layout | industry, campuses, equipment operations |

Build a new metaphor by `scene-contract.md`. Show the user the roughest version as a sample first; add detail once the direction is right.

## Ordering the layers

Once the direction is set, confirm with the user which chapter goes where. A common arrangement:

| Position | What goes there |
| --- | --- |
| The entrance (first stop after the cover) | the conclusion or the big picture, so the audience knows where this is going |
| The bottom, the nearest | what everyone shares: consensus, premises, background, principles |
| The middle | differences, approaches, methods, strengths |
| The top, the furthest | goals, vision, work still in progress |
| The end | looking back over the whole route from the top |

When the user says "these are the foundations", move those chapters to the bottom as a group, even if the original contents list them later. Then ask whether the flat deck's order should change too.
