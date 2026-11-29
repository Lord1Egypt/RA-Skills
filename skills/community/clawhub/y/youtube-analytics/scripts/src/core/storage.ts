/**
 * Storage Module - Save results to JSON files with metadata, only when asked
 *
 * Saving is off unless SAVE_RESULTS=true, and nothing else turns it on: saveResult checks it itself and
 * writes nothing otherwise. A call's `save: false` can skip saving when it's on. Files go only in the
 * categories below, under resultsDir, and are readable only by the current user (0600).
 */

import { existsSync, mkdirSync, writeFileSync, readFileSync, readdirSync, statSync } from 'fs';
import { join, resolve, sep } from 'path';
import { getSettings } from '../config/settings.js';

/** The only folders results go in, under resultsDir */
export const RESULT_CATEGORIES = ['channels', 'videos', 'search', 'summaries'] as const;
export type ResultCategory = (typeof RESULT_CATEGORIES)[number];

/** Whether saving is on: only if SAVE_RESULTS=true in the environment or .env */
export function savingEnabled(): boolean {
  return getSettings().saveResults;
}

/** The resolved results folder */
function resultsRoot(): string {
  return resolve(getSettings().resultsDir);
}

/** A category's folder; the category must be one of RESULT_CATEGORIES, so it can never leave resultsDir */
function categoryDir(category: string): string {
  if (!(RESULT_CATEGORIES as readonly string[]).includes(category)) {
    throw new Error(`Unknown results category "${category}"; use one of ${RESULT_CATEGORIES.join(', ')}`);
  }
  return join(resultsRoot(), category);
}

/** The resolved path if it's a .json file inside resultsDir, else null */
function insideResults(filepath: string): string | null {
  const root = resultsRoot();
  const full = resolve(filepath);
  return full.startsWith(root + sep) && full.endsWith('.json') ? full : null;
}

/**
 * Metadata wrapper for saved results
 */
export interface ResultMetadata {
  savedAt: string;
  category: string;
  operation: string;
  name?: string;
}

/**
 * Wrapped result with metadata
 */
export interface SavedResult<T = unknown> {
  metadata: ResultMetadata;
  data: T;
}

/**
 * Generate timestamp string for filenames: YYYYMMDD_HHMMSS
 */
function getTimestamp(): string {
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, '0');
  const day = String(now.getDate()).padStart(2, '0');
  const hours = String(now.getHours()).padStart(2, '0');
  const minutes = String(now.getMinutes()).padStart(2, '0');
  const seconds = String(now.getSeconds()).padStart(2, '0');
  return `${year}${month}${day}_${hours}${minutes}${seconds}`;
}

/**
 * Sanitize string for use in filename
 */
function sanitizeFilename(str: string): string {
  return str.replace(/[^a-zA-Z0-9_-]/g, '_').toLowerCase();
}

/**
 * Save result data to a JSON file with metadata wrapper
 *
 * @param data - The data to save
 * @param category - Category directory (e.g., 'channels', 'videos', 'search')
 * @param operation - Operation name (e.g., 'channel_analysis', 'video_stats')
 * @param name - Name for the file (e.g., channel name, video title)
 * @returns The full path to the saved file, or null when SAVE_RESULTS isn't true (nothing written)
 */
export function saveResult<T>(
  data: T,
  category: string,
  operation: string,
  name?: string
): string | null {
  const settings = getSettings();
  const dir = categoryDir(category);
  // The only switch: without SAVE_RESULTS=true nothing is written, whatever the caller asked
  if (!settings.saveResults) {
    return null;
  }

  // Ensure category directory exists, private to this user
  if (!existsSync(dir)) {
    mkdirSync(dir, { recursive: true, mode: 0o700 });
  }

  // Build filename - use name if provided, otherwise operation with timestamp
  let filename: string;
  if (name) {
    const sanitizedName = sanitizeFilename(name).substring(0, 50);
    filename = `${sanitizedName}.json`;
  } else {
    const timestamp = getTimestamp();
    const sanitizedOperation = sanitizeFilename(operation);
    filename = `${timestamp}__${sanitizedOperation}.json`;
  }
  const filepath = join(dir, filename);

  // Build wrapped result
  const result: SavedResult<T> = {
    metadata: {
      savedAt: new Date().toISOString(),
      category,
      operation,
      ...(name && { name }),
    },
    data,
  };

  // Write to file
  writeFileSync(filepath, JSON.stringify(result, null, 2), { encoding: 'utf-8', mode: 0o600 });

  return filepath;
}

/**
 * Load a saved result from a JSON file
 *
 * @param filepath - Path to a JSON file inside resultsDir (as returned by listResults)
 * @returns The parsed result, or null if the file doesn't exist or is outside resultsDir
 */
export function loadResult<T = unknown>(filepath: string): SavedResult<T> | null {
  const safe = insideResults(filepath);
  if (!safe || !existsSync(safe) || !statSync(safe).isFile()) {
    return null;
  }

  try {
    const content = readFileSync(safe, 'utf-8');
    return JSON.parse(content) as SavedResult<T>;
  } catch {
    return null;
  }
}

/**
 * List saved result files for a category
 *
 * @param category - Category to list results for
 * @param limit - Maximum number of results to return
 * @returns Array of file paths, sorted by date descending (newest first)
 */
export function listResults(category: string, limit?: number): string[] {
  const dir = categoryDir(category);

  if (!existsSync(dir)) {
    return [];
  }

  const files = readdirSync(dir)
    .filter(f => f.endsWith('.json'))
    .map(f => join(dir, f))
    .sort((a, b) => {
      // Sort by filename (which starts with timestamp) descending
      const nameA = a.split('/').pop() || '';
      const nameB = b.split('/').pop() || '';
      return nameB.localeCompare(nameA);
    });

  if (limit !== undefined) {
    return files.slice(0, limit);
  }

  return files;
}

/**
 * Get the most recent result for a category/operation
 *
 * @param category - Category to search
 * @param operation - Optional operation to filter by
 * @returns The most recent result or null
 */
export function getLatestResult<T = unknown>(
  category: string,
  operation?: string
): SavedResult<T> | null {
  let files = listResults(category);

  if (operation) {
    const sanitized = sanitizeFilename(operation);
    files = files.filter(f => f.includes(`__${sanitized}`));
  }

  if (files.length === 0) {
    return null;
  }

  return loadResult<T>(files[0]);
}
