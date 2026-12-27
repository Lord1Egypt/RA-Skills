// lib/models.ts
import 'server-only';

import { wiro } from './wiro';

/** One row of a model's price list, after its discount. `inputs` is empty when one price fits every setting. */
export type PriceRow = {
  price: number;
  priceMethod: string;
  inputs?: Record<string, unknown>;
  note?: string;
  /** On a `per-output-file` row: what each input image adds to every output file. */
  priceInput?: number;
};

export type ModelSummary = { id: string; title: string; prices: PriceRow[] };

/** A model's price list, and the values Wiro fills in for the settings a run leaves out. */
export type ModelPrices = { prices: PriceRow[]; defaults: Record<string, unknown> };

type ToolItem = {
  cleanslugowner?: string;
  cleanslugproject?: string;
  title?: string;
  dynamicprice?: unknown;
  discount?: number | string | null;
  parameters?: { items?: { id: string; type?: string; value?: unknown; defaultvalue?: unknown }[] }[] | null;
};

// What one `price` buys. per-realtime-turn and reported-price rows are charged by usage instead: their
// `price` is a placeholder and their `note` gives the rates. Any other method bills per second of run time.
const PER: Record<string, string> = {
  'per-run': 'per run',
  'per-run-second': 'per second of run time',
  'per-output-file': 'per output file',
  'per-total-token': 'per input and output token',
  'per-output-megapixel': 'per output megapixel',
  'per-input-character': 'per prompt character',
  'per-input-audio-second': 'per second of input audio',
  'per-input-video-second': 'per second of input video',
  'per-output-video-second': 'per second of output video',
};

/** `dynamicprice` is an array in Tool/Detail and JSON text in Tool/List. `discount` is the percent that comes off it. */
function parsePrices({ dynamicprice, discount }: ToolItem = {}): PriceRow[] {
  if (Number(discount) === 100) return [{ price: 0, priceMethod: 'per-run' }]; // free, however the model is priced
  const rows: unknown = typeof dynamicprice === 'string' ? JSON.parse(dynamicprice || '[]') : dynamicprice;
  if (!Array.isArray(rows)) return [];
  const pay = (amount: number) => Number((amount * (1 - Number(discount ?? 0) / 100)).toFixed(12));
  return (rows as PriceRow[]).map((row) => ({
    ...row,
    price: pay(row.price),
    ...(row.priceInput ? { priceInput: pay(row.priceInput) } : {}),
  }));
}

/**
 * Searches the catalog, optionally within categories such as "text-to-image" or "text-to-speech". The catalog is
 * public, but only a request with the key gets the account's own discount.
 */
export async function findModels(search: string, categories: string[] = []): Promise<ModelSummary[]> {
  const { tool = [] } = await wiro<{ tool?: ToolItem[] }>('/Tool/List', {
    search,
    categories,
    start: '0',
    limit: '20',
    summary: true,
    hideworkflows: true,
  });
  return tool.map((item) => ({
    id: `${item.cleanslugowner}/${item.cleanslugproject}`,
    title: item.title ?? '',
    prices: parsePrices(item),
  }));
}

/** One model's price list and defaults, from Tool/Detail, which lists its inputs in `parameters[].items[]`. */
export async function getPrices(model: string): Promise<ModelPrices> {
  const [slugowner, slugproject] = model.split('/');
  const { tool } = await wiro<{ tool?: ToolItem[] }>('/Tool/Detail', { slugowner, slugproject });
  const items = (tool?.[0]?.parameters ?? []).flatMap((group) => group.items ?? []);
  // The value of a prompt, a file or another input is only a sample: Wiro does not fill it in.
  const settings = items.filter(({ id, type }) => id !== 'prompt' && !id.includes('input') && !type?.includes('file'));
  const defaults = Object.fromEntries(settings.map((item) => [item.id, item.defaultvalue ?? item.value]));
  return { prices: parsePrices(tool?.[0]), defaults };
}

/**
 * The row Wiro bills these settings with: the first whose inputs all match, a setting you leave out at the model's
 * default. `QUANTITY:2` matches 2 files or more, and the matching row that asks for the most files wins.
 */
export function priceFor({ prices, defaults }: ModelPrices, params: Record<string, unknown>): PriceRow | undefined {
  let best: PriceRow | undefined;
  let most = -1;
  for (const row of prices) {
    let files = 0;
    const matches = Object.entries(row.inputs ?? {}).every(([key, value]) => {
      const setting = params[key] ?? defaults[key];
      const quantity = /^QUANTITY:(\d+)$/.exec(String(value))?.[1];
      if (quantity === undefined) return String(setting) === String(value);
      files += Number(quantity);
      return [setting].flat().filter(Boolean).length >= Number(quantity);
    });
    if (matches && files > most) [best, most] = [row, files];
  }
  return best;
}

/** "$0.005 per run", "$0.00008 per prompt character", "Free"; a price charged by usage shows its rates. */
export function priceLabel(row: PriceRow): string {
  if (!PER[row.priceMethod]) return row.note ?? 'set when the run ends';
  if (!row.price && !row.priceInput) return 'Free';
  const label = `$${row.price} ${PER[row.priceMethod]}`;
  if (row.priceMethod !== 'per-output-file' || !row.priceInput) return label;
  return `${label}, plus $${row.priceInput} per input image, on every output file`;
}
