import { dutchReadings } from './dutch-readings.mjs';
import { normalizeStudyText } from './study-key.mjs';

export function pronunciation(text) {
  const key = normalizeStudyText(text);
  return Object.hasOwn(dutchReadings, key) ? dutchReadings[key] : undefined;
}
