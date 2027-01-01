const SAYS = ['White to move.', '“white pawn, e2” is picked up.', 'e4 is played, and the computer answers e5.'] as const;

/** Steps through the recorded move: pick up the pawn, then put it down. */
export function startBoard(board: HTMLElement, says: HTMLElement): void {
  for (const button of document.querySelectorAll<HTMLButtonElement>('[data-step]')) {
    button.addEventListener('click', () => {
      const step = button.dataset['step'] === '2' ? 2 : 1;
      board.dataset['at'] = String(step);
      says.textContent = SAYS[step];
    });
  }
}
