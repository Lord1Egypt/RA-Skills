/**
 * Shared parser for boolean switches that approve signing or submitting
 * (for example --yes / -y, onboard's --setup and --i-know).
 *
 * One rule for every command, so an explicit "no" is never read as "yes":
 *
 *   --yes                  approved
 *   --yes true|yes|on      approved (word consumed, case-insensitive)
 *   --yes false|no|off     NOT approved (word consumed, so it cannot become
 *                          a positional argument)
 *   --yes=<v>              true/yes/on/1 approved, false/no/off/0 not approved,
 *                          anything else is an error
 *
 * In the separated form only the six words above are consumed. Anything else
 * after a bare switch, including 0 and 1, is left for the command, because
 * some commands take a numeric positional (`swap-xlm-to-usdc.ts --yes 5`
 * means "approved, amount 5").
 *
 * Giving the same switch both as true and as false in one command line is an
 * error. Errors are thrown; every caller parses its arguments before it loads
 * a key or makes a network request, so a bad switch stops the command first.
 */

const TRUE_WORDS = new Set(["true", "yes", "on"]);
const FALSE_WORDS = new Set(["false", "no", "off"]);

/** Values seen so far in one command line, keyed by the switch's first name. */
export type SwitchValues = Map<string, boolean>;

/**
 * Record a value for `key`, throwing if the command line already gave the
 * opposite value.
 */
export function recordSwitch(values: SwitchValues, key: string, value: boolean): void {
  const prior = values.get(key);
  if (prior !== undefined && prior !== value) {
    throw new Error(`${key} is given both as true and as false. Pass it once.`);
  }
  values.set(key, value);
}

/**
 * If argv[i] is one of `names` (bare or `name=value`), record its value under
 * names[0] and return the index of the last token it consumed. Returns
 * undefined when argv[i] is not this switch.
 */
export function takeSwitch(
  argv: readonly string[],
  i: number,
  names: readonly string[],
  values: SwitchValues,
): number | undefined {
  const token = argv[i];
  const key = names[0];
  if (names.includes(token)) {
    const next = argv[i + 1]?.toLowerCase();
    if (next !== undefined && TRUE_WORDS.has(next)) {
      recordSwitch(values, key, true);
      return i + 1;
    }
    if (next !== undefined && FALSE_WORDS.has(next)) {
      recordSwitch(values, key, false);
      return i + 1;
    }
    recordSwitch(values, key, true);
    return i;
  }
  const name = names.find((n) => token.startsWith(`${n}=`));
  if (name === undefined) return undefined;
  const raw = token.slice(name.length + 1);
  const v = raw.toLowerCase();
  if (TRUE_WORDS.has(v) || v === "1") recordSwitch(values, key, true);
  else if (FALSE_WORDS.has(v) || v === "0") recordSwitch(values, key, false);
  else {
    throw new Error(
      `${name} accepts true, yes, on, 1, false, no, off or 0 (got "${raw}").`,
    );
  }
  return i;
}
