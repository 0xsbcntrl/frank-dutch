// Lookup keys only. Keep the written text and narration script as authored.
export function normalizeStudyText(text) {
  return text.normalize('NFC').trim().replace(/\s+/gu, ' ');
}
