import { render } from '@testing-library/react';
import type { ReactElement } from 'react';
import { DataContext } from '../lib/DataContext';
import type { DataBundle } from '../lib/types';
import { fixture } from './fixture';

export function renderWith(ui: ReactElement, hash = '#/', data: DataBundle = fixture) {
  window.location.hash = hash;
  return render(<DataContext.Provider value={data}>{ui}</DataContext.Provider>);
}
