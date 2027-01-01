interface SearchableVoice {
  id: string;
  name: string;
  nativeName?: string;
  description?: string | null;
  gender?: string;
  ageGroup?: string;
  languages?: readonly string[];
  scenario?: string;
  traits?: string;
}

interface VoiceMatch {
  matchedTerms: string[];
  unmatchedTerms: string[];
  matchEvidence: { term: string; field: keyof SearchableVoice; text: string; kind: 'literal' | 'equivalent' | 'related' }[];
  score: number;
}

export function rankVoices<T extends SearchableVoice>(voices: T[], query: string, matchMode?: 'all' | 'any'): {
  voices: (T & VoiceMatch)[];
  queryTerms: string[];
  matchMode: 'all' | 'any';
};
