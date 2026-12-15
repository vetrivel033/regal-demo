import { createContext, useContext } from 'react';
import type { DataBundle } from './types';

export const DataContext = createContext<DataBundle | null>(null);

export function useData(): DataBundle {
  const d = useContext(DataContext);
  if (!d) throw new Error('DataContext missing');
  return d;
}
