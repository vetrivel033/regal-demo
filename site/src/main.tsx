import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { App } from './App';
import { data } from './lib/data';
import { DataContext } from './lib/DataContext';
import './styles.css';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <DataContext.Provider value={data}>
      <App />
    </DataContext.Provider>
  </StrictMode>,
);
