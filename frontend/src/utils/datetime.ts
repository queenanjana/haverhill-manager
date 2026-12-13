// The one place the UI formats dates and times (project override in AGENTS.md): payloads are UTC; screens show
// each user's chosen IANA time zone, falling back to the household zone.

export const DEFAULT_TIMEZONE = "America/Edmonton";

export const utcStamp = (d: Date = new Date()): string => d.toISOString();

export const utcCompact = (d: Date = new Date()): string => d.toISOString().slice(0, 23).replace(/\D/g, "");

export const parseUtc = (s: string): Date => {
  if (!/(Z|[+-]\d{2}:\d{2})$/.test(s)) throw new Error(`Timestamp without zone: ${s}`);
  return new Date(s);
};

export const displayZone = (userZone: string | null | undefined, householdZone?: string | null): string =>
  userZone || householdZone || DEFAULT_TIMEZONE;

// Alberta moved to permanent UTC-06:00 on 2026-11-01 (tzdata 2026c). Browsers with older time zone data still
// apply UTC-07:00 in winter, so for instants after the change we use America/Regina, which has the same offset.
const ALBERTA_CHANGE = Date.UTC(2026, 10, 1, 8, 0, 0);
let staleAlbertaData: boolean | undefined;

const hasStaleAlbertaData = (): boolean => {
  if (staleAlbertaData === undefined) {
    const hour = new Intl.DateTimeFormat("en-CA", {
      timeZone: "America/Edmonton",
      hour: "2-digit",
      hourCycle: "h23",
    }).format(new Date(Date.UTC(2027, 0, 15, 12, 0, 0)));
    staleAlbertaData = hour !== "06";
  }
  return staleAlbertaData;
};

export const effectiveZone = (timeZone: string, at: Date): string =>
  timeZone === "America/Edmonton" && at.getTime() >= ALBERTA_CHANGE && hasStaleAlbertaData()
    ? "America/Regina"
    : timeZone;

const parts = (d: Date, timeZone: string): Record<string, string> => {
  const out: Record<string, string> = {};
  const formatter = new Intl.DateTimeFormat("en-CA", {
    timeZone: effectiveZone(timeZone, d),
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  });
  for (const part of formatter.formatToParts(d)) out[part.type] = part.value;
  return out;
};

/** 2026-12-12 19:30 in the given zone (24-hour clock, zero-padded). */
export const formatDateTime = (value: string | Date, timeZone: string): string => {
  const p = parts(typeof value === "string" ? parseUtc(value) : value, timeZone);
  return `${p.year}-${p.month}-${p.day} ${p.hour}:${p.minute}`;
};

/** 19:30 in the given zone. */
export const formatTime = (value: string | Date, timeZone: string): string => {
  const p = parts(typeof value === "string" ? parseUtc(value) : value, timeZone);
  return `${p.hour}:${p.minute}`;
};

/** 2026-12-12: the calendar date in the given zone. */
export const formatDate = (value: string | Date, timeZone: string): string => {
  const p = parts(typeof value === "string" ? parseUtc(value) : value, timeZone);
  return `${p.year}-${p.month}-${p.day}`;
};

/** IANA zones to offer in a picker: the runtime's list, always including the current and household zones. */
export const timeZoneOptions = (...always: (string | null | undefined)[]): string[] => {
  const supported = typeof Intl.supportedValuesOf === "function" ? Intl.supportedValuesOf("timeZone") : [];
  const zones = new Set<string>([...supported, DEFAULT_TIMEZONE, "UTC"]);
  for (const zone of always) if (zone) zones.add(zone);
  return [...zones].sort();
};

const zoneOffsetMs = (at: Date, timeZone: string): number => {
  const formatter = new Intl.DateTimeFormat("en-CA", {
    timeZone: effectiveZone(timeZone, at),
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hourCycle: "h23",
  });
  const p: Record<string, number> = {};
  for (const part of formatter.formatToParts(at)) p[part.type] = Number(part.value);
  const asUtc = Date.UTC(
    p.year ?? 0,
    (p.month ?? 1) - 1,
    p.day ?? 1,
    p.hour ?? 0,
    p.minute ?? 0,
    p.second ?? 0,
  );
  return asUtc - Math.floor(at.getTime() / 1000) * 1000;
};

/** "2026-12-12T19:30" typed in `timeZone` → the UTC stamp to send to the API. */
export const localInputToUtc = (local: string, timeZone: string): string => {
  const match = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})$/.exec(local);
  if (!match) throw new Error(`Not a local date and time: ${local}`);
  const [, y, mo, d, h, mi] = match.map(Number);
  const guess = Date.UTC(y ?? 0, (mo ?? 1) - 1, d ?? 1, h ?? 0, mi ?? 0);
  let instant = guess - zoneOffsetMs(new Date(guess), timeZone);
  instant = guess - zoneOffsetMs(new Date(instant), timeZone);
  return utcStamp(new Date(instant));
};

/** A UTC stamp → "2026-12-12T19:30" in `timeZone`, for a datetime-local input. */
export const utcToLocalInput = (value: string, timeZone: string): string =>
  formatDateTime(value, timeZone).replace(" ", "T");

/** The UTC bounds of the calendar day containing `at` in `timeZone`. */
export const dayBounds = (timeZone: string, at: Date = new Date()): { from: string; to: string } => {
  const day = formatDate(at, timeZone);
  const from = localInputToUtc(`${day}T00:00`, timeZone);
  const next = new Date(parseUtc(from).getTime() + 36 * 3600 * 1000);
  return { from, to: localInputToUtc(`${formatDate(next, timeZone)}T00:00`, timeZone) };
};
