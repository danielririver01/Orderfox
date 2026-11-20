import AsyncStorage from '@react-native-async-storage/async-storage';

const KEY = 'velzia-go:recent-searches';
const MAX_TERMS = 10;
const MAX_VISIBLE = 8;

/** Búsquedas recientes del dispositivo (local, nunca se envían al backend). */
export async function loadRecentSearches(): Promise<string[]> {
  try {
    const raw = await AsyncStorage.getItem(KEY);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed)
      ? parsed.filter((term): term is string => typeof term === 'string').slice(0, MAX_TERMS)
      : [];
  } catch {
    return [];
  }
}

export async function rememberSearch(term: string, current: string[]): Promise<string[]> {
  const value = term.trim();
  if (!value) return current;
  const exists = current.some(item => item.toLocaleLowerCase('es-CO') === value.toLocaleLowerCase('es-CO'));
  const next = exists
    ? current.map(item => item.toLocaleLowerCase('es-CO') === value.toLocaleLowerCase('es-CO') ? value : item)
    : [value, ...current].slice(0, MAX_TERMS);
  try {
    await AsyncStorage.setItem(KEY, JSON.stringify(next));
  } catch {
    // Sin almacenamiento disponible la lista vive solo en memoria.
  }
  return next;
}

export { MAX_VISIBLE };
