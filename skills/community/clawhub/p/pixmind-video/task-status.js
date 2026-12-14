import { status, onError } from "./media-client.mjs";
status().catch(onError);
