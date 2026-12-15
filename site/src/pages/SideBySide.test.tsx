import { fireEvent, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { renderWith } from '../test/render';
import { SideBySide } from './SideBySide';

describe('SideBySide', () => {
  it('highlights the C# range when a Fortran mapped line is clicked, and shows the mapping note', () => {
    renderWith(<SideBySide />, '#/side-by-side');
    fireEvent.click(screen.getByTestId('f-line-3'));
    expect(screen.getByTestId('cs-line-2')).toHaveAttribute('data-active', 'true');
    expect(screen.getByTestId('cs-line-3')).toHaveAttribute('data-active', 'true');
    expect(screen.getByText('Inputs become a record.')).toBeInTheDocument();
  });
  it('highlights the Fortran range when a C# mapped line is clicked', () => {
    renderWith(<SideBySide />, '#/side-by-side');
    fireEvent.click(screen.getByTestId('f-line-3'));
    fireEvent.click(screen.getByTestId('cs-line-6'));
    expect(screen.getByTestId('f-line-4')).toHaveAttribute('data-active', 'true');
    expect(screen.getByTestId('f-line-9')).toHaveAttribute('data-active', 'true');
  });
});
